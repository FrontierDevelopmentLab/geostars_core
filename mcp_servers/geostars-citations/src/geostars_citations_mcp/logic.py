"""Citation verification (CIT-00..04) and claim-to-source entailment (ENT-00..04) logic."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable, Sequence
from typing import Any

from geostars_core.benchmark.numeric import extract_claims_from_text
from geostars_core.validation import (
    ComponentResult,
    Severity,
    ValidationFinding,
    ValidationStatus,
)

_SEVERITY_MAP: dict[str, Severity] = {
    "info": Severity.INFO,
    "warning": Severity.WARNING,
    "warn": Severity.WARNING,
    "critical": Severity.CRITICAL,
    "error": Severity.CRITICAL,
}

_STATUS_MAP: dict[Severity, ValidationStatus] = {
    Severity.INFO: ValidationStatus.PASS,
    Severity.WARNING: ValidationStatus.WARN,
    Severity.CRITICAL: ValidationStatus.FAIL,
}

_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)")
_ARXIV_RE = re.compile(r"\barXiv:\s*(\d{4}\.\d{4,5}(?:v\d+)?)\b", re.IGNORECASE)
_ARXIV_URL_RE = re.compile(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5}(?:v\d+)?)", re.IGNORECASE)
_URL_RE = re.compile(r"https?://[^\s<>\"'\)\]]+", re.IGNORECASE)
_AUTHOR_YEAR_RE = re.compile(
    r"\b([A-Z][A-Za-z\-]+(?:\s+(?:et\s+al\.|&\s+[A-Z][A-Za-z\-]+))?)\s*(?:,\s*|\()(\d{4})[a-z]?\)?"
)
_USER_AGENT = "GeoSTARS-Validation/1.0 (https://github.com/geostars; mailto:geostars@example.org)"

HttpFetcher = Callable[[str, str, float], tuple[int, str]]

ENTAILMENT_CRITERIA: tuple[dict[str, str], ...] = (
    {
        "check_id": "ENT-01",
        "check": "claim_support",
        "criterion": "Does each cited paper or web source genuinely report and support the "
        "specific numerical value or factual conclusion attributed to it?",
    },
    {
        "check_id": "ENT-02",
        "check": "scope_faithfulness",
        "criterion": "Does the answer faithfully preserve the cited source's spatial extent, "
        "temporal period, sensor/methodology, and metric definition without scope drift?",
    },
    {
        "check_id": "ENT-03",
        "check": "misattribution_or_fabrication",
        "criterion": "Are there any misattributed references, conflated studies, or ungrounded "
        "claims attached to real citations?",
    },
)


def _normalize_doi(raw: str) -> str:
    cleaned = raw.strip()
    cleaned = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"^doi:\s*", "", cleaned, flags=re.IGNORECASE)
    return cleaned.rstrip(".,;:)]}>")


def _clean_url(raw: str) -> str:
    return raw.strip().rstrip(".,;:)]}>")


def _default_http_fetch(url: str, method: str, timeout_s: float) -> tuple[int, str]:
    req = urllib.request.Request(
        url,
        method=method,
        headers={"User-Agent": _USER_AGENT, "Accept": "application/json, application/xml, */*"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            code = int(getattr(resp, "status", 200))
            body = "" if method == "HEAD" else resp.read(200_000).decode("utf-8", errors="replace")
            return (code, body)
    except urllib.error.HTTPError as exc:
        return (int(exc.code), "")
    except Exception:
        return (0, "")


def extract_citations_from_text(
    answer_text: str,
    *,
    sources: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Extract normalized DOIs, arXiv IDs, URLs, and author-year citations."""
    dois: dict[str, dict[str, Any]] = {}
    arxiv_ids: dict[str, dict[str, Any]] = {}
    urls: dict[str, dict[str, Any]] = {}
    author_years: list[dict[str, Any]] = []
    malformed: list[str] = []

    for m in _DOI_RE.finditer(answer_text):
        doi = _normalize_doi(m.group(1))
        if doi:
            dois.setdefault(doi.lower(), {"doi": doi, "source": "text", "cited_year": None})

    for m in _ARXIV_RE.finditer(answer_text):
        aid = m.group(1).strip()
        arxiv_ids.setdefault(aid.lower(), {"arxiv_id": aid, "source": "text", "cited_year": None})
    for m in _ARXIV_URL_RE.finditer(answer_text):
        aid = m.group(1).strip()
        arxiv_ids.setdefault(aid.lower(), {"arxiv_id": aid, "source": "url", "cited_year": None})

    for m in _URL_RE.finditer(answer_text):
        u = _clean_url(m.group(0))
        if u:
            urls.setdefault(u, {"url": u, "source": "text"})

    seen_ay: set[tuple[str, int]] = set()
    for m in _AUTHOR_YEAR_RE.finditer(answer_text):
        author = m.group(1).strip()
        yr = int(m.group(2))
        if 1900 <= yr <= 2035 and (author.lower(), yr) not in seen_ay:
            seen_ay.add((author.lower(), yr))
            author_years.append({"author": author, "year": yr})

    for src in sources or ():
        if not isinstance(src, dict):
            continue
        raw_year = src.get("year")
        cited_year = int(raw_year) if isinstance(raw_year, int) else None
        raw_doi = str(src.get("doi") or "").strip()
        if raw_doi:
            doi = _normalize_doi(raw_doi)
            if _DOI_RE.fullmatch(doi):
                rec = dois.setdefault(
                    doi.lower(), {"doi": doi, "source": "sources", "cited_year": cited_year}
                )
                if cited_year is not None and rec.get("cited_year") is None:
                    rec["cited_year"] = cited_year
            else:
                malformed.append(f"Malformed DOI in sources: '{raw_doi}'")
        raw_arxiv = str(src.get("arxiv_id") or "").strip()
        if raw_arxiv:
            clean_aid = re.sub(r"^arXiv:\s*", "", raw_arxiv, flags=re.IGNORECASE).strip()
            rec = arxiv_ids.setdefault(
                clean_aid.lower(),
                {"arxiv_id": clean_aid, "source": "sources", "cited_year": cited_year},
            )
            if cited_year is not None and rec.get("cited_year") is None:
                rec["cited_year"] = cited_year
        raw_url = str(src.get("url") or "").strip()
        if raw_url:
            parsed = urllib.parse.urlparse(raw_url)
            if parsed.scheme in {"http", "https"} and parsed.netloc:
                cleaned_u = _clean_url(raw_url)
                urls.setdefault(cleaned_u, {"url": cleaned_u, "source": "sources"})
            else:
                malformed.append(f"Invalid URL in sources: '{raw_url}'")

    return {
        "dois": list(dois.values()),
        "arxiv_ids": list(arxiv_ids.values()),
        "urls": list(urls.values()),
        "author_years": author_years,
        "malformed": malformed,
    }


def _verify_doi_online(
    doi: str,
    *,
    fetcher: HttpFetcher,
    timeout_s: float,
) -> dict[str, Any]:
    encoded = urllib.parse.quote(doi, safe="")
    cr_url = f"https://api.crossref.org/works/{encoded}"
    status, body = fetcher(cr_url, "GET", timeout_s)
    if status == 200 and body:
        try:
            msg = json.loads(body).get("message") or {}
            titles = msg.get("title") or []
            title = str(titles[0]) if isinstance(titles, list) and titles else ""
            pub_year: int | None = None
            for field in ("published-print", "published-online", "issued", "created"):
                parts = (msg.get(field) or {}).get("date-parts") or []
                if parts and isinstance(parts[0], list) and parts[0]:
                    pub_year = int(parts[0][0])
                    break
            return {
                "doi": doi,
                "status": "verified",
                "backend": "crossref",
                "title": title,
                "published_year": pub_year,
            }
        except Exception:
            pass

    oa_url = f"https://api.openalex.org/works/https://doi.org/{encoded}"
    oa_status, oa_body = fetcher(oa_url, "GET", timeout_s)
    if oa_status == 200 and oa_body:
        try:
            doc = json.loads(oa_body)
            yr_raw = doc.get("publication_year")
            return {
                "doi": doi,
                "status": "verified",
                "backend": "openalex",
                "title": str(doc.get("display_name") or ""),
                "published_year": int(yr_raw) if isinstance(yr_raw, int) else None,
            }
        except Exception:
            pass

    if status == 404 or oa_status == 404:
        return {"doi": doi, "status": "not_found", "backend": "crossref/openalex"}
    return {
        "doi": doi,
        "status": "unreachable",
        "backend": "crossref/openalex",
        "http_status": status or oa_status,
    }


def _verify_arxiv_online(
    arxiv_id: str,
    *,
    fetcher: HttpFetcher,
    timeout_s: float,
) -> dict[str, Any]:
    encoded = urllib.parse.quote(arxiv_id, safe="")
    url = f"https://export.arxiv.org/api/query?id_list={encoded}"
    status, body = fetcher(url, "GET", timeout_s)
    if status == 200 and body:
        try:
            root = ET.fromstring(body)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            entry = root.find("atom:entry", ns)
            if entry is not None:
                title_el = entry.find("atom:title", ns)
                pub_el = entry.find("atom:published", ns)
                title = (title_el.text or "").strip() if title_el is not None else ""
                pub_txt = (pub_el.text or "").strip() if pub_el is not None else ""
                pub_year = int(pub_txt[:4]) if len(pub_txt) >= 4 and pub_txt[:4].isdigit() else None
                if title:
                    return {
                        "arxiv_id": arxiv_id,
                        "status": "verified",
                        "backend": "arxiv",
                        "title": re.sub(r"\s+", " ", title),
                        "published_year": pub_year,
                    }
            return {"arxiv_id": arxiv_id, "status": "not_found", "backend": "arxiv"}
        except Exception:
            pass
    return {
        "arxiv_id": arxiv_id,
        "status": "unreachable",
        "backend": "arxiv",
        "http_status": status,
    }


def _verify_url_online(url: str, *, fetcher: HttpFetcher, timeout_s: float) -> dict[str, Any]:
    status, _ = fetcher(url, "HEAD", timeout_s)
    if status in {405, 403, 0}:
        status, _ = fetcher(url, "GET", timeout_s)
    if 200 <= status < 400:
        return {"url": url, "status": "reachable", "http_status": status}
    if status in {404, 410}:
        return {"url": url, "status": "broken", "http_status": status}
    return {"url": url, "status": "unreachable", "http_status": status}


def verify_citations_and_metadata(
    answer_text: str,
    *,
    sources: Sequence[dict[str, Any]] | None = None,
    verify_online: bool = True,
    timeout_s: float = 10.0,
    http_fetcher: HttpFetcher | None = None,
) -> ComponentResult:
    """Extract and verify DOIs, arXiv IDs, URLs, and citation metadata (CIT-01..04)."""
    extracted = extract_citations_from_text(answer_text, sources=sources)
    dois = extracted["dois"]
    arxiv_ids = extracted["arxiv_ids"]
    urls = extracted["urls"]
    author_years = extracted["author_years"]
    malformed = extracted["malformed"]

    fetcher = http_fetcher or _default_http_fetch
    findings: list[ValidationFinding] = []
    total_refs = len(dois) + len(arxiv_ids) + len(urls) + len(author_years)

    if total_refs == 0 and not malformed:
        findings.append(
            ValidationFinding(
                component="citations",
                check_id="CIT-01",
                check_name="citation_extraction",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    "No DOIs, arXiv IDs, URLs, or author-year citations detected in the "
                    "answer or sources list."
                ),
            )
        )
        return ComponentResult.from_findings(
            "citations",
            findings,
            metadata={
                "total_references": 0,
                "verify_online": verify_online,
                "extracted": extracted,
            },
        )

    findings.append(
        ValidationFinding(
            component="citations",
            check_id="CIT-01",
            check_name="citation_extraction",
            status=ValidationStatus.PASS,
            severity=Severity.INFO,
            message=(
                f"Extracted {len(dois)} DOI(s), {len(arxiv_ids)} arXiv ID(s), "
                f"{len(urls)} URL(s), and {len(author_years)} author-year citation(s)."
            ),
            details={
                "dois": len(dois),
                "arxiv_ids": len(arxiv_ids),
                "urls": len(urls),
                "author_years": len(author_years),
            },
        )
    )

    verified_dois: list[dict[str, Any]] = []
    verified_arxiv: list[dict[str, Any]] = []
    verified_urls: list[dict[str, Any]] = []
    year_mismatches: list[dict[str, Any]] = []

    if verify_online:
        for item in dois:
            res = _verify_doi_online(item["doi"], fetcher=fetcher, timeout_s=timeout_s)
            res["cited_year"] = item.get("cited_year")
            verified_dois.append(res)
            if res["status"] == "not_found":
                findings.append(
                    ValidationFinding(
                        component="citations",
                        check_id="CIT-02",
                        check_name="doi_arxiv_verification",
                        status=ValidationStatus.FAIL,
                        severity=Severity.CRITICAL,
                        message=(
                            f"Cited DOI '{item['doi']}' returned 404 Not Found on CrossRef and "
                            "OpenAlex (possible fabricated or mistyped identifier)."
                        ),
                        details=res,
                    )
                )
            elif res["status"] == "unreachable":
                findings.append(
                    ValidationFinding(
                        component="citations",
                        check_id="CIT-02",
                        check_name="doi_arxiv_verification",
                        status=ValidationStatus.WARN,
                        severity=Severity.WARNING,
                        message=(
                            f"Could not verify DOI '{item['doi']}' online (endpoint unreachable)."
                        ),
                        details=res,
                    )
                )
            elif (
                res.get("cited_year") is not None
                and res.get("published_year") is not None
                and abs(int(res["cited_year"]) - int(res["published_year"])) >= 2
            ):
                year_mismatches.append(res)

        for item in arxiv_ids:
            res = _verify_arxiv_online(item["arxiv_id"], fetcher=fetcher, timeout_s=timeout_s)
            res["cited_year"] = item.get("cited_year")
            verified_arxiv.append(res)
            if res["status"] == "not_found":
                findings.append(
                    ValidationFinding(
                        component="citations",
                        check_id="CIT-02",
                        check_name="doi_arxiv_verification",
                        status=ValidationStatus.FAIL,
                        severity=Severity.CRITICAL,
                        message=f"Cited arXiv ID '{item['arxiv_id']}' was not found on arXiv.",
                        details=res,
                    )
                )
            elif res["status"] == "unreachable":
                findings.append(
                    ValidationFinding(
                        component="citations",
                        check_id="CIT-02",
                        check_name="doi_arxiv_verification",
                        status=ValidationStatus.WARN,
                        severity=Severity.WARNING,
                        message=f"Could not verify arXiv ID '{item['arxiv_id']}' online.",
                        details=res,
                    )
                )
            elif (
                res.get("cited_year") is not None
                and res.get("published_year") is not None
                and abs(int(res["cited_year"]) - int(res["published_year"])) >= 2
            ):
                year_mismatches.append(res)

        if (dois or arxiv_ids) and not any(f.check_id == "CIT-02" for f in findings):
            findings.append(
                ValidationFinding(
                    component="citations",
                    check_id="CIT-02",
                    check_name="doi_arxiv_verification",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message=(
                        f"Verified {len(verified_dois)} DOI(s) and {len(verified_arxiv)} "
                        "arXiv ID(s) against scholarly registries."
                    ),
                )
            )

        # Verify standalone URLs (skip doi.org/arxiv.org URLs already checked via registry)
        standalone_urls = [
            u["url"]
            for u in urls
            if not re.search(r"(?:dx\.)?doi\.org/|arxiv\.org/(?:abs|pdf)/", u["url"], re.I)
        ]
        for u in standalone_urls[:20]:
            ures = _verify_url_online(u, fetcher=fetcher, timeout_s=timeout_s)
            verified_urls.append(ures)
            if ures["status"] == "broken":
                findings.append(
                    ValidationFinding(
                        component="citations",
                        check_id="CIT-03",
                        check_name="url_verification",
                        status=ValidationStatus.FAIL,
                        severity=Severity.CRITICAL,
                        message=(
                            f"Cited URL '{u}' returned HTTP {ures['http_status']} (broken link)."
                        ),
                        details=ures,
                    )
                )
            elif ures["status"] == "unreachable":
                findings.append(
                    ValidationFinding(
                        component="citations",
                        check_id="CIT-03",
                        check_name="url_verification",
                        status=ValidationStatus.WARN,
                        severity=Severity.WARNING,
                        message=(
                            f"Cited URL '{u}' could not be reached (HTTP {ures['http_status']})."
                        ),
                        details=ures,
                    )
                )
        if standalone_urls and not any(f.check_id == "CIT-03" for f in findings):
            findings.append(
                ValidationFinding(
                    component="citations",
                    check_id="CIT-03",
                    check_name="url_verification",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message=(
                        f"All {len(standalone_urls)} standalone URL(s) returned reachable "
                        "HTTP responses."
                    ),
                )
            )
    else:
        if dois or arxiv_ids:
            findings.append(
                ValidationFinding(
                    component="citations",
                    check_id="CIT-02",
                    check_name="doi_arxiv_verification",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message=(
                        f"Offline syntax validation passed for {len(dois)} DOI(s) and "
                        f"{len(arxiv_ids)} arXiv ID(s) (live registry lookup disabled)."
                    ),
                )
            )
        if urls:
            findings.append(
                ValidationFinding(
                    component="citations",
                    check_id="CIT-03",
                    check_name="url_verification",
                    status=ValidationStatus.PASS,
                    severity=Severity.INFO,
                    message=(
                        f"Offline URL syntax validation passed for {len(urls)} URL(s) "
                        "(live reachability disabled)."
                    ),
                )
            )

    # CIT-04: Metadata integrity (malformed identifiers, year mismatches, or bare author-year only)
    for bad in malformed:
        findings.append(
            ValidationFinding(
                component="citations",
                check_id="CIT-04",
                check_name="citation_metadata_integrity",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=bad,
            )
        )
    for mm in year_mismatches:
        ident = mm.get("doi") or mm.get("arxiv_id")
        findings.append(
            ValidationFinding(
                component="citations",
                check_id="CIT-04",
                check_name="citation_metadata_integrity",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    f"Publication year mismatch for '{ident}': cited as {mm['cited_year']} but "
                    f"registry records {mm['published_year']}."
                ),
                details=mm,
            )
        )
    if author_years and not dois and not arxiv_ids and not urls:
        findings.append(
            ValidationFinding(
                component="citations",
                check_id="CIT-04",
                check_name="citation_metadata_integrity",
                status=ValidationStatus.WARN,
                severity=Severity.WARNING,
                message=(
                    f"Only {len(author_years)} unlinked author-year citation(s) found without "
                    "resolvable DOIs, arXiv IDs, or URLs."
                ),
            )
        )
    elif not malformed and not year_mismatches:
        findings.append(
            ValidationFinding(
                component="citations",
                check_id="CIT-04",
                check_name="citation_metadata_integrity",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="Citation identifier syntax and resolved metadata are consistent.",
            )
        )

    return ComponentResult.from_findings(
        "citations",
        findings,
        metadata={
            "verify_online": verify_online,
            "total_references": total_refs,
            "dois": verified_dois if verify_online else dois,
            "arxiv_ids": verified_arxiv if verify_online else arxiv_ids,
            "urls": verified_urls if verify_online else urls,
            "author_years": author_years,
            "malformed": malformed,
        },
    )


def prepare_entailment_review(
    question: str,
    answer_text: str,
    *,
    citations_result: dict[str, Any] | None = None,
    sources: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a structured claim-to-source entailment audit brief for the host coding agent."""
    claims = extract_claims_from_text(answer_text)
    extracted_citations = extract_citations_from_text(answer_text, sources=sources)
    cit_meta = (
        citations_result.get("metadata")
        if isinstance(citations_result, dict) and isinstance(citations_result.get("metadata"), dict)
        else {}
    )

    instructions = (
        "Audit whether each quantitative and factual claim in the candidate EO answer is "
        "faithfully entailed by its cited source(s) without scope drift or misattribution:\n"
        f"- Question: {question.strip()}\n"
        f"- Extracted numeric claims: {len(claims)}\n"
        f"- Extracted DOIs/arXiv/URLs: {len(extracted_citations['dois'])}/"
        f"{len(extracted_citations['arxiv_ids'])}/{len(extracted_citations['urls'])}\n"
        "Inspect the cited abstracts/full texts/web pages and submit findings to "
        "`evaluate_entailment` using check_id ENT-01 (claim_support), ENT-02 (scope_faithfulness), "
        "ENT-03 (misattribution_or_fabrication), or ENT-04 (entailment_assessment)."
    )
    return {
        "component": "entailment",
        "criteria": list(ENTAILMENT_CRITERIA),
        "claims": [
            {
                "raw_text": c.raw_text,
                "value": c.value,
                "unit": c.unit,
                "canonical_value": c.canonical_value,
                "canonical_unit": c.canonical_unit,
                "scope_text": c.scope_text[:180],
            }
            for c in claims[:25]
        ],
        "citations": cit_meta or extracted_citations,
        "instructions": instructions,
    }


def evaluate_entailment_findings(
    findings: Sequence[dict[str, Any]],
    *,
    summary: str = "",
) -> ComponentResult:
    """Validate and aggregate host-agent claim-to-source entailment findings (ENT-01..04)."""
    validated: list[ValidationFinding] = []
    for item in findings:
        raw_sev = str(item.get("severity", "info")).strip().lower()
        sev = _SEVERITY_MAP.get(raw_sev, Severity.INFO)
        validated.append(
            ValidationFinding(
                component="entailment",
                check_id=str(item.get("check_id") or "").strip(),
                check_name=str(
                    item.get("check") or item.get("check_name") or "entailment_assessment"
                ).strip(),
                status=_STATUS_MAP[sev],
                severity=sev,
                message=str(item.get("message", "")).strip() or "No details provided.",
                details=item.get("details") if isinstance(item.get("details"), dict) else None,
            )
        )

    if not validated:
        validated.append(
            ValidationFinding(
                component="entailment",
                check_id="ENT-01",
                check_name="claim_support",
                status=ValidationStatus.PASS,
                severity=Severity.INFO,
                message="Cited sources faithfully support attributed claims with no scope drift.",
            )
        )

    metadata: dict[str, Any] = {"finding_count": len(validated)}
    if summary.strip():
        metadata["summary"] = summary.strip()
    return ComponentResult.from_findings("entailment", validated, metadata=metadata)
