"""Deterministic keyless scholarly API clients (OpenAlex, arXiv, CrossRef) & classifiers."""

from __future__ import annotations

import logging
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable, Sequence
from typing import Any
from urllib.parse import urlparse

from geostars_litwebreview.models import AuthorityTier, ExternalSource, SourceType

logger = logging.getLogger(__name__)

OPENALEX_WORKS_URL = "https://api.openalex.org/works"
ARXIV_API_URL = "https://export.arxiv.org/api/query"
CROSSREF_WORKS_URL = "https://api.crossref.org/works"

_USER_AGENT = "GeoSTARS-LitWebReview/0.8 (+https://agentskills.io)"
_ARXIV_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}

_GOV_AGENCY_DOMAINS: tuple[str, ...] = (
    ".gov",
    ".gob.",
    ".gouv.",
    "esa.int",
    "copernicus.eu",
    "emergency.copernicus.eu",
    "climate.copernicus.eu",
    "ecmwf.int",
    "eumetsat.int",
    "wmo.int",
    "ipcc.ch",
    "unep.org",
    "fao.org",
    "who.int",
    "reliefweb.int",
    "unosat.org",
    "aemet.es",
    "ign.es",
    "chj.es",
    "meteofrance.fr",
    "metoffice.gov.uk",
    "bom.gov.au",
    "dwd.de",
    "jaxa.jp",
    "inpe.br",
    "isro.gov.in",
    "csa-asc.gc.ca",
    "noaa.gov",
    "nasa.gov",
    "usgs.gov",
    "earthobservatory.nasa.gov",
    "europa.eu",
)

_SCI_COMMUNITY_DOMAINS: tuple[str, ...] = (
    "wgms.ch",
    "nsidc.org",
    "globalforestwatch.org",
    "carbonbrief.org",
    "worldweatherattribution.org",
    "glims.org",
    "cryosphere",
    "egu.eu",
    "agu.org",
    "ieee.org",
    "zenodo.org",
    "figshare.com",
    "researchgate.net",
    ".edu",
    ".ac.uk",
    "ethz.ch",
    "cnrs.fr",
    "csic.es",
    "mpg.de",
)

_JOURNAL_DOMAINS: tuple[str, ...] = (
    "doi.org",
    "nature.com",
    "science.org",
    "sciencedirect.com",
    "springer.com",
    "wiley.com",
    "tandfonline.com",
    "mdpi.com",
    "frontiersin.org",
    "copernicus.org",
    "iopscience.iop.org",
    "pnas.org",
    "journals.ametsoc.org",
    "agupubs.onlinelibrary.wiley.com",
    "ieeexplore.ieee.org",
    "oup.com",
    "cambridge.org",
    "plos.org",
    "cell.com",
    "thelancet.com",
    "pubmed.ncbi.nlm.nih.gov",
    "europepmc.org",
    "openalex.org",
)

_NEWS_DOMAINS: tuple[str, ...] = (
    "reuters.com",
    "apnews.com",
    "bbc.com",
    "bbc.co.uk",
    "theguardian.com",
    "nytimes.com",
    "washingtonpost.com",
    "elpais.com",
    "lemonde.fr",
    "bloomberg.com",
    "ft.com",
    "cnn.com",
    "aljazeera.com",
    "dw.com",
    "euronews.com",
    "phys.org",
    "sciencedaily.com",
    "eos.org",
    "newscientist.com",
    "scientificamerican.com",
)

HttpGetter = Callable[[str, dict[str, Any], int], tuple[int, str]]


def _default_http_get(url: str, params: dict[str, Any], timeout: int) -> tuple[int, str]:
    import requests

    resp = requests.get(
        url,
        params=params,
        headers={"User-Agent": _USER_AGENT},
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.status_code, resp.text


def normalize_doi(raw: str) -> str:
    """Normalize DOI strings to bare lowercase ``10.xxxx/...`` form."""
    text = raw.strip()
    if not text:
        return ""
    for prefix in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "doi:"):
        if text.lower().startswith(prefix):
            text = text[len(prefix) :].strip()
    return text.lower()


def classify_source_type_and_tier(
    *,
    url: str = "",
    doi: str = "",
    arxiv_id: str = "",
    venue_or_org: str = "",
    hint_type: SourceType | None = None,
) -> tuple[SourceType, AuthorityTier]:
    """Classify an external source into canonical ``SourceType`` and ``AuthorityTier``."""
    host = urlparse(url.strip()).netloc.lower() if url.strip() else ""
    venue_lower = venue_or_org.lower()

    inferred_type: SourceType
    if hint_type is not None and hint_type != "other_web":
        inferred_type = hint_type
    elif (
        arxiv_id.strip()
        or "arxiv.org" in host
        or "biorxiv.org" in host
        or "essopenarchive" in host
    ):
        inferred_type = "arxiv_preprint"
    elif any(tok in host for tok in _GOV_AGENCY_DOMAINS) or any(
        kw in venue_lower
        for kw in (
            "copernicus",
            "esa",
            "nasa",
            "usgs",
            "noaa",
            "aemet",
            "ipcc",
            "wmo",
            "ministry",
            "agency",
            "geological survey",
            "meteorological",
        )
    ):
        inferred_type = "government_agency"
    elif any(tok in host for tok in _JOURNAL_DOMAINS) or bool(normalize_doi(doi)):
        inferred_type = "journal_article"
    elif any(tok in host for tok in _SCI_COMMUNITY_DOMAINS) or any(
        kw in venue_lower
        for kw in ("attribution", "observatory", "consortium", "monitoring service", "university")
    ):
        inferred_type = "scientific_community"
    elif any(tok in host for tok in _NEWS_DOMAINS):
        inferred_type = "news_media"
    else:
        inferred_type = hint_type or "other_web"

    tier_map: dict[SourceType, AuthorityTier] = {
        "journal_article": "tier1_authoritative",
        "government_agency": "tier1_authoritative",
        "arxiv_preprint": "tier2_scientific_preprint",
        "scientific_community": "tier2_scientific_preprint",
        "news_media": "tier3_news_report",
        "other_web": "tier4_general_web",
    }
    return inferred_type, tier_map[inferred_type]


def _reconstruct_openalex_abstract(inv_index: Any, max_chars: int = 400) -> str:
    if not isinstance(inv_index, dict):
        return ""
    pos_words: list[tuple[int, str]] = []
    for word, positions in inv_index.items():
        if isinstance(word, str) and isinstance(positions, list):
            for pos in positions:
                if isinstance(pos, int):
                    pos_words.append((pos, word))
    if not pos_words:
        return ""
    pos_words.sort(key=lambda pair: pair[0])
    text = " ".join(w for _, w in pos_words).strip()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def search_openalex(
    query: str,
    *,
    max_results: int = 8,
    from_year: int | None = None,
    timeout: int = 20,
    http_get: HttpGetter | None = None,
) -> list[ExternalSource]:
    """Query the keyless OpenAlex works API for peer-reviewed articles and reports."""
    import json

    getter = http_get or _default_http_get
    params: dict[str, Any] = {
        "search": query.strip(),
        "per-page": max(1, min(int(max_results), 25)),
    }
    if from_year is not None:
        params["filter"] = f"from_publication_date:{int(from_year)}-01-01"

    _, raw_text = getter(OPENALEX_WORKS_URL, params, timeout)
    payload = json.loads(raw_text)
    results = payload.get("results") if isinstance(payload, dict) else []
    if not isinstance(results, list):
        return []

    sources: list[ExternalSource] = []
    for item in results:
        if not isinstance(item, dict):
            continue
        title = str(item.get("display_name") or item.get("title") or "").strip()
        if not title:
            continue
        doi = normalize_doi(str(item.get("doi") or ""))
        primary_loc = item.get("primary_location") or {}
        src_obj = primary_loc.get("source") if isinstance(primary_loc, dict) else None
        venue = (
            str(src_obj.get("display_name") or "").strip() if isinstance(src_obj, dict) else ""
        )
        landing = (
            str(primary_loc.get("landing_page_url") or "").strip()
            if isinstance(primary_loc, dict)
            else ""
        )
        oa_url = ""
        open_access = item.get("open_access")
        if isinstance(open_access, dict):
            oa_url = str(open_access.get("oa_url") or "").strip()
        url = oa_url or landing or (f"https://doi.org/{doi}" if doi else str(item.get("id") or ""))

        authors: list[str] = []
        for auth in item.get("authorships") or []:
            if isinstance(auth, dict):
                author_obj = auth.get("author")
                if isinstance(author_obj, dict) and author_obj.get("display_name"):
                    authors.append(str(author_obj["display_name"]).strip())
            if len(authors) >= 5:
                break

        work_type = str(item.get("type") or "").lower()
        hint: SourceType = "arxiv_preprint" if work_type == "preprint" else "journal_article"
        if work_type == "report":
            hint = "scientific_community"
        stype, tier = classify_source_type_and_tier(
            url=url,
            doi=doi,
            venue_or_org=venue,
            hint_type=hint,
        )
        year_val = item.get("publication_year")
        year = int(year_val) if isinstance(year_val, int) and 1800 <= year_val <= 2100 else None
        cited = item.get("cited_by_count")
        cited_int = int(cited) if isinstance(cited, int) and cited >= 0 else None

        sources.append(
            ExternalSource(
                title=title,
                url=url,
                doi=doi,
                source_type=stype,
                authority_tier=tier,
                venue_or_org=venue or "OpenAlex",
                authors=authors,
                year=year,
                published_date=str(item.get("publication_date") or ""),
                cited_by_count=cited_int,
                key_finding=_reconstruct_openalex_abstract(item.get("abstract_inverted_index")),
                discovered_via="openalex",
            )
        )
    return sources


def search_arxiv(
    query: str,
    *,
    max_results: int = 8,
    from_year: int | None = None,
    timeout: int = 20,
    http_get: HttpGetter | None = None,
) -> list[ExternalSource]:
    """Query the keyless arXiv Atom XML API for preprints."""
    getter = http_get or _default_http_get
    params: dict[str, Any] = {
        "search_query": f"all:{query.strip()}",
        "start": 0,
        "max_results": max(1, min(int(max_results), 25)),
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    _, raw_xml = getter(ARXIV_API_URL, params, timeout)
    root = ET.fromstring(raw_xml)

    sources: list[ExternalSource] = []
    for entry in root.findall("atom:entry", _ARXIV_NS):
        title_el = entry.find("atom:title", _ARXIV_NS)
        title = " ".join((title_el.text or "").split()) if title_el is not None else ""
        if not title:
            continue
        id_el = entry.find("atom:id", _ARXIV_NS)
        url = (id_el.text or "").strip() if id_el is not None else ""
        arxiv_match = re.search(r"/abs/([^\s/?#]+)", url)
        arxiv_id = arxiv_match.group(1) if arxiv_match else ""

        pub_el = entry.find("atom:published", _ARXIV_NS)
        pub_str = (pub_el.text or "").strip()[:10] if pub_el is not None else ""
        year: int | None = None
        if len(pub_str) >= 4 and pub_str[:4].isdigit():
            y = int(pub_str[:4])
            if 1800 <= y <= 2100:
                year = y
        if from_year is not None and year is not None and year < from_year:
            continue

        authors: list[str] = []
        for auth_el in entry.findall("atom:author", _ARXIV_NS):
            name_el = auth_el.find("atom:name", _ARXIV_NS)
            if name_el is not None and name_el.text:
                authors.append(name_el.text.strip())
            if len(authors) >= 5:
                break

        sum_el = entry.find("atom:summary", _ARXIV_NS)
        summary = " ".join((sum_el.text or "").split()) if sum_el is not None else ""
        if len(summary) > 400:
            summary = summary[:397].rstrip() + "..."

        doi_el = entry.find("arxiv:doi", _ARXIV_NS)
        doi = normalize_doi(doi_el.text or "") if doi_el is not None else ""

        sources.append(
            ExternalSource(
                title=title,
                url=url,
                doi=doi,
                arxiv_id=arxiv_id,
                source_type="arxiv_preprint",
                authority_tier="tier2_scientific_preprint",
                venue_or_org="arXiv",
                authors=authors,
                year=year,
                published_date=pub_str,
                key_finding=summary,
                discovered_via="arxiv",
            )
        )
    return sources


def search_crossref(
    query: str,
    *,
    max_results: int = 8,
    from_year: int | None = None,
    timeout: int = 20,
    http_get: HttpGetter | None = None,
) -> list[ExternalSource]:
    """Query the keyless CrossRef works API for journal articles and technical reports."""
    import json

    getter = http_get or _default_http_get
    params: dict[str, Any] = {
        "query": query.strip(),
        "rows": max(1, min(int(max_results), 25)),
    }
    if from_year is not None:
        params["filter"] = f"from-pub-date:{int(from_year)}"

    _, raw_text = getter(CROSSREF_WORKS_URL, params, timeout)
    payload = json.loads(raw_text)
    msg = payload.get("message") if isinstance(payload, dict) else {}
    items = msg.get("items") if isinstance(msg, dict) else []
    if not isinstance(items, list):
        return []

    sources: list[ExternalSource] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        titles = item.get("title") or []
        title = str(titles[0]).strip() if isinstance(titles, list) and titles else ""
        if not title:
            continue
        doi = normalize_doi(str(item.get("DOI") or ""))
        url = str(item.get("URL") or (f"https://doi.org/{doi}" if doi else "")).strip()
        containers = item.get("container-title") or []
        venue = (
            str(containers[0]).strip()
            if isinstance(containers, list) and containers
            else str(item.get("publisher") or "").strip()
        )

        year: int | None = None
        for date_key in ("published", "published-print", "published-online", "issued"):
            d_obj = item.get(date_key)
            if isinstance(d_obj, dict):
                parts = d_obj.get("date-parts")
                if isinstance(parts, list) and parts and isinstance(parts[0], list) and parts[0]:
                    raw_y = parts[0][0]
                    if isinstance(raw_y, int) and 1800 <= raw_y <= 2100:
                        year = raw_y
                        break

        authors: list[str] = []
        for auth in item.get("author") or []:
            if isinstance(auth, dict):
                given = str(auth.get("given") or "").strip()
                family = str(auth.get("family") or "").strip()
                full = f"{given} {family}".strip() or str(auth.get("name") or "").strip()
                if full:
                    authors.append(full)
            if len(authors) >= 5:
                break

        raw_type = str(item.get("type") or "").lower()
        hint: SourceType = "scientific_community" if "report" in raw_type else "journal_article"
        stype, tier = classify_source_type_and_tier(
            url=url,
            doi=doi,
            venue_or_org=venue,
            hint_type=hint,
        )
        cited = item.get("is-referenced-by-count")
        cited_int = int(cited) if isinstance(cited, int) and cited >= 0 else None

        sources.append(
            ExternalSource(
                title=title,
                url=url,
                doi=doi,
                source_type=stype,
                authority_tier=tier,
                venue_or_org=venue or "CrossRef",
                authors=authors,
                year=year,
                cited_by_count=cited_int,
                discovered_via="crossref",
            )
        )
    return sources


def _title_dedupe_key(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", title.lower())


def deduplicate_sources(sources: Sequence[ExternalSource]) -> list[ExternalSource]:
    """Deduplicate sources by DOI, arXiv ID, normalized URL, or normalized title."""
    seen_doi: set[str] = set()
    seen_arxiv: set[str] = set()
    seen_url: set[str] = set()
    seen_title: set[str] = set()
    out: list[ExternalSource] = []

    for src in sources:
        doi_norm = normalize_doi(src.doi)
        arxiv_norm = src.arxiv_id.strip().lower().split("v", maxsplit=1)[0] if src.arxiv_id else ""
        url_norm = src.url.strip().rstrip("/").lower()
        title_norm = _title_dedupe_key(src.title)

        if (
            (doi_norm and doi_norm in seen_doi)
            or (arxiv_norm and arxiv_norm in seen_arxiv)
            or (url_norm and url_norm in seen_url)
            or (title_norm and title_norm in seen_title)
        ):
            continue

        stype, tier = classify_source_type_and_tier(
            url=src.url,
            doi=doi_norm,
            arxiv_id=src.arxiv_id,
            venue_or_org=src.venue_or_org,
            hint_type=src.source_type,
        )
        enriched = src.model_copy(
            update={
                "doi": doi_norm,
                "source_type": stype,
                "authority_tier": src.authority_tier or tier,
            }
        )
        out.append(enriched)
        if doi_norm:
            seen_doi.add(doi_norm)
        if arxiv_norm:
            seen_arxiv.add(arxiv_norm)
        if url_norm:
            seen_url.add(url_norm)
        if title_norm:
            seen_title.add(title_norm)
    return out


def search_scholarly_sources(
    query: str,
    *,
    backends: Sequence[str] = ("openalex", "arxiv", "crossref"),
    max_results: int = 8,
    from_year: int | None = None,
    timeout: int = 20,
    http_get: HttpGetter | None = None,
) -> dict[str, Any]:
    """Run multi-backend scholarly search with graceful per-backend error isolation."""
    all_hits: list[ExternalSource] = []
    errors: dict[str, str] = {}
    counts: dict[str, int] = {}

    dispatch = {
        "openalex": search_openalex,
        "arxiv": search_arxiv,
        "crossref": search_crossref,
    }
    for backend in backends:
        key = backend.strip().lower()
        fn = dispatch.get(key)
        if fn is None:
            errors[key] = f"Unsupported scholarly backend '{backend}'."
            continue
        try:
            hits = fn(
                query,
                max_results=max_results,
                from_year=from_year,
                timeout=timeout,
                http_get=http_get,
            )
            counts[key] = len(hits)
            all_hits.extend(hits)
        except Exception as exc:
            logger.warning("Scholarly search backend '%s' failed: %s", key, exc)
            errors[key] = str(exc)
            counts[key] = 0

    deduped = deduplicate_sources(all_hits)
    return {
        "query": query,
        "backends": list(backends),
        "raw_counts": counts,
        "errors": errors,
        "total_unique": len(deduped),
        "sources": [s.model_dump() for s in deduped],
    }
