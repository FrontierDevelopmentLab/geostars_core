"""Native artifact ingestors for gee-analysis, geostars-litwebreview, validation, and host arms."""

from __future__ import annotations

import ast
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geostars_benchmark.arms import BUILTIN_ARMS, GEE_CODEGEN_PROMPT_TEMPLATE
from geostars_benchmark.io_utils import (
    append_stage_timing,
    atomic_write_json,
    read_jsonl,
    write_jsonl,
)
from geostars_core.benchmark.models import (
    ArmModality,
    ArmResponse,
    ExtractedClaim,
    FinalCodeArtifact,
    SplitManifest,
    StageTiming,
    SystemSnapshot,
)
from geostars_core.benchmark.numeric import convert_to_canonical, extract_claims_from_text

_NUMERIC_ONLY_STRIP_RE = re.compile(r"<RESULT>.*?</RESULT>", re.DOTALL | re.IGNORECASE)


def _is_numeric_only_answer(answer: str, claims: list[ExtractedClaim]) -> bool:
    """Detect whether an arm returned only ``<RESULT>`` blocks or bare numeric values."""
    if not claims:
        return False
    stripped = _NUMERIC_ONLY_STRIP_RE.sub("", answer).strip()
    if not stripped:
        return True
    alpha_words = re.findall(r"[A-Za-z]{3,}", stripped)
    return len(alpha_words) <= 6


def _extract_validation_code_audit(
    val_result: dict[str, Any] | None,
) -> tuple[list[str], list[str], list[str], list[str], int, list[str], int]:
    """Pull SAN-03/04 dataset/band validity, FAC risks, and FRM issues from validation_result."""
    valid_ds: list[str] = []
    invalid_ds: list[str] = []
    valid_bands: list[str] = []
    invalid_bands: list[str] = []
    static_risks: list[str] = []
    formula_issues = 0
    if not isinstance(val_result, dict):
        return (valid_ds, invalid_ds, valid_bands, invalid_bands, 0, static_risks, formula_issues)

    steps = val_result.get("steps") or val_result.get("component_results") or []
    if isinstance(steps, dict):
        steps = list(steps.values())
    for comp in steps:
        if not isinstance(comp, dict):
            continue
        findings = comp.get("findings") or []
        for f in findings:
            if not isinstance(f, dict):
                continue
            cid = str(f.get("check_id") or "")
            sev = str(f.get("severity") or "").lower()
            msg = str(f.get("message") or "")
            raw_meta = f.get("metadata")
            meta: dict[str, Any] = raw_meta if isinstance(raw_meta, dict) else {}
            if cid == "SAN-03":
                ds_id = str(meta.get("dataset_id") or msg)
                if sev in {"critical", "error", "warning"}:
                    invalid_ds.append(ds_id)
                else:
                    valid_ds.append(ds_id)
            elif cid == "SAN-04":
                band = str(meta.get("band") or msg)
                if sev in {"critical", "error", "warning"}:
                    invalid_bands.append(band)
                else:
                    valid_bands.append(band)
            elif cid.startswith("FAC-") and sev in {"warning", "critical", "error"}:
                static_risks.append(f"{cid}: {msg}")
            elif cid.startswith(("FRM-", "MTH-")) and sev in {"warning", "critical", "error"}:
                formula_issues += 1
    return (
        valid_ds,
        invalid_ds,
        valid_bands,
        invalid_bands,
        len(static_risks),
        static_risks,
        formula_issues,
    )


def _check_ast_ok(code: str) -> bool | None:
    if not code.strip():
        return None
    try:
        ast.parse(code)
    except SyntaxError:
        return False
    return True


def _infer_qid(path: Path, data: dict[str, Any]) -> str:
    for key in ("question_id", "id", "qid"):
        val = data.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    if path.stem not in {
        "question_record",
        "litwebreview_evidence",
        "step8_litwebreview",
        "validation_result",
    }:
        return path.stem
    return path.parent.name


def _write_ingested_timing(
    out: Path,
    *,
    arm_id: str,
    label: str,
    provider: str,
    duration_s: float | None,
    item_count: int,
    notes: str,
) -> None:
    if duration_s is None:
        return
    comp = "eve" if provider == "eve" or arm_id.startswith("eve_") else "host_agent"
    append_stage_timing(
        out / "timings.jsonl",
        StageTiming(
            stage=f"{comp}:{arm_id}",
            component=comp,
            label=label or arm_id,
            duration_s=round(max(0.0, float(duration_s)), 3),
            item_count=item_count,
            arm_id=arm_id,
            source="measured",
            notes=notes,
        ),
    )


def ingest_gee_analysis_dir(
    source_dir: str | Path,
    *,
    arm_id: str = "gee_analysis",
    modality: ArmModality | None = None,
    output_dir: str | Path | None = None,
    notes: str = "",
    duration_s: float | None = None,
) -> tuple[list[ArmResponse], SystemSnapshot]:
    """Ingest native ``gee-analysis`` ``QuestionRecord`` JSONs (+ optional validation)."""
    root = Path(source_dir)
    arm_cfg = BUILTIN_ARMS.get(arm_id)
    eff_modality = modality or (arm_cfg.modality if arm_cfg else ArmModality.GEE_EXECUTION)

    # Discover per-question JSON records (<qid>.json or <qid>/question_record.json)
    record_files: list[Path] = []
    for p in sorted(root.rglob("*.json")):
        if p.name in {
            "validation_result.json",
            "validation_state.json",
            "litwebreview_evidence.json",
            "step8_litwebreview.json",
            "snapshots.json",
            "split_manifest.json",
        }:
            continue
        record_files.append(p)

    ts = datetime.now(UTC)
    snap = SystemSnapshot(
        snapshot_id=f"{arm_id}_{ts.strftime('%Y%m%dT%H%M%SZ')}",
        captured_at=ts.isoformat(),
        arm_id=arm_id,
        provider=arm_cfg.provider if arm_cfg else "gee_analysis",
        duration_s=round(duration_s, 3) if duration_s is not None else None,
        notes=notes or f"Ingested from {root}",
    )

    responses: list[ArmResponse] = []
    for rpath in record_files:
        raw = json.loads(rpath.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            continue
        qid = _infer_qid(rpath, raw)

        # Optional sibling validation_result.json
        val_data: dict[str, Any] | None = None
        for cand_val in (
            rpath.parent / "validation_result.json",
            rpath.parent / "validation_out" / "validation_result.json",
            rpath.parent / f"{qid}_validation.json",
        ):
            if cand_val.is_file():
                loaded_val = json.loads(cand_val.read_text(encoding="utf-8"))
                if isinstance(loaded_val, dict):
                    val_data = loaded_val
                    break

        code = str(raw.get("code") or raw.get("script_code") or raw.get("gee_code") or "")
        if not code:
            for cand_py in (rpath.parent / f"{qid}.py", rpath.with_suffix(".py")):
                if cand_py.is_file():
                    code = cand_py.read_text(encoding="utf-8")
                    break

        dag = str(raw.get("dag_mermaid") or raw.get("dag") or raw.get("mermaid_dag") or "")
        answer_text = str(raw.get("answer") or raw.get("stdout") or raw.get("output") or "")
        result_items = (
            raw.get("results") or raw.get("structured_results") or raw.get("result_items") or []
        )
        if not isinstance(result_items, list):
            result_items = []

        # Build claims from structured <RESULT> items first, else text
        claims: list[ExtractedClaim] = []
        for item in result_items:
            if not isinstance(item, dict):
                continue
            val = item.get("value")
            if isinstance(val, (int, float)):
                unit = str(item.get("units") or item.get("unit") or "")
                c_val, c_unit, fam = convert_to_canonical(float(val), unit)
                vname = str(item.get("variable_name") or item.get("name") or "")
                claims.append(
                    ExtractedClaim(
                        value=float(val),
                        unit=unit,
                        canonical_unit=c_unit,
                        canonical_value=c_val,
                        unit_family=fam,
                        variable_name=vname,
                        scope_text=f"{vname} {unit}".strip(),
                        source_ref=arm_id,
                        raw_text=f"{vname}={val} {unit}".strip(),
                    )
                )
        if not claims and answer_text:
            claims = extract_claims_from_text(answer_text, source_ref=arm_id)
        if not answer_text and claims:
            answer_text = "\n".join(
                f"<RESULT>{c.variable_name or 'value'}: {c.value} {c.unit}</RESULT>".strip()
                for c in claims
            )

        exec_ok_raw = raw.get("exec_ok")
        if isinstance(exec_ok_raw, bool):
            exec_ok: bool | None = exec_ok_raw
        elif isinstance(raw.get("ok"), bool):
            exec_ok = raw["ok"]
        elif raw.get("error"):
            exec_ok = False
        elif claims or answer_text:
            exec_ok = True
        else:
            exec_ok = None

        v_ds, inv_ds, v_b, inv_b, risk_cnt, risks, frm_cnt = _extract_validation_code_audit(
            val_data
        )
        if isinstance(raw.get("valid_datasets"), list):
            v_ds = [str(x) for x in raw["valid_datasets"]]
        if isinstance(raw.get("invalid_datasets"), list):
            inv_ds = [str(x) for x in raw["invalid_datasets"]]
        if isinstance(raw.get("static_risk_count"), int):
            risk_cnt = raw["static_risk_count"]

        final_code = FinalCodeArtifact(
            script_code=code,
            script_path=str(raw.get("script_path") or ""),
            mermaid_dag=dag,
            ast_ok=raw.get("ast_ok")
            if isinstance(raw.get("ast_ok"), bool)
            else _check_ast_ok(code),
            exec_ok=exec_ok,
            valid_datasets=v_ds,
            invalid_datasets=inv_ds,
            valid_bands=v_b,
            invalid_bands=inv_b,
            static_risk_count=risk_cnt,
            static_risks=risks,
            formula_issues=frm_cnt,
            result_items=[x for x in result_items if isinstance(x, dict)],
            error=str(raw["error"]) if raw.get("error") else None,
        )

        val_summary: dict[str, Any] | None = None
        if val_data is not None:
            val_summary = {
                "overall_status": val_data.get("overall_status"),
                "severity_counts": val_data.get("severity_counts"),
            }

        responses.append(
            ArmResponse(
                question_id=qid,
                arm_id=arm_id,
                modality=eff_modality,
                snapshot_id=snap.snapshot_id,
                ok=exec_ok is not False and not raw.get("error"),
                answer=answer_text,
                numeric_only=_is_numeric_only_answer(answer_text, claims),
                claims=claims,
                final_code=final_code,
                validation_summary=val_summary,
                latency_s=float(raw["latency_s"])
                if isinstance(raw.get("latency_s"), (int, float))
                else None,
                total_tokens=int(raw["total_tokens"])
                if isinstance(raw.get("total_tokens"), (int, float))
                else None,
                error=str(raw["error"]) if raw.get("error") else None,
            )
        )

    if output_dir is not None:
        out = Path(output_dir)
        write_jsonl(out / "responses.jsonl", [r.model_dump(mode="json") for r in responses])
        atomic_write_json(out / "snapshots.json", [snap.model_dump(mode="json")])
        _write_ingested_timing(
            out,
            arm_id=arm_id,
            label=arm_cfg.label if arm_cfg else arm_id,
            provider=snap.provider,
            duration_s=duration_s,
            item_count=len(responses),
            notes=notes,
        )
    return (responses, snap)


def ingest_litwebreview_dir(
    source_dir: str | Path,
    *,
    arm_id: str = "geostars_litwebreview",
    output_dir: str | Path | None = None,
    notes: str = "",
    duration_s: float | None = None,
) -> tuple[list[ArmResponse], SystemSnapshot]:
    """Ingest native ``geostars-litwebreview`` evidence & Step 8 JSONs (multi-result fair)."""
    root = Path(source_dir)
    ev_files = sorted(root.rglob("litwebreview_evidence.json"))
    if not ev_files:
        ev_files = [
            p
            for p in sorted(root.rglob("*.json"))
            if p.name not in {"step8_litwebreview.json", "snapshots.json", "split_manifest.json"}
        ]

    ts = datetime.now(UTC)
    snap = SystemSnapshot(
        snapshot_id=f"{arm_id}_{ts.strftime('%Y%m%dT%H%M%SZ')}",
        captured_at=ts.isoformat(),
        arm_id=arm_id,
        provider="geostars_litwebreview",
        duration_s=round(duration_s, 3) if duration_s is not None else None,
        notes=notes or f"Ingested from {root}",
    )

    responses: list[ArmResponse] = []
    for ev_path in ev_files:
        ev = json.loads(ev_path.read_text(encoding="utf-8"))
        if not isinstance(ev, dict):
            continue
        qid = _infer_qid(ev_path, ev)

        step8_data: dict[str, Any] | None = None
        step8_path = ev_path.parent / "step8_litwebreview.json"
        if step8_path.is_file():
            loaded_s8 = json.loads(step8_path.read_text(encoding="utf-8"))
            if isinstance(loaded_s8, dict):
                step8_data = loaded_s8

        sources = [s for s in (ev.get("sources") or []) if isinstance(s, dict)]
        claims: list[ExtractedClaim] = []

        # Extract multi-source claims preserving source_ref & LIT-01 comparability
        for src in sources:
            src_ref = str(src.get("doi") or src.get("url") or src.get("title") or "")
            comp = str(src.get("comparability") or "")
            reported = src.get("reported_metrics") or []
            if isinstance(reported, list):
                for metric_str in reported:
                    claims.extend(
                        extract_claims_from_text(
                            str(metric_str),
                            source_ref=src_ref,
                            comparability=comp,
                        )
                    )
            key_finding = str(src.get("key_finding") or "")
            if key_finding:
                claims.extend(
                    extract_claims_from_text(
                        key_finding,
                        source_ref=src_ref,
                        comparability=comp,
                    )
                )

        # Also incorporate structured metric_comparisons if present
        for mc in ev.get("metric_comparisons") or []:
            if not isinstance(mc, dict):
                continue
            unit = str(mc.get("unit") or "")
            comp = str(mc.get("comparability") or "")
            src_ref = str(mc.get("source_url") or mc.get("source_title") or "")
            ext_v = mc.get("external_value")
            ext_lo = mc.get("external_min")
            ext_hi = mc.get("external_max")
            if isinstance(ext_lo, (int, float)) and isinstance(ext_hi, (int, float)):
                c_lo, c_unit, fam = convert_to_canonical(float(ext_lo), unit)
                c_hi, _, _ = convert_to_canonical(float(ext_hi), unit)
                claims.append(
                    ExtractedClaim(
                        value=(float(ext_lo) + float(ext_hi)) / 2.0,
                        range_low=float(ext_lo),
                        range_high=float(ext_hi),
                        unit=unit,
                        canonical_unit=c_unit,
                        canonical_value=(c_lo + c_hi) / 2.0,
                        canonical_low=c_lo,
                        canonical_high=c_hi,
                        unit_family=fam,
                        scope_text=f"{mc.get('metric', '')} {mc.get('notes', '')}".strip(),
                        source_ref=src_ref,
                        comparability=comp,
                    )
                )
            elif isinstance(ext_v, (int, float)):
                c_val, c_unit, fam = convert_to_canonical(float(ext_v), unit)
                claims.append(
                    ExtractedClaim(
                        value=float(ext_v),
                        unit=unit,
                        canonical_unit=c_unit,
                        canonical_value=c_val,
                        unit_family=fam,
                        scope_text=f"{mc.get('metric', '')} {mc.get('notes', '')}".strip(),
                        source_ref=src_ref,
                        comparability=comp,
                    )
                )

        synthesis = str(
            ev.get("executive_synthesis")
            or ev.get("qualitative_assessment")
            or "\n".join(str(s.get("key_finding") or "") for s in sources if s.get("key_finding"))
        ).strip()
        if not claims and synthesis:
            claims = extract_claims_from_text(synthesis, source_ref=arm_id)

        responses.append(
            ArmResponse(
                question_id=qid,
                arm_id=arm_id,
                modality=ArmModality.LITWEBREVIEW,
                snapshot_id=snap.snapshot_id,
                ok=not bool(ev.get("unavailable_reason")),
                answer=synthesis,
                numeric_only=False,
                claims=claims,
                sources=sources,
                citations=[
                    {
                        "title": s.get("title", ""),
                        "url": s.get("url", ""),
                        "doi": s.get("doi", ""),
                        "comparability": s.get("comparability", ""),
                    }
                    for s in sources
                ],
                validation_summary=step8_data,
                latency_s=float(ev["latency_s"])
                if isinstance(ev.get("latency_s"), (int, float))
                else None,
                error=str(ev["unavailable_reason"]) if ev.get("unavailable_reason") else None,
            )
        )

    if output_dir is not None:
        out = Path(output_dir)
        write_jsonl(out / "responses.jsonl", [r.model_dump(mode="json") for r in responses])
        atomic_write_json(out / "snapshots.json", [snap.model_dump(mode="json")])
        lit_cfg = BUILTIN_ARMS.get(arm_id)
        _write_ingested_timing(
            out,
            arm_id=arm_id,
            label=lit_cfg.label if lit_cfg else arm_id,
            provider=snap.provider,
            duration_s=duration_s,
            item_count=len(responses),
            notes=notes,
        )
    return (responses, snap)


def ingest_generic_jsonl(
    source_file: str | Path,
    *,
    arm_id: str,
    modality: ArmModality | None = None,
    output_dir: str | Path | None = None,
    notes: str = "",
    duration_s: float | None = None,
) -> tuple[list[ArmResponse], SystemSnapshot]:
    """Ingest generic JSON/JSONL records (e.g. ``host_llm``, ``host_gee_codegen``, custom peers)."""
    records = read_jsonl(Path(source_file))
    arm_cfg = BUILTIN_ARMS.get(arm_id)
    eff_modality = modality or (arm_cfg.modality if arm_cfg else ArmModality.PARAMETRIC_LLM)

    ts = datetime.now(UTC)
    snap = SystemSnapshot(
        snapshot_id=f"{arm_id}_{ts.strftime('%Y%m%dT%H%M%SZ')}",
        captured_at=ts.isoformat(),
        arm_id=arm_id,
        provider=arm_cfg.provider if arm_cfg else "custom",
        duration_s=round(duration_s, 3) if duration_s is not None else None,
        notes=notes or f"Ingested from {source_file}",
    )

    responses: list[ArmResponse] = []
    for rec in records:
        qid = str(rec.get("question_id") or rec.get("id") or "").strip()
        if not qid:
            continue
        answer = str(rec.get("answer") or "")
        raw_claims = rec.get("claims")
        claims = (
            [ExtractedClaim.model_validate(c) for c in raw_claims]
            if isinstance(raw_claims, list) and raw_claims
            else extract_claims_from_text(answer, source_ref=arm_id)
        )
        raw_fc = rec.get("final_code")
        final_code = FinalCodeArtifact.model_validate(raw_fc) if isinstance(raw_fc, dict) else None
        responses.append(
            ArmResponse(
                question_id=qid,
                arm_id=arm_id,
                modality=eff_modality,
                snapshot_id=snap.snapshot_id,
                ok=bool(rec.get("ok", True)) and not bool(rec.get("error")),
                answer=answer,
                numeric_only=bool(rec.get("numeric_only"))
                if isinstance(rec.get("numeric_only"), bool)
                else _is_numeric_only_answer(answer, claims),
                claims=claims,
                sources=list(rec.get("sources") or []),
                citations=list(rec.get("citations") or []),
                tool_calls=list(rec.get("tool_calls") or []),
                tool_results=list(rec.get("tool_results") or []),
                final_code=final_code,
                validation_summary=rec.get("validation_summary")
                if isinstance(rec.get("validation_summary"), dict)
                else None,
                latency_s=float(rec["latency_s"])
                if isinstance(rec.get("latency_s"), (int, float))
                else None,
                total_tokens=int(rec["total_tokens"])
                if isinstance(rec.get("total_tokens"), (int, float))
                else None,
                error=str(rec["error"]) if rec.get("error") else None,
            )
        )

    if output_dir is not None:
        out = Path(output_dir)
        write_jsonl(out / "responses.jsonl", [r.model_dump(mode="json") for r in responses])
        atomic_write_json(out / "snapshots.json", [snap.model_dump(mode="json")])
        _write_ingested_timing(
            out,
            arm_id=arm_id,
            label=arm_cfg.label if arm_cfg else arm_id,
            provider=snap.provider,
            duration_s=duration_s,
            item_count=len(responses),
            notes=notes,
        )
    return (responses, snap)


def export_host_tasks(split: SplitManifest, *, output_path: str | Path) -> dict[str, Any]:
    """Export standardized per-question task prompts for host-orchestrated peer skills."""
    tasks = []
    for q in split.questions:
        tasks.append(
            {
                "question_id": q.id,
                "domain": q.domain,
                "source_collection": q.source_collection,
                "archetype": q.archetype.value,
                "question": q.question,
                "gee_codegen_prompt": GEE_CODEGEN_PROMPT_TEMPLATE.format(question=q.question),
            }
        )
    payload = {
        "split_id": split.split_id,
        "total_tasks": len(tasks),
        "instructions": {
            "track1_host_llm": (
                "Answer `question` directly from parametric knowledge without tools."
            ),
            "track2_litwebreview": (
                "Run geostars-litwebreview (--include-eve OFF) per question and "
                "ingest via --from-litwebreview-dir."
            ),
            "track3_gee_analysis": (
                "Run gee-analysis (+ optional geostars-validation) per question "
                "and ingest via --from-gee-dir."
            ),
            "track4_host_gee_codegen": (
                "Solve `gee_codegen_prompt`, execute final script via "
                "`./scripts/gee exec`, and ingest via --from-gee-dir --arm host_gee_codegen."
            ),
        },
        "tasks": tasks,
    }
    atomic_write_json(Path(output_path), payload)
    return payload
