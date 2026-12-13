"""Deterministic GEE catalogue discovery, STAC metadata, and imagery availability."""

from __future__ import annotations

import contextlib
import json
import re
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geostars_gee_analysis.auth import initialize_gee
from geostars_gee_analysis.constants import BASE_URL, STAC_BASE_URL

_STAC_CACHE: dict[str, dict[str, Any] | None] = {}
_CACHE_TTL_SECONDS = 3600


def normalize_catalog_id(dataset_or_catalog_id: str) -> str:
    """Convert a slash-delimited GEE dataset ID to an underscore catalog ID."""
    return dataset_or_catalog_id.strip().replace("/", "_")


def fetch_stac_json(
    catalog_id: str,
    *,
    timeout: int = 30,
) -> dict[str, Any] | None:
    """Fetch STAC JSON metadata for a GEE dataset (cached in-memory)."""
    norm_id = normalize_catalog_id(catalog_id)
    if norm_id in _STAC_CACHE:
        return _STAC_CACHE[norm_id]

    provider = norm_id.split("_", maxsplit=1)[0]
    stac_url = f"{STAC_BASE_URL}/{provider}/{norm_id}.json"
    try:
        import requests

        resp = requests.get(stac_url, timeout=timeout)
        resp.raise_for_status()
        parsed = resp.json()
        result: dict[str, Any] | None = parsed if isinstance(parsed, dict) else None
    except Exception:
        result = None

    _STAC_CACHE[norm_id] = result
    return result


def list_datasets(
    *,
    query: str | None = None,
    limit: int | None = None,
    refresh: bool = False,
    resolve_stac_ids: bool = False,
    cache_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """List datasets from the GEE catalog (cached 1h on disk), with optional filtering."""
    cache_root = cache_dir or Path(tempfile.gettempdir())
    cache_file = cache_root / "geostars-gee-datasets.json"

    datasets: list[dict[str, Any]] | None = None
    if not refresh and cache_file.is_file():
        age = time.time() - cache_file.stat().st_mtime
        if age < _CACHE_TTL_SECONDS:
            loaded = json.loads(cache_file.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                datasets = loaded

    if datasets is None:
        import requests
        from bs4 import BeautifulSoup

        resp = requests.get(BASE_URL, timeout=30)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        datasets = []
        seen: set[str] = set()
        for link in soup.find_all("a", href=True):
            href = str(link["href"])
            if "/earth-engine/datasets/catalog/" not in href:
                continue
            id_part = href.split("/earth-engine/datasets/catalog/", maxsplit=1)[-1].strip("/")
            if not id_part or id_part in seen:
                continue
            seen.add(id_part)
            title = link.get_text(strip=True)
            full_url = f"https://developers.google.com{href}" if href.startswith("/") else href
            dataset_id: str | None = None
            if resolve_stac_ids:
                stac = fetch_stac_json(id_part)
                dataset_id = str(stac["id"]) if stac and stac.get("id") else None
            datasets.append(
                {
                    "catalog_id": id_part,
                    "title": title,
                    "description": title,
                    "url": full_url,
                    "dataset_id": dataset_id or "",
                }
            )
        cache_root.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(datasets, indent=2), encoding="utf-8")

    filtered = datasets
    if query:
        needle = query.lower()
        filtered = [
            d
            for d in filtered
            if needle in str(d.get("catalog_id", "")).lower()
            or needle in str(d.get("dataset_id", "")).lower()
            or needle in str(d.get("title", "")).lower()
        ]
    if limit is not None and limit >= 0:
        filtered = filtered[:limit]
    return filtered


def get_dataset_info(dataset_id: str, *, timeout: int = 30) -> dict[str, Any]:
    """Fetch a GEE dataset catalog page and convert it to stripped Markdown."""
    import requests

    url_id = normalize_catalog_id(dataset_id)
    url = f"{BASE_URL}/{url_id}"
    try:
        response = requests.get(url, timeout=timeout)
        if response.status_code == 404:
            return {"error": "Dataset not found", "id": dataset_id, "url": url}
        response.raise_for_status()

        text = _response_to_markdown(response)
        heading_pos = text.find("\n#")
        if heading_pos != -1:
            text = text[heading_pos:]

        half = len(text) // 2
        if "### Connect" in text[half:]:
            text = text[: text.find("### Connect", half)]
        if "Need to tell us more?" in text[half:]:
            text = text[: text.find("Need to tell us more?", half)]

        return {"dataset_id": dataset_id, "url": url, "markdown": text.strip()}
    except requests.exceptions.Timeout:
        return {"error": "Request timed out", "id": dataset_id, "url": url}
    except Exception as exc:
        return {"error": str(exc), "id": dataset_id, "url": url}


def _response_to_markdown(response: Any) -> str:
    try:
        from markitdown import MarkItDown

        converted = MarkItDown().convert_response(response)
        return str(converted.text_content)
    except Exception:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(response.text, "html.parser")
        return str(soup.get_text("\n"))


def extract_dataset_metadata_from_markdown(markdown_text: str) -> dict[str, Any]:
    """Parse section headers, pixel size, availability dates, and cadence from dataset Markdown."""
    matches = list(re.finditer(r"(?m)^(#{1,6})\s+(.+?)\s*$", markdown_text))
    sections: list[dict[str, Any]] = []
    for idx, m in enumerate(matches):
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(markdown_text)
        sections.append(
            {
                "section": m.group(2).strip(),
                "header_level": len(m.group(1)),
                "position": start,
                "content": markdown_text[start:end],
            }
        )

    pixel_size: str | None = None
    availability_start: str | None = None
    availability_end: str | None = None
    cadence: str | None = None

    for sec in sections:
        sec_name = sec["section"].lower()
        content_lower = sec["content"].lower()
        if sec_name == "bands" and pixel_size is None:
            m_px = re.search(r"\*\*pixel size\*\*(.*?)\*\*bands", content_lower, flags=re.DOTALL)
            if m_px:
                pixel_size = m_px.group(1).strip()
        if sec_name == "page summary":
            m_avail = re.search(
                r"dataset availability\s*:\s*(.*?)\n\n", content_lower, flags=re.DOTALL
            )
            if m_avail:
                raw_avail = m_avail.group(1).strip()
                if "\u2013" in raw_avail:
                    parts = raw_avail.split("\u2013", maxsplit=1)
                    availability_start, availability_end = parts[0].strip(), parts[1].strip()
                elif " - " in raw_avail:
                    parts = raw_avail.split(" - ", maxsplit=1)
                    availability_start, availability_end = parts[0].strip(), parts[1].strip()
            m_cad = re.search(r"\ncadence\s*:\s*(.*?)\n\n", content_lower, flags=re.DOTALL)
            if m_cad:
                cadence = m_cad.group(1).strip()

    return {
        "sections": sections,
        "pixel_size": pixel_size,
        "availability_start_date": availability_start,
        "availability_end_date": availability_end,
        "cadence": cadence,
    }


def extract_metadata(dataset_id: str) -> dict[str, Any]:
    """Fetch a dataset page and extract structured Markdown metadata."""
    info = get_dataset_info(dataset_id)
    if "error" in info:
        return info
    extracted = extract_dataset_metadata_from_markdown(info["markdown"])
    return {"dataset_id": dataset_id, **extracted}


def get_dataset_metadata(catalog_id: str) -> dict[str, Any]:
    """Return structured STAC metadata (bands, temporal interval, spatial bbox, revisit)."""
    norm_id = normalize_catalog_id(catalog_id)
    stac = fetch_stac_json(norm_id)
    if not stac:
        return {"error": "STAC metadata not found", "catalog_id": norm_id}

    bands = [
        b["name"]
        for b in stac.get("summaries", {}).get("eo:bands", [])
        if isinstance(b, dict) and b.get("name")
    ]
    temporal_interval = None
    with contextlib.suppress(KeyError, IndexError, TypeError):
        temporal_interval = stac["extent"]["temporal"]["interval"][0]

    spatial_bbox = None
    with contextlib.suppress(KeyError, IndexError, TypeError):
        spatial_bbox = stac["extent"]["spatial"]["bbox"][0]

    description = str(stac.get("description", ""))
    if len(description) > 500:
        description = description[:500] + "..."

    return {
        "catalog_id": norm_id,
        "dataset_id": stac.get("id"),
        "title": stac.get("title"),
        "description": description,
        "gee_type": stac.get("gee:type"),
        "temporal_interval": temporal_interval,
        "spatial_bbox": spatial_bbox,
        "revisit_interval": stac.get("gee:interval"),
        "bands": bands,
        "keywords": stac.get("keywords", []),
    }


def check_imagery_availability(
    dataset_id: str,
    start_date: str,
    end_date: str,
    *,
    north: float | None = None,
    south: float | None = None,
    east: float | None = None,
    west: float | None = None,
    max_cloud_cover: float | None = None,
    ee_module: Any | None = None,
) -> dict[str, Any]:
    """Query live GEE ImageCollection availability for a dataset, date range, and optional bbox."""
    bbox_vals = [north, south, east, west]
    provided = [v is not None for v in bbox_vals]
    if any(provided) and not all(provided):
        return {
            "error": (
                "Incomplete bounding box. All four parameters "
                "(north, south, east, west) must be provided together."
            ),
            "dataset_id": dataset_id,
        }
    has_bbox = all(provided)
    bbox_dict = (
        {"north": north, "south": south, "east": east, "west": west} if has_bbox else None
    )

    try:
        if ee_module is None:
            initialize_gee()
            import ee as _ee

            ee = _ee
        else:
            ee = ee_module

        collection = ee.ImageCollection(dataset_id).filterDate(start_date, end_date)
        if has_bbox:
            bbox_geom = ee.Geometry.Rectangle([west, south, east, north])
            collection = collection.filterBounds(bbox_geom)

        count = int(collection.size().getInfo())
        if count == 0:
            total_size = int(ee.ImageCollection(dataset_id).size().getInfo())
            stac_interval = None
            if total_size > 0:
                stac = fetch_stac_json(dataset_id)
                if stac:
                    with contextlib.suppress(KeyError, IndexError, TypeError):
                        stac_interval = stac["extent"]["temporal"]["interval"][0]
            message = "No images found matching the specified criteria."
            if total_size > 0:
                message = (
                    f"No images match the date filter, but the collection contains "
                    f"{total_size} images total. This dataset may use nominal timestamps "
                    "that do not match the documented availability range."
                )
            return {
                "dataset_id": dataset_id,
                "start_date": start_date,
                "end_date": end_date,
                "image_count": 0,
                "total_collection_size": total_size,
                "stac_temporal_interval": stac_interval,
                "message": message,
                "bounding_box": bbox_dict,
                "max_cloud_cover_filter": max_cloud_cover,
            }

        cloud_property: str | None = None
        first_props = collection.first().propertyNames().getInfo() or []
        for prop in ("CLOUDY_PIXEL_PERCENTAGE", "CLOUD_COVER", "CLOUD_COVER_LAND"):
            if prop in first_props:
                cloud_property = prop
                break

        if max_cloud_cover is not None and cloud_property:
            collection = collection.filter(ee.Filter.lte(cloud_property, max_cloud_cover))
            count = int(collection.size().getInfo())
            if count == 0:
                return {
                    "dataset_id": dataset_id,
                    "start_date": start_date,
                    "end_date": end_date,
                    "image_count": 0,
                    "message": f"No images found with {cloud_property} <= {max_cloud_cover}.",
                    "cloud_cover_property": cloud_property,
                    "bounding_box": bbox_dict,
                    "max_cloud_cover_filter": max_cloud_cover,
                }

        date_range = collection.reduceColumns(
            ee.Reducer.minMax(), ["system:time_start"]
        ).getInfo() or {}
        earliest_ms = date_range.get("min")
        latest_ms = date_range.get("max")
        earliest_date = (
            datetime.fromtimestamp(earliest_ms / 1000, tz=UTC).strftime("%Y-%m-%d")
            if earliest_ms
            else None
        )
        latest_date = (
            datetime.fromtimestamp(latest_ms / 1000, tz=UTC).strftime("%Y-%m-%d")
            if latest_ms
            else None
        )

        cloud_stats: dict[str, Any] | None = None
        if cloud_property:
            stats = collection.aggregate_stats(cloud_property).getInfo() or {}
            cloud_stats = {
                "property_name": cloud_property,
                "min": round(float(stats.get("min", 0.0)), 2),
                "max": round(float(stats.get("max", 0.0)), 2),
                "mean": round(float(stats.get("mean", 0.0)), 2),
            }
        elif max_cloud_cover is not None:
            cloud_stats = {
                "property_name": None,
                "message": (
                    "No cloud cover property found in this dataset. "
                    "Cloud filter was not applied."
                ),
            }

        sample_limit = min(count, 10)
        sample_list = (
            collection.sort("system:time_start")
            .limit(sample_limit)
            .aggregate_array("system:time_start")
            .getInfo()
            or []
        )
        sample_dates = [
            datetime.fromtimestamp(ts / 1000, tz=UTC).strftime("%Y-%m-%d")
            for ts in sample_list
        ]

        return {
            "dataset_id": dataset_id,
            "start_date": start_date,
            "end_date": end_date,
            "image_count": count,
            "date_range": {"earliest": earliest_date, "latest": latest_date},
            "cloud_cover_stats": cloud_stats,
            "sample_image_dates": sample_dates,
            "bounding_box": bbox_dict,
            "max_cloud_cover_filter": max_cloud_cover,
        }
    except Exception as exc:
        return {"error": str(exc), "dataset_id": dataset_id}
