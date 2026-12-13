"""Composable lazy Google Earth Engine PipelineNodes for SyncInProcessDAGRunner."""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Any, ClassVar

from geostars_core.core.types import ArtifactRef
from geostars_core.pipelines import ExecutionContext, NodeOutput, PipelineNode
from geostars_gee_analysis.constants import (
    MAX_PIXELS_PER_DOWNLOAD,
    SPECTRAL_INDICES,
    build_ee_reducer,
)
from geostars_gee_analysis.models import RegionParams

logger = logging.getLogger(__name__)


def build_ee_region(ee: Any, params: RegionParams) -> Any:
    """Convert ``RegionParams`` into a lazy ``ee.Geometry``."""
    if params.region_geojson:
        geojson_dict = json.loads(params.region_geojson)
        return ee.Geometry(geojson_dict)
    if params.bounding_box is not None:
        min_lon, min_lat, max_lon, max_lat = params.bounding_box
        coords = [
            [min_lon, min_lat],
            [max_lon, min_lat],
            [max_lon, max_lat],
            [min_lon, max_lat],
            [min_lon, min_lat],
        ]
        return ee.Geometry.Polygon(coords)
    point = ee.Geometry.Point([params.longitude, params.latitude])
    return point.buffer(params.buffer_m)


def build_ee_collection(
    ee: Any,
    dataset: str,
    start_date: str,
    end_date: str,
    region: Any,
    max_cloud_cover: float | None = 20.0,
    cloud_filter_property: str | None = None,
) -> Any:
    """Build a date-, bounds-, and optionally cloud-filtered lazy ``ee.ImageCollection``."""
    collection = ee.ImageCollection(dataset).filterDate(start_date, end_date).filterBounds(region)
    if cloud_filter_property and max_cloud_cover is not None:
        collection = collection.filter(ee.Filter.lt(cloud_filter_property, max_cloud_cover))
    elif dataset.startswith("COPERNICUS/S2") and max_cloud_cover is not None:
        collection = collection.filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", max_cloud_cover))
    elif dataset.startswith("LANDSAT") and max_cloud_cover is not None:
        collection = collection.filter(ee.Filter.lt("CLOUD_COVER", max_cloud_cover))
    return collection


def apply_pixel_mask(
    ee: Any,
    image: Any,
    pixel_mask_band: str,
    pixel_mask_min: float | None = None,
    pixel_mask_max: float | None = None,
) -> Any:
    """Mask pixels by an inclusive value range on an intra-image QA band."""
    qa = image.select(pixel_mask_band)
    mask = ee.Image.constant(1)
    if pixel_mask_min is not None:
        mask = mask.And(qa.gte(pixel_mask_min))
    if pixel_mask_max is not None:
        mask = mask.And(qa.lte(pixel_mask_max))
    return image.updateMask(mask)


def apply_ancillary_mask(
    ee: Any,
    image: Any,
    mask_dataset: str,
    mask_band: str,
    mask_min: float | None = None,
    mask_max: float | None = None,
) -> Any:
    """Apply an inclusive value-range mask derived from an ancillary ``ee.Image``."""
    ancillary = ee.Image(mask_dataset).select(mask_band)
    mask = ee.Image.constant(1)
    if mask_min is not None:
        mask = mask.And(ancillary.gte(mask_min))
    if mask_max is not None:
        mask = mask.And(ancillary.lte(mask_max))
    return image.updateMask(mask)


def resolve_target_image(
    composite: Any,
    *,
    index_name: str | None = None,
    expression: str | None = None,
    bands: str | None = None,
) -> tuple[Any, str]:
    """Resolve an index, expression, or band subset from a composite ``ee.Image``."""
    if index_name:
        name = index_name.upper()
        if name not in SPECTRAL_INDICES:
            raise ValueError(
                f"Unknown index_name '{name}'. Supported: {', '.join(sorted(SPECTRAL_INDICES))}."
            )
        spec = SPECTRAL_INDICES[name]
        band_names: dict[str, str] = spec["bands"]
        if len(band_names) == 2:
            img = composite.normalizedDifference(list(band_names.values())).rename(name)
        else:
            band_map = {k: composite.select(v) for k, v in band_names.items()}
            img = composite.expression(spec["formula"], band_map).rename(name)
        return img, name

    if expression:
        band_info = composite.bandNames().getInfo() or []
        band_map = {b: composite.select(b) for b in band_info}
        img = composite.expression(expression, band_map).rename("custom_index")
        return img, "custom"

    if bands:
        band_list = [b.strip() for b in bands.split(",") if b.strip()]
        return composite.select(band_list), ",".join(band_list)

    return composite, "all_bands"


def check_and_split_region(ee: Any, region: Any, scale: int) -> list[Any]:
    """Recursively split an ``ee.Geometry`` into quadrants if estimated pixels exceed limit."""
    try:
        proj = ee.Projection("EPSG:4326").atScale(scale)
        pixel_area_image = ee.Image.pixelArea().reproject(proj)
        area = float(region.area(maxError=1).getInfo())
        pixel_area_at_centroid = (
            pixel_area_image.reduceRegion(
                reducer=ee.Reducer.first(),
                geometry=region.centroid(maxError=1),
                scale=scale,
            )
            .get("area")
            .getInfo()
        )
        if not pixel_area_at_centroid:
            raise ValueError("Could not determine pixel area.")
        total_pixels = area / float(pixel_area_at_centroid)
    except Exception as exc:
        logger.warning("Could not estimate region pixel count (%s); splitting.", exc)
        total_pixels = MAX_PIXELS_PER_DOWNLOAD + 1

    if total_pixels <= MAX_PIXELS_PER_DOWNLOAD:
        return [region]

    tiles: list[Any] = []
    for quad in split_region_quadrants(ee, region):
        tiles.extend(check_and_split_region(ee, quad, scale))
    return tiles


def split_region_quadrants(ee: Any, region: Any) -> list[Any]:
    """Split an ``ee.Geometry`` bounding box into 4 rectangular quadrants."""
    bounds = region.bounds().getInfo()["coordinates"][0]
    center = region.centroid(maxError=1).getInfo()["coordinates"]
    lon_c, lat_c = center[0], center[1]
    min_lon, min_lat = bounds[0][0], bounds[0][1]
    max_lon, max_lat = bounds[2][0], bounds[2][1]
    return [
        ee.Geometry.Rectangle([min_lon, min_lat, lon_c, lat_c]),
        ee.Geometry.Rectangle([lon_c, min_lat, max_lon, lat_c]),
        ee.Geometry.Rectangle([min_lon, lat_c, lon_c, max_lat]),
        ee.Geometry.Rectangle([lon_c, lat_c, max_lon, max_lat]),
    ]


def download_with_fallback(
    ee: Any,
    image: Any,
    region: Any,
    scale: int,
    prefix: str,
    *,
    output_dir: Path,
    depth: int = 0,
) -> list[str]:
    """Download a GeoTIFF with recursive quadrant split and scale backoff on size limits."""
    output_dir.mkdir(parents=True, exist_ok=True)
    download_region = region.bounds().getInfo()["coordinates"]
    download_params = {
        "scale": scale,
        "region": json.dumps(download_region),
        "format": "GEO_TIFF",
    }
    try:
        import requests

        url = image.getDownloadURL(download_params)
        file_path = output_dir / f"{prefix}.tif"
        with requests.get(url, stream=True, timeout=120) as resp:
            resp.raise_for_status()
            with file_path.open("wb") as handle:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        handle.write(chunk)
        return [str(file_path.resolve())]
    except Exception as exc:
        err_msg = str(exc)
        if "Total request size" in err_msg and "must be less than or equal to" in err_msg:
            if depth < 2:
                files: list[str] = []
                for idx, sub in enumerate(split_region_quadrants(ee, region), start=1):
                    files.extend(
                        download_with_fallback(
                            ee,
                            image,
                            sub,
                            scale,
                            f"{prefix}_q{idx}",
                            output_dir=output_dir,
                            depth=depth + 1,
                        )
                    )
                return files
            if scale < 160 and depth < 5:
                new_scale = min(scale * 2, 160)
                return download_with_fallback(
                    ee,
                    image,
                    region,
                    new_scale,
                    f"{prefix}_s{new_scale}",
                    output_dir=output_dir,
                    depth=depth + 1,
                )
            logger.warning("Giving up download for %s after fallbacks: %s", prefix, err_msg)
            return []
        raise


class BuildRegionNode(PipelineNode):
    """Build a lazy ``ee.Geometry`` from ``RegionParams``."""

    node_type: ClassVar[str] = "gee.build_region"

    def execute(
        self, context: ExecutionContext, inputs: Mapping[str, Any], params: Any
    ) -> NodeOutput:
        ee = context.get_resource("ee")
        region_params: RegionParams = params["region_params"]
        region = build_ee_region(ee, region_params)
        return NodeOutput(values={"region": region})


class BuildCollectionNode(PipelineNode):
    """Build and filter a lazy ``ee.ImageCollection`` and verify non-empty count."""

    node_type: ClassVar[str] = "gee.build_collection"

    def execute(
        self, context: ExecutionContext, inputs: Mapping[str, Any], params: Any
    ) -> NodeOutput:
        ee = context.get_resource("ee")
        region = inputs["region"]
        collection = build_ee_collection(
            ee,
            params["dataset"],
            params["start_date"],
            params["end_date"],
            region,
            params.get("max_cloud_cover", 20.0),
            params.get("cloud_filter_property"),
        )
        count = int(collection.size().getInfo())
        if count > 0:
            select_bands = params.get("select_bands")
            if select_bands:
                band_list = [b.strip() for b in select_bands.split(",") if b.strip()]
                collection = collection.select(band_list)
            pixel_mask_band = params.get("pixel_mask_band")
            if pixel_mask_band:
                p_min = params.get("pixel_mask_min")
                p_max = params.get("pixel_mask_max")
                collection = collection.map(
                    lambda img: apply_pixel_mask(ee, img, pixel_mask_band, p_min, p_max)
                )
        return NodeOutput(
            values={"collection": collection, "count": count},
            metadata={"image_count": count, "dataset": params["dataset"]},
        )


class CompositeImageNode(PipelineNode):
    """Reduce a lazy ``ee.ImageCollection`` into a single composite ``ee.Image``."""

    node_type: ClassVar[str] = "gee.composite"

    def execute(
        self, context: ExecutionContext, inputs: Mapping[str, Any], params: Any
    ) -> NodeOutput:
        count = int(inputs["count"])
        if count == 0:
            return NodeOutput(values={"image": None, "count": 0})
        collection = inputs["collection"]
        method = params.get("method", "median")
        if method == "median":
            composite = collection.median()
        elif method == "mosaic":
            composite = collection.sort("system:time_start", False).mosaic()
        elif method == "greenest":
            def _add_ndvi(img: Any) -> Any:
                return img.addBands(img.normalizedDifference(["B8", "B4"]).rename("NDVI"))

            composite = collection.map(_add_ndvi).qualityMosaic("NDVI")
        elif method == "most_recent":
            composite = collection.sort("system:time_start", False).first()
        else:
            raise ValueError(f"Unknown composite method '{method}'.")
        return NodeOutput(values={"image": composite, "count": count})


class ResolveTargetImageNode(PipelineNode):
    """Derive a spectral index, band math expression, or band subset on a composite image."""

    node_type: ClassVar[str] = "gee.resolve_target"

    def execute(
        self, context: ExecutionContext, inputs: Mapping[str, Any], params: Any
    ) -> NodeOutput:
        image = inputs["image"]
        if image is None:
            return NodeOutput(values={"image": None, "label": ""})
        target, label = resolve_target_image(
            image,
            index_name=params.get("index_name"),
            expression=params.get("expression"),
            bands=params.get("bands"),
        )
        return NodeOutput(values={"image": target, "label": label})


class AncillaryMaskNode(PipelineNode):
    """Apply an optional ancillary raster mask (e.g., DEM or land cover) to a lazy image."""

    node_type: ClassVar[str] = "gee.ancillary_mask"

    def execute(
        self, context: ExecutionContext, inputs: Mapping[str, Any], params: Any
    ) -> NodeOutput:
        image = inputs["image"]
        mask_dataset = params.get("mask_dataset")
        if image is None or not mask_dataset:
            return NodeOutput(values={"image": image})
        ee = context.get_resource("ee")
        masked = apply_ancillary_mask(
            ee,
            image,
            mask_dataset,
            params["mask_band"],
            params.get("mask_min"),
            params.get("mask_max"),
        )
        return NodeOutput(values={"image": masked})


class ReduceRegionStatsNode(PipelineNode):
    """Materialize zonal summary statistics and optional GeoTIFF download URL."""

    node_type: ClassVar[str] = "gee.reduce_stats"

    def execute(
        self, context: ExecutionContext, inputs: Mapping[str, Any], params: Any
    ) -> NodeOutput:
        image = inputs["image"]
        if image is None:
            return NodeOutput(values={"error": "No images found matching the specified filters."})
        ee = context.get_resource("ee")
        region = inputs["region"]
        reducer = build_ee_reducer(params["reducers"], ee_module=ee)
        stats = image.reduceRegion(
            reducer=reducer,
            geometry=region,
            scale=params["scale"],
            maxPixels=1e9,
        ).getInfo()

        values: dict[str, Any] = {"stats": stats}
        if params.get("include_region_area", False):
            values["region_area_m2"] = region.area(maxError=1).getInfo()
        if params.get("download", False):
            dl_params = {
                "scale": params["scale"],
                "region": json.dumps(region.bounds().getInfo()["coordinates"]),
                "format": "GEO_TIFF",
            }
            values["download_url"] = image.getDownloadURL(dl_params)
        return NodeOutput(values=values)


class ThresholdAreaNode(PipelineNode):
    """Materialize area of pixels satisfying a threshold comparison."""

    node_type: ClassVar[str] = "gee.threshold_area"

    def execute(
        self, context: ExecutionContext, inputs: Mapping[str, Any], params: Any
    ) -> NodeOutput:
        image = inputs["image"]
        if image is None:
            return NodeOutput(values={"error": "No images found matching the specified filters."})
        ee = context.get_resource("ee")
        region = inputs["region"]
        operator = params["operator"]
        threshold = params["threshold"]
        binary = getattr(image, operator)(threshold)
        area_m2 = (
            ee.Image.pixelArea()
            .updateMask(binary)
            .reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=region,
                scale=params["scale"],
                maxPixels=1e9,
            )
            .get("area")
            .getInfo()
            or 0.0
        )
        area_m2 = float(area_m2)
        region_area_m2 = float(region.area(maxError=1).getInfo() or 0.0)
        return NodeOutput(
            values={
                "area_km2": area_m2 / 1e6,
                "area_m2": area_m2,
                "region_area_km2": region_area_m2 / 1e6,
                "fraction": area_m2 / region_area_m2 if region_area_m2 > 0 else 0.0,
            }
        )


class DownloadImageNode(PipelineNode):
    """Clip and download a lazy composite ``ee.Image`` into ``output_dir``."""

    node_type: ClassVar[str] = "gee.download_image"

    def execute(
        self, context: ExecutionContext, inputs: Mapping[str, Any], params: Any
    ) -> NodeOutput:
        image = inputs["image"]
        if image is None:
            return NodeOutput(values={"error": "No images found matching the specified filters."})
        ee = context.get_resource("ee")
        region = inputs["region"]
        clipped = image.clip(region)
        output_dir = Path(params["output_dir"])
        files = download_with_fallback(
            ee,
            clipped,
            region,
            params["scale"],
            params["prefix"],
            output_dir=output_dir,
        )
        artifacts = {
            f"tif_{idx}": ArtifactRef(
                artifact_id=Path(f).name, uri=f, media_type="image/tiff"
            )
            for idx, f in enumerate(files, start=1)
        }
        return NodeOutput(values={"files": files}, artifacts=artifacts)
