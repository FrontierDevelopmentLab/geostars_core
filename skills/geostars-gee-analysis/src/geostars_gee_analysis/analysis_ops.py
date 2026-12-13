"""Parametric GEE analyses orchestrated via geostars_core.pipelines.SyncInProcessDAGRunner."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from geostars_core.pipelines import (
    BackendProvider,
    InputBinding,
    NodeRegistry,
    NodeSpec,
    PipelineSpec,
    SyncInProcessDAGRunner,
)
from geostars_gee_analysis.auth import GEEBackendProvider
from geostars_gee_analysis.models import (
    ComputeIndexParams,
    DownloadParams,
    MaskByRasterParams,
    MultiPeriodParams,
    TemporalCompositeParams,
    ThresholdAreaParams,
    ZonalStatsParams,
)
from geostars_gee_analysis.nodes import (
    AncillaryMaskNode,
    BuildCollectionNode,
    BuildRegionNode,
    CompositeImageNode,
    DownloadImageNode,
    ReduceRegionStatsNode,
    ResolveTargetImageNode,
    ThresholdAreaNode,
    apply_ancillary_mask,
    apply_pixel_mask,
    build_ee_collection,
    build_ee_region,
    check_and_split_region,
    download_with_fallback,
)


def build_gee_runner(*, backend: BackendProvider | None = None) -> SyncInProcessDAGRunner:
    """Construct a ``SyncInProcessDAGRunner`` registered with lazy GEE nodes."""
    registry = NodeRegistry("node")
    for node in (
        BuildRegionNode(),
        BuildCollectionNode(),
        CompositeImageNode(),
        ResolveTargetImageNode(),
        AncillaryMaskNode(),
        ReduceRegionStatsNode(),
        ThresholdAreaNode(),
        DownloadImageNode(),
    ):
        registry.register(node.node_type, node)
    active_backend: BackendProvider = backend if backend is not None else GEEBackendProvider()
    return SyncInProcessDAGRunner(registry, backends=[active_backend])


def compute_index(
    params: ComputeIndexParams,
    *,
    backend: BackendProvider | None = None,
) -> dict[str, Any]:
    """Compute a spectral index or custom expression over a region via DAG runner."""
    spec = PipelineSpec(
        name="gee-compute-index",
        nodes=[
            NodeSpec(id="region", node_type="gee.build_region", params={"region_params": params}),
            NodeSpec(
                id="collection",
                node_type="gee.build_collection",
                inputs={"region": InputBinding.from_ref("region.region")},
                params={
                    "dataset": params.dataset,
                    "start_date": params.start_date,
                    "end_date": params.end_date,
                    "max_cloud_cover": params.max_cloud_cover,
                    "cloud_filter_property": params.cloud_filter_property,
                },
            ),
            NodeSpec(
                id="composite",
                node_type="gee.composite",
                inputs={
                    "collection": InputBinding.from_ref("collection.collection"),
                    "count": InputBinding.from_ref("collection.count"),
                },
                params={"method": "median"},
            ),
            NodeSpec(
                id="target",
                node_type="gee.resolve_target",
                inputs={"image": InputBinding.from_ref("composite.image")},
                params={"index_name": params.index_name, "expression": params.expression},
            ),
            NodeSpec(
                id="stats",
                node_type="gee.reduce_stats",
                inputs={
                    "image": InputBinding.from_ref("target.image"),
                    "region": InputBinding.from_ref("region.region"),
                },
                params={
                    "reducers": "mean,min,max,stdDev,median",
                    "scale": params.scale,
                    "download": params.download,
                },
            ),
        ],
    )
    run = build_gee_runner(backend=backend).run(spec)
    count = int(run.get_value("collection", "count"))
    if count == 0:
        return {"error": "No images found matching the specified filters."}
    res: dict[str, Any] = {
        "index": run.get_value("target", "label"),
        "image_count_in_collection": count,
        "stats": run.get_value("stats", "stats"),
    }
    if params.download:
        res["download_url"] = run.get_value("stats", "download_url")
    return res


def zonal_statistics(
    params: ZonalStatsParams,
    *,
    backend: BackendProvider | None = None,
) -> dict[str, Any]:
    """Compute zonal statistics for bands or a spectral index via DAG runner."""
    spec = PipelineSpec(
        name="gee-zonal-statistics",
        nodes=[
            NodeSpec(id="region", node_type="gee.build_region", params={"region_params": params}),
            NodeSpec(
                id="collection",
                node_type="gee.build_collection",
                inputs={"region": InputBinding.from_ref("region.region")},
                params={
                    "dataset": params.dataset,
                    "start_date": params.start_date,
                    "end_date": params.end_date,
                    "max_cloud_cover": params.max_cloud_cover,
                    "cloud_filter_property": params.cloud_filter_property,
                },
            ),
            NodeSpec(
                id="composite",
                node_type="gee.composite",
                inputs={
                    "collection": InputBinding.from_ref("collection.collection"),
                    "count": InputBinding.from_ref("collection.count"),
                },
                params={"method": "median"},
            ),
            NodeSpec(
                id="target",
                node_type="gee.resolve_target",
                inputs={"image": InputBinding.from_ref("composite.image")},
                params={"index_name": params.index_name, "bands": params.bands},
            ),
            NodeSpec(
                id="stats",
                node_type="gee.reduce_stats",
                inputs={
                    "image": InputBinding.from_ref("target.image"),
                    "region": InputBinding.from_ref("region.region"),
                },
                params={
                    "reducers": params.reducers,
                    "scale": params.scale,
                    "include_region_area": True,
                    "download": params.download,
                },
            ),
        ],
    )
    run = build_gee_runner(backend=backend).run(spec)
    count = int(run.get_value("collection", "count"))
    if count == 0:
        return {"error": "No images found matching the specified filters."}
    res: dict[str, Any] = {
        "dataset": params.dataset,
        "region_area_m2": run.get_value("stats", "region_area_m2"),
        "image_count_in_collection": count,
        "statistics": run.get_value("stats", "stats"),
    }
    if params.download:
        res["download_url"] = run.get_value("stats", "download_url")
    return res


def temporal_composite(
    params: TemporalCompositeParams,
    *,
    output_dir: Path = Path("downloads"),
    backend: BackendProvider | None = None,
) -> dict[str, Any]:
    """Create a temporal composite and download GeoTIFF(s) into ``output_dir``."""
    prefix = f"composite_{params.method}_{params.start_date}_{params.end_date}"
    spec = PipelineSpec(
        name="gee-temporal-composite",
        nodes=[
            NodeSpec(id="region", node_type="gee.build_region", params={"region_params": params}),
            NodeSpec(
                id="collection",
                node_type="gee.build_collection",
                inputs={"region": InputBinding.from_ref("region.region")},
                params={
                    "dataset": params.dataset,
                    "start_date": params.start_date,
                    "end_date": params.end_date,
                    "max_cloud_cover": params.max_cloud_cover,
                    "cloud_filter_property": params.cloud_filter_property,
                },
            ),
            NodeSpec(
                id="composite",
                node_type="gee.composite",
                inputs={
                    "collection": InputBinding.from_ref("collection.collection"),
                    "count": InputBinding.from_ref("collection.count"),
                },
                params={"method": params.method},
            ),
            NodeSpec(
                id="target",
                node_type="gee.resolve_target",
                inputs={"image": InputBinding.from_ref("composite.image")},
                params={"bands": params.bands},
            ),
            NodeSpec(
                id="download",
                node_type="gee.download_image",
                inputs={
                    "image": InputBinding.from_ref("target.image"),
                    "region": InputBinding.from_ref("region.region"),
                },
                params={
                    "scale": params.scale,
                    "prefix": prefix,
                    "output_dir": str(output_dir),
                },
            ),
        ],
    )
    run = build_gee_runner(backend=backend).run(spec)
    count = int(run.get_value("collection", "count"))
    if count == 0:
        return {"error": "No images found matching the specified filters."}
    files = run.get_value("download", "files")
    return {
        "method": params.method,
        "files": files,
        "message": f"Created {params.method} composite from {count} images.",
        "image_count_in_collection": count,
    }


def mask_by_raster(
    params: MaskByRasterParams,
    *,
    backend: BackendProvider | None = None,
) -> dict[str, Any]:
    """Mask satellite imagery with an ancillary raster and compute zonal stats."""
    spec = PipelineSpec(
        name="gee-mask-by-raster",
        nodes=[
            NodeSpec(id="region", node_type="gee.build_region", params={"region_params": params}),
            NodeSpec(
                id="collection",
                node_type="gee.build_collection",
                inputs={"region": InputBinding.from_ref("region.region")},
                params={
                    "dataset": params.dataset,
                    "start_date": params.start_date,
                    "end_date": params.end_date,
                    "max_cloud_cover": params.max_cloud_cover,
                    "cloud_filter_property": params.cloud_filter_property,
                },
            ),
            NodeSpec(
                id="composite",
                node_type="gee.composite",
                inputs={
                    "collection": InputBinding.from_ref("collection.collection"),
                    "count": InputBinding.from_ref("collection.count"),
                },
                params={"method": "median"},
            ),
            NodeSpec(
                id="target",
                node_type="gee.resolve_target",
                inputs={"image": InputBinding.from_ref("composite.image")},
                params={
                    "index_name": params.index_name,
                    "expression": params.expression,
                    "bands": params.bands,
                },
            ),
            NodeSpec(
                id="masked",
                node_type="gee.ancillary_mask",
                inputs={"image": InputBinding.from_ref("target.image")},
                params={
                    "mask_dataset": params.mask_dataset,
                    "mask_band": params.mask_band,
                    "mask_min": params.mask_min,
                    "mask_max": params.mask_max,
                },
            ),
            NodeSpec(
                id="stats",
                node_type="gee.reduce_stats",
                inputs={
                    "image": InputBinding.from_ref("masked.image"),
                    "region": InputBinding.from_ref("region.region"),
                },
                params={
                    "reducers": params.reducers,
                    "scale": params.scale,
                    "download": params.download,
                },
            ),
        ],
    )
    run = build_gee_runner(backend=backend).run(spec)
    count = int(run.get_value("collection", "count"))
    if count == 0:
        return {"error": "No images found matching the specified filters."}
    mask_range: dict[str, float] = {}
    if params.mask_min is not None:
        mask_range["min"] = params.mask_min
    if params.mask_max is not None:
        mask_range["max"] = params.mask_max
    res: dict[str, Any] = {
        "mask_dataset": params.mask_dataset,
        "mask_band": params.mask_band,
        "mask_range": mask_range,
        "image_count_in_collection": count,
        "stats": run.get_value("stats", "stats"),
    }
    if params.download:
        res["download_url"] = run.get_value("stats", "download_url")
    return res


def threshold_area(
    params: ThresholdAreaParams,
    *,
    backend: BackendProvider | None = None,
) -> dict[str, Any]:
    """Compute area of pixels satisfying a threshold condition via DAG runner."""
    spec = PipelineSpec(
        name="gee-threshold-area",
        nodes=[
            NodeSpec(id="region", node_type="gee.build_region", params={"region_params": params}),
            NodeSpec(
                id="collection",
                node_type="gee.build_collection",
                inputs={"region": InputBinding.from_ref("region.region")},
                params={
                    "dataset": params.dataset,
                    "start_date": params.start_date,
                    "end_date": params.end_date,
                    "max_cloud_cover": params.max_cloud_cover,
                    "cloud_filter_property": params.cloud_filter_property,
                    "pixel_mask_band": params.pixel_mask_band,
                    "pixel_mask_min": params.pixel_mask_min,
                    "pixel_mask_max": params.pixel_mask_max,
                },
            ),
            NodeSpec(
                id="composite",
                node_type="gee.composite",
                inputs={
                    "collection": InputBinding.from_ref("collection.collection"),
                    "count": InputBinding.from_ref("collection.count"),
                },
                params={"method": "median"},
            ),
            NodeSpec(
                id="target",
                node_type="gee.resolve_target",
                inputs={"image": InputBinding.from_ref("composite.image")},
                params={
                    "index_name": params.index_name,
                    "expression": params.expression,
                    "bands": params.band,
                },
            ),
            NodeSpec(
                id="masked",
                node_type="gee.ancillary_mask",
                inputs={"image": InputBinding.from_ref("target.image")},
                params={
                    "mask_dataset": params.mask_dataset,
                    "mask_band": params.mask_band,
                    "mask_min": params.mask_min,
                    "mask_max": params.mask_max,
                },
            ),
            NodeSpec(
                id="area",
                node_type="gee.threshold_area",
                inputs={
                    "image": InputBinding.from_ref("masked.image"),
                    "region": InputBinding.from_ref("region.region"),
                },
                params={
                    "operator": params.operator,
                    "threshold": params.threshold,
                    "scale": params.scale,
                },
            ),
        ],
    )
    run = build_gee_runner(backend=backend).run(spec)
    count = int(run.get_value("collection", "count"))
    if count == 0:
        return {"error": "No images found matching the specified filters."}
    return {
        "area_km2": run.get_value("area", "area_km2"),
        "area_m2": run.get_value("area", "area_m2"),
        "region_area_km2": run.get_value("area", "region_area_km2"),
        "fraction": run.get_value("area", "fraction"),
        "threshold": params.threshold,
        "operator": params.operator,
        "image_count_in_collection": count,
    }


def download_satellite_image(
    params: DownloadParams,
    *,
    output_dir: Path = Path("downloads"),
    backend: BackendProvider | None = None,
) -> dict[str, Any]:
    """Download least-cloudy GeoTIFF satellite imagery with automatic AOI tiling."""
    from geostars_core.pipelines import ExecutionContext

    active_backend: BackendProvider = backend if backend is not None else GEEBackendProvider()
    ctx = ExecutionContext(pipeline_name="gee-download-satellite-image")
    active_backend.setup(ctx)
    try:
        ee = ctx.get_resource("ee")
        region = build_ee_region(ee, params)
        tiles = check_and_split_region(ee, region, params.scale)

        downloaded_files: list[str] = []
        for i, tile_region in enumerate(tiles):
            collection = build_ee_collection(
                ee,
                params.dataset,
                params.start_date,
                params.end_date,
                tile_region,
                params.max_cloud_cover,
                params.cloud_filter_property,
            )
            if int(collection.size().getInfo()) == 0:
                continue

            sort_prop = params.cloud_filter_property or (
                "CLOUDY_PIXEL_PERCENTAGE"
                if params.dataset.startswith("COPERNICUS/S2")
                else "CLOUD_COVER"
                if params.dataset.startswith("LANDSAT")
                else "system:time_start"
            )
            image_list = collection.sort(sort_prop).limit(params.image_count).toList(
                params.image_count
            )
            num_found = int(image_list.size().getInfo())
            for j in range(num_found):
                image = ee.Image(image_list.get(j))
                date_str = ee.Date(image.get("system:time_start")).format("YYYYMMdd").getInfo()
                if params.bands:
                    band_list = [b.strip() for b in params.bands.split(",") if b.strip()]
                    selected = image.select(band_list)
                else:
                    selected = image
                prefix = f"gee_image_{date_str}_t{i + 1}_n{j + 1}"
                downloaded_files.extend(
                    download_with_fallback(
                        ee,
                        selected,
                        tile_region,
                        params.scale,
                        prefix,
                        output_dir=output_dir,
                    )
                )

        message = (
            f"Successfully downloaded {len(downloaded_files)} image(s) "
            f"across {len(tiles)} tile(s)."
        )
        return {"files": downloaded_files, "message": message}
    finally:
        active_backend.teardown(ctx)


def multi_period_analysis(
    params: MultiPeriodParams,
    *,
    backend: BackendProvider | None = None,
) -> dict[str, Any]:
    """Run zonal_stats, threshold_area, or index_stats across two or more date ranges."""
    from geostars_core.pipelines import ExecutionContext

    active_backend: BackendProvider = backend if backend is not None else GEEBackendProvider()
    results: list[dict[str, Any]] = []

    if params.analysis == "threshold_area" and params.temporal_method == "daily_mean":
        ctx = ExecutionContext(pipeline_name="gee-multi-period-daily-mean")
        active_backend.setup(ctx)
        try:
            ee = ctx.get_resource("ee")
            region = build_ee_region(ee, params)
            select_bands = params.band or params.bands
            band_name = select_bands or "custom_index"
            for period in params.periods:
                collection = build_ee_collection(
                    ee,
                    params.dataset,
                    period.start_date,
                    period.end_date,
                    region,
                    params.max_cloud_cover,
                    params.cloud_filter_property,
                )
                count = int(collection.size().getInfo())
                if count == 0:
                    results.append(
                        {
                            "label": period.label,
                            "start_date": period.start_date,
                            "end_date": period.end_date,
                            "error": "No images found.",
                        }
                    )
                    continue
                if select_bands and not params.index_name and not params.expression:
                    band_list = [b.strip() for b in select_bands.split(",") if b.strip()]
                    collection = collection.select(band_list)
                if params.pixel_mask_band:
                    p_band = params.pixel_mask_band
                    collection = collection.map(
                        lambda img, pb=p_band: apply_pixel_mask(
                            ee, img, pb, params.pixel_mask_min, params.pixel_mask_max
                        )
                    )

                def _compute_image_area(img: Any) -> Any:
                    target = img.select([band_name])
                    if params.mask_dataset and params.mask_band:
                        target = apply_ancillary_mask(
                            ee,
                            target,
                            params.mask_dataset,
                            params.mask_band,
                            params.mask_min,
                            params.mask_max,
                        )
                    binary = getattr(target, params.operator)(params.threshold)
                    area = (
                        ee.Image.pixelArea()
                        .updateMask(binary)
                        .reduceRegion(
                            reducer=ee.Reducer.sum(),
                            geometry=region,
                            scale=params.scale,
                            maxPixels=1e9,
                        )
                        .get("area")
                    )
                    return img.set("_daily_area", area)

                with_areas = collection.map(_compute_image_area)
                area_list = with_areas.aggregate_array("_daily_area")
                mean_area_m2 = float(
                    ee.List(area_list).reduce(ee.Reducer.mean()).getInfo() or 0.0
                )
                results.append(
                    {
                        "label": period.label,
                        "start_date": period.start_date,
                        "end_date": period.end_date,
                        "image_count": count,
                        "mean_daily_area_km2": mean_area_m2 / 1e6,
                        "mean_daily_area_m2": mean_area_m2,
                    }
                )
        finally:
            active_backend.teardown(ctx)
        return {
            "analysis": params.analysis,
            "period_count": len(params.periods),
            "results": results,
        }

    # Composite mode across periods using SyncInProcessDAGRunner
    for period in params.periods:
        if params.analysis == "threshold_area":
            assert params.threshold is not None
            period_res = threshold_area(
                ThresholdAreaParams(
                    latitude=params.latitude,
                    longitude=params.longitude,
                    region_geojson=params.region_geojson,
                    bounding_box=params.bounding_box,
                    buffer_m=params.buffer_m,
                    start_date=period.start_date,
                    end_date=period.end_date,
                    dataset=params.dataset,
                    band=params.band or params.bands,
                    index_name=params.index_name,
                    expression=params.expression,
                    threshold=params.threshold,
                    operator=params.operator,
                    mask_dataset=params.mask_dataset,
                    mask_band=params.mask_band,
                    mask_min=params.mask_min,
                    mask_max=params.mask_max,
                    scale=params.scale,
                    max_cloud_cover=params.max_cloud_cover,
                    cloud_filter_property=params.cloud_filter_property,
                    pixel_mask_band=params.pixel_mask_band,
                    pixel_mask_min=params.pixel_mask_min,
                    pixel_mask_max=params.pixel_mask_max,
                ),
                backend=active_backend,
            )
            if "error" in period_res:
                results.append(
                    {
                        "label": period.label,
                        "start_date": period.start_date,
                        "end_date": period.end_date,
                        "error": period_res["error"],
                    }
                )
            else:
                results.append(
                    {
                        "label": period.label,
                        "start_date": period.start_date,
                        "end_date": period.end_date,
                        "image_count": period_res["image_count_in_collection"],
                        "area_km2": period_res["area_km2"],
                        "area_m2": period_res["area_m2"],
                    }
                )
        else:
            spec = PipelineSpec(
                name=f"gee-multi-period-{period.label}",
                nodes=[
                    NodeSpec(
                        id="region",
                        node_type="gee.build_region",
                        params={"region_params": params},
                    ),
                    NodeSpec(
                        id="collection",
                        node_type="gee.build_collection",
                        inputs={"region": InputBinding.from_ref("region.region")},
                        params={
                            "dataset": params.dataset,
                            "start_date": period.start_date,
                            "end_date": period.end_date,
                            "max_cloud_cover": params.max_cloud_cover,
                            "cloud_filter_property": params.cloud_filter_property,
                            "select_bands": (
                                params.band or params.bands
                                if not params.index_name and not params.expression
                                else None
                            ),
                            "pixel_mask_band": params.pixel_mask_band,
                            "pixel_mask_min": params.pixel_mask_min,
                            "pixel_mask_max": params.pixel_mask_max,
                        },
                    ),
                    NodeSpec(
                        id="composite",
                        node_type="gee.composite",
                        inputs={
                            "collection": InputBinding.from_ref("collection.collection"),
                            "count": InputBinding.from_ref("collection.count"),
                        },
                        params={"method": "median"},
                    ),
                    NodeSpec(
                        id="target",
                        node_type="gee.resolve_target",
                        inputs={"image": InputBinding.from_ref("composite.image")},
                        params={
                            "index_name": params.index_name,
                            "expression": params.expression,
                            "bands": params.band or params.bands,
                        },
                    ),
                    NodeSpec(
                        id="masked",
                        node_type="gee.ancillary_mask",
                        inputs={"image": InputBinding.from_ref("target.image")},
                        params={
                            "mask_dataset": params.mask_dataset,
                            "mask_band": params.mask_band,
                            "mask_min": params.mask_min,
                            "mask_max": params.mask_max,
                        },
                    ),
                    NodeSpec(
                        id="stats",
                        node_type="gee.reduce_stats",
                        inputs={
                            "image": InputBinding.from_ref("masked.image"),
                            "region": InputBinding.from_ref("region.region"),
                        },
                        params={"reducers": params.reducers, "scale": params.scale},
                    ),
                ],
            )
            run = build_gee_runner(backend=active_backend).run(spec)
            count = int(run.get_value("collection", "count"))
            if count == 0:
                results.append(
                    {
                        "label": period.label,
                        "start_date": period.start_date,
                        "end_date": period.end_date,
                        "error": "No images found.",
                    }
                )
            else:
                results.append(
                    {
                        "label": period.label,
                        "start_date": period.start_date,
                        "end_date": period.end_date,
                        "image_count": count,
                        "stats": run.get_value("stats", "stats"),
                    }
                )

    return {
        "analysis": params.analysis,
        "period_count": len(params.periods),
        "results": results,
    }
