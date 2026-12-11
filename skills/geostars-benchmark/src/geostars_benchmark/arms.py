"""Built-in EVE & peer arm catalog and paired modality track definitions."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

from geostars_core.benchmark.models import ArmConfig, ArmModality, BenchmarkTrack, TrackMatchup

DEFAULT_PUBLIC_COLLECTIONS: list[str] = [
    "ESA EO Knowledge Base",
    "EVE open access",
    "Wiley AI Gateway",
]

DEFAULT_AGENTIC_MCP_SERVERS: list[str] = [
    "eve_retrieval",
    "cdse",
    "climate_risk",
    "effis",
    "gdacs",
    "eodashboard",
    "geocode",
    "esa_moocs",
    "eotdl",
    "trallie",
]

GEE_CODEGEN_PROMPT_TEMPLATE = """Write a complete, standalone Python Google Earth Engine (GEE)
script to answer the following Earth Observation question.

Requirements:
1. Define `def gee_main() -> dict:` using `import ee` (do NOT call `ee.Initialize()` or
   `ee.Authenticate()`; the runtime initializes GEE automatically).
2. Use valid official GEE dataset/collection IDs and band names, applying cloud masking,
   scale factors, spatial filtering (`filterBounds`), and date filtering (`filterDate`).
3. Print every quantitative output on its own line in strict XML format:
   `<RESULT>variable_name: value units</RESULT>`
4. Return a JSON-serializable summary dict from `gee_main()`.
5. Return the final Python script inside a single ```python ... ``` fenced code block.

Earth Observation Question:
{question}
"""


def prompt_hash(template: str) -> str:
    """Short deterministic SHA-256 fingerprint of a prompt template."""
    return hashlib.sha256(template.encode("utf-8")).hexdigest()[:12]


BUILTIN_ARMS: dict[str, ArmConfig] = {
    "eve_retrieve": ArmConfig(
        arm_id="eve_retrieve",
        label="EVE Retrieval Only (Qdrant)",
        track=BenchmarkTrack.TRACK2_RAG,
        modality=ArmModality.RETRIEVAL_ONLY,
        provider="eve",
        public_collections=list(DEFAULT_PUBLIC_COLLECTIONS),
        k=5,
        score_threshold=0.5,
        description="Direct POST /retrieve passage search without LLM generation.",
    ),
    "eve_llm_instruct": ArmConfig(
        arm_id="eve_llm_instruct",
        label="EVE-Instruct (Fine-Tuned, No RAG)",
        track=BenchmarkTrack.TRACK1_FINETUNED,
        modality=ArmModality.PARAMETRIC_LLM,
        provider="eve",
        llm_type="eve_jsc",
        public_collections=[],
        public_mcp_servers=[],
        temperature=0.0,
        description="ESA EO fine-tuned EVE-Instruct model with empty collections and MCPs.",
    ),
    "eve_llm_fallback": ArmConfig(
        arm_id="eve_llm_fallback",
        label="EVE Mistral Small (Base, No RAG)",
        track=BenchmarkTrack.TRACK1_FINETUNED,
        modality=ArmModality.PARAMETRIC_LLM,
        provider="eve",
        llm_type="fallback",
        public_collections=[],
        public_mcp_servers=[],
        temperature=0.0,
        description="General-purpose Mistral Small platform model with no RAG/MCPs.",
    ),
    "eve_llm_jsc_large": ArmConfig(
        arm_id="eve_llm_jsc_large",
        label="EVE Mistral Large 4 (No RAG)",
        track=BenchmarkTrack.TRACK1_FINETUNED,
        modality=ArmModality.PARAMETRIC_LLM,
        provider="eve",
        llm_type="jsc_large",
        public_collections=[],
        public_mcp_servers=[],
        temperature=0.0,
        description="Large general-purpose Mistral Large 4 platform model with no RAG/MCPs.",
    ),
    "eve_rag_instruct": ArmConfig(
        arm_id="eve_rag_instruct",
        label="EVE-Instruct + RAG (eve_retrieval)",
        track=BenchmarkTrack.TRACK2_RAG,
        modality=ArmModality.RAG,
        provider="eve",
        llm_type="eve_jsc",
        public_collections=list(DEFAULT_PUBLIC_COLLECTIONS),
        public_mcp_servers=["eve_retrieval"],
        k=5,
        score_threshold=0.6,
        temperature=0.0,
        description="EVE-Instruct grounded via eve_retrieval over EVE public EO collections.",
    ),
    "eve_rag_fallback": ArmConfig(
        arm_id="eve_rag_fallback",
        label="Mistral Small + EVE RAG",
        track=BenchmarkTrack.TRACK2_RAG,
        modality=ArmModality.RAG,
        provider="eve",
        llm_type="fallback",
        public_collections=list(DEFAULT_PUBLIC_COLLECTIONS),
        public_mcp_servers=["eve_retrieval"],
        k=5,
        score_threshold=0.6,
        temperature=0.0,
        description="Mistral Small paired with EVE RAG (isolates FT x RAG interaction).",
    ),
    "eve_rag_jsc_large": ArmConfig(
        arm_id="eve_rag_jsc_large",
        label="Mistral Large 4 + EVE RAG",
        track=BenchmarkTrack.TRACK2_RAG,
        modality=ArmModality.RAG,
        provider="eve",
        llm_type="jsc_large",
        public_collections=list(DEFAULT_PUBLIC_COLLECTIONS),
        public_mcp_servers=["eve_retrieval"],
        k=5,
        score_threshold=0.6,
        temperature=0.0,
        description="Mistral Large 4 paired with EVE RAG (isolates FT x RAG interaction).",
    ),
    "eve_agentic": ArmConfig(
        arm_id="eve_agentic",
        label="EVE Agentic (All Enabled EO MCPs)",
        track=BenchmarkTrack.TRACK3_AGENTIC,
        modality=ArmModality.AGENTIC,
        provider="eve",
        llm_type="eve_jsc",
        public_collections=list(DEFAULT_PUBLIC_COLLECTIONS),
        public_mcp_servers=list(DEFAULT_AGENTIC_MCP_SERVERS),
        k=5,
        score_threshold=0.6,
        temperature=0.1,
        max_new_tokens=8192,
        description="EVE LangGraph agent with eve_retrieval + hosted ESA/community MCP tools.",
    ),
    "eve_gee_codegen_instruct": ArmConfig(
        arm_id="eve_gee_codegen_instruct",
        label="EVE-Instruct GEE Codegen (Final Script)",
        track=BenchmarkTrack.TRACK4_GEECODEGEN,
        modality=ArmModality.GEE_CODEGEN,
        provider="eve",
        llm_type="eve_jsc",
        public_collections=[],
        public_mcp_servers=[],
        temperature=0.0,
        max_new_tokens=4096,
        description="EVE-Instruct generating final gee_main() GEE Python script (no RAG).",
    ),
    "eve_gee_codegen_rag": ArmConfig(
        arm_id="eve_gee_codegen_rag",
        label="EVE-Instruct + RAG GEE Codegen (Final Script)",
        track=BenchmarkTrack.TRACK4_GEECODEGEN,
        modality=ArmModality.GEE_CODEGEN,
        provider="eve",
        llm_type="eve_jsc",
        public_collections=list(DEFAULT_PUBLIC_COLLECTIONS),
        public_mcp_servers=["eve_retrieval"],
        k=5,
        temperature=0.0,
        max_new_tokens=4096,
        description="EVE-Instruct + eve_retrieval generating final gee_main() GEE script.",
    ),
    "eve_gee_codegen_jsc_large": ArmConfig(
        arm_id="eve_gee_codegen_jsc_large",
        label="EVE Mistral Large 4 GEE Codegen (Final Script)",
        track=BenchmarkTrack.TRACK4_GEECODEGEN,
        modality=ArmModality.GEE_CODEGEN,
        provider="eve",
        llm_type="jsc_large",
        public_collections=[],
        public_mcp_servers=[],
        temperature=0.0,
        max_new_tokens=4096,
        description="Mistral Large 4 generating final gee_main() GEE script.",
    ),
    # Paired external peer arms (ingested via `eobench ingest-arm`)
    "host_llm": ArmConfig(
        arm_id="host_llm",
        label="Host Coding Agent (Parametric Only)",
        track=BenchmarkTrack.TRACK1_FINETUNED,
        modality=ArmModality.PARAMETRIC_LLM,
        provider="host_agent",
        description="Host coding agent answering with zero tools/web/GEE.",
    ),
    "geostars_litwebreview": ArmConfig(
        arm_id="geostars_litwebreview",
        label="GeoSTARS Lit & Web Review (OpenAlex/arXiv/CrossRef + Web)",
        track=BenchmarkTrack.TRACK2_RAG,
        modality=ArmModality.LITWEBREVIEW,
        provider="geostars_litwebreview",
        description="External scholarly + web triangulation skill (EVE disabled).",
    ),
    "gee_analysis": ArmConfig(
        arm_id="gee_analysis",
        label="GeoSTARS GEE Analysis Skill",
        track=BenchmarkTrack.TRACK3_AGENTIC,
        modality=ArmModality.GEE_EXECUTION,
        provider="gee_analysis",
        description="Live Google Earth Engine analysis via gee-analysis (+ optional validation).",
    ),
    "host_gee_codegen": ArmConfig(
        arm_id="host_gee_codegen",
        label="Host Agent GEE Codegen (Final Script)",
        track=BenchmarkTrack.TRACK4_GEECODEGEN,
        modality=ArmModality.GEE_CODEGEN,
        provider="host_agent",
        description="Host coding agent final gee_main() script executed in gee-analysis.",
    ),
}

# Meaningful apples-to-apples paired modality matchups:
# TrackMatchup(matchup_id, track, eve_arm, peer_arm)
DEFAULT_TRACK_PAIRS: tuple[TrackMatchup, ...] = (
    # Track 1: Fine-tuned EVE-Instruct vs. base/large/host parametric LLMs
    TrackMatchup(
        "track1_finetuned_vs_fallback",
        BenchmarkTrack.TRACK1_FINETUNED,
        "eve_llm_instruct",
        "eve_llm_fallback",
    ),
    TrackMatchup(
        "track1_finetuned_vs_jsc_large",
        BenchmarkTrack.TRACK1_FINETUNED,
        "eve_llm_instruct",
        "eve_llm_jsc_large",
    ),
    TrackMatchup(
        "track1_finetuned_vs_host_llm",
        BenchmarkTrack.TRACK1_FINETUNED,
        "eve_llm_instruct",
        "host_llm",
    ),
    # Track 2: EVE RAG vs. geostars-litwebreview & internal ablations
    TrackMatchup(
        "track2_rag_vs_litwebreview",
        BenchmarkTrack.TRACK2_RAG,
        "eve_rag_instruct",
        "geostars_litwebreview",
    ),
    TrackMatchup(
        "track2_rag_vs_finetuned",
        BenchmarkTrack.TRACK2_RAG,
        "eve_rag_instruct",
        "eve_llm_instruct",
    ),
    TrackMatchup(
        "track2_rag_vs_rag_jsc_large",
        BenchmarkTrack.TRACK2_RAG,
        "eve_rag_instruct",
        "eve_rag_jsc_large",
    ),
    TrackMatchup(
        "track2_rag_jsc_large_vs_litwebreview",
        BenchmarkTrack.TRACK2_RAG,
        "eve_rag_jsc_large",
        "geostars_litwebreview",
    ),
    # Track 3: EVE Agentic vs. gee-analysis & EVE RAG
    TrackMatchup(
        "track3_agentic_vs_gee_analysis",
        BenchmarkTrack.TRACK3_AGENTIC,
        "eve_agentic",
        "gee_analysis",
    ),
    TrackMatchup(
        "track3_agentic_vs_rag",
        BenchmarkTrack.TRACK3_AGENTIC,
        "eve_agentic",
        "eve_rag_instruct",
    ),
    # Track 4: EVE GEE Codegen (final script only) vs. Host GEE Codegen
    TrackMatchup(
        "track4_geecodegen_instruct_vs_host",
        BenchmarkTrack.TRACK4_GEECODEGEN,
        "eve_gee_codegen_instruct",
        "host_gee_codegen",
    ),
    TrackMatchup(
        "track4_geecodegen_rag_vs_host",
        BenchmarkTrack.TRACK4_GEECODEGEN,
        "eve_gee_codegen_rag",
        "host_gee_codegen",
    ),
    TrackMatchup(
        "track4_geecodegen_jsc_large_vs_host",
        BenchmarkTrack.TRACK4_GEECODEGEN,
        "eve_gee_codegen_jsc_large",
        "host_gee_codegen",
    ),
)

MATCHUPS_BY_ID: dict[str, TrackMatchup] = {m.matchup_id: m for m in DEFAULT_TRACK_PAIRS}


def resolve_arm_configs(
    arm_ids: Sequence[str] | None = None,
    *,
    arms_file: str | Path | None = None,
) -> list[ArmConfig]:
    """Resolve arm IDs against built-in presets and optional custom JSON ``arms_file``."""
    catalog: dict[str, ArmConfig] = dict(BUILTIN_ARMS)
    if arms_file is not None:
        raw = json.loads(Path(arms_file).read_text(encoding="utf-8"))
        entries = raw.get("arms", raw) if isinstance(raw, dict) else raw
        if not isinstance(entries, list):
            raise ValueError(
                f"Custom arms file '{arms_file}' must be a JSON list or {{'arms': [...]}}."
            )
        for entry in entries:
            cfg = ArmConfig.model_validate(entry)
            catalog[cfg.arm_id] = cfg

    if not arm_ids:
        return [catalog["eve_rag_instruct"]]

    resolved: list[ArmConfig] = []
    for aid in arm_ids:
        key = aid.strip()
        if not key:
            continue
        if key not in catalog:
            raise ValueError(
                f"Unknown benchmark arm '{key}'. Available: {', '.join(sorted(catalog))}"
            )
        resolved.append(catalog[key])
    return resolved
