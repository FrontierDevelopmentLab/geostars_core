"""Pydantic v2 parameter models for parametric GEE analysis commands."""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator

from geostars_gee_analysis.constants import (
    SPECTRAL_INDICES,
    VALID_COMPOSITE_METHODS,
    VALID_MULTI_PERIOD_ANALYSES,
    VALID_OPERATORS,
)


class RegionParams(BaseModel):
    """Base model for parameters defining a single region of interest."""

    latitude: float | None = Field(default=None, description="Latitude of point of interest.")
    longitude: float | None = Field(default=None, description="Longitude of point of interest.")
    region_geojson: str | None = Field(
        default=None, description="GeoJSON string defining the region of interest."
    )
    bounding_box: list[float] | None = Field(
        default=None,
        description="Bounding box as [min_lon, min_lat, max_lon, max_lat].",
    )
    buffer_m: int = Field(
        default=1000,
        gt=0,
        description="Buffer distance in meters around the point (used with latitude/longitude).",
    )

    @model_validator(mode="after")
    def _validate_region(self) -> RegionParams:
        has_lat = self.latitude is not None
        has_lon = self.longitude is not None
        if has_lat != has_lon:
            raise ValueError("Both latitude and longitude must be provided together.")

        coords_provided = has_lat and has_lon
        geojson_provided = self.region_geojson is not None
        bbox_provided = self.bounding_box is not None
        count = sum([coords_provided, geojson_provided, bbox_provided])
        if count == 0:
            raise ValueError(
                "Provide one of latitude/longitude, region_geojson, or bounding_box."
            )
        if count > 1:
            raise ValueError(
                "Provide only one of latitude/longitude, region_geojson, or bounding_box."
            )
        if bbox_provided and self.bounding_box is not None and len(self.bounding_box) != 4:
            raise ValueError(
                "bounding_box must contain exactly four coordinates: "
                "[min_lon, min_lat, max_lon, max_lat]."
            )
        return self


class DownloadParams(RegionParams):
    """Parameters for downloading satellite imagery as GeoTIFF(s)."""

    start_date: str = Field(..., description="Start date (YYYY-MM-DD).")
    end_date: str = Field(..., description="End date (YYYY-MM-DD).")
    scale: int = Field(default=10, gt=0, description="Pixel resolution in meters.")
    bands: str | None = Field(default="B4,B3,B2", description="Comma-separated band names.")
    dataset: str = Field(
        default="COPERNICUS/S2_SR_HARMONIZED",
        description="GEE ImageCollection ID.",
    )
    max_cloud_cover: float | None = Field(
        default=20.0, ge=0.0, le=100.0, description="Maximum cloud cover percentage."
    )
    cloud_filter_property: str | None = Field(default=None)
    image_count: int = Field(default=1, ge=1, description="Number of least cloudy images.")


class ComputeIndexParams(RegionParams):
    """Parameters for computing a spectral index or custom band math expression."""

    start_date: str
    end_date: str
    dataset: str = "COPERNICUS/S2_SR_HARMONIZED"
    index_name: str | None = None
    expression: str | None = None
    scale: int = Field(default=10, gt=0)
    max_cloud_cover: float | None = Field(default=20.0, ge=0.0, le=100.0)
    cloud_filter_property: str | None = None
    download: bool = False

    @model_validator(mode="after")
    def _validate_index_or_expression(self) -> ComputeIndexParams:
        has_index = self.index_name is not None
        has_expr = self.expression is not None
        if has_index == has_expr:
            raise ValueError("Provide exactly one of index_name or expression.")
        if self.index_name is not None and self.index_name.upper() not in SPECTRAL_INDICES:
            raise ValueError(
                f"Unknown index_name '{self.index_name}'. "
                f"Supported: {', '.join(sorted(SPECTRAL_INDICES))}."
            )
        return self


class ZonalStatsParams(RegionParams):
    """Parameters for computing zonal statistics over bands or a spectral index."""

    start_date: str
    end_date: str
    dataset: str = "COPERNICUS/S2_SR_HARMONIZED"
    bands: str | None = None
    index_name: str | None = None
    scale: int = Field(default=10, gt=0)
    max_cloud_cover: float | None = Field(default=20.0, ge=0.0, le=100.0)
    cloud_filter_property: str | None = None
    reducers: str = "mean,median,min,max,stdDev"
    download: bool = False


class TemporalCompositeParams(RegionParams):
    """Parameters for creating and downloading a temporal composite."""

    start_date: str
    end_date: str
    dataset: str = "COPERNICUS/S2_SR_HARMONIZED"
    method: str = "median"
    bands: str | None = "B4,B3,B2"
    scale: int = Field(default=10, gt=0)
    max_cloud_cover: float | None = Field(default=20.0, ge=0.0, le=100.0)
    cloud_filter_property: str | None = None

    @model_validator(mode="after")
    def _validate_method(self) -> TemporalCompositeParams:
        if self.method not in VALID_COMPOSITE_METHODS:
            raise ValueError(
                f"Invalid method '{self.method}'. "
                f"Must be one of: {', '.join(sorted(VALID_COMPOSITE_METHODS))}."
            )
        return self


class MaskByRasterParams(RegionParams):
    """Parameters for masking imagery by an ancillary raster value range."""

    start_date: str
    end_date: str
    dataset: str = "COPERNICUS/S2_SR_HARMONIZED"
    mask_dataset: str
    mask_band: str
    mask_min: float | None = None
    mask_max: float | None = None
    bands: str | None = None
    index_name: str | None = None
    expression: str | None = None
    scale: int = Field(default=10, gt=0)
    max_cloud_cover: float | None = Field(default=20.0, ge=0.0, le=100.0)
    cloud_filter_property: str | None = None
    reducers: str = "mean,median,min,max,stdDev"
    download: bool = False

    @model_validator(mode="after")
    def _validate_mask_range(self) -> MaskByRasterParams:
        if self.mask_min is None and self.mask_max is None:
            raise ValueError("At least one of mask_min or mask_max must be provided.")
        return self


class ThresholdAreaParams(RegionParams):
    """Parameters for computing the area of pixels meeting a threshold condition."""

    start_date: str
    end_date: str
    dataset: str = "COPERNICUS/S2_SR_HARMONIZED"
    band: str | None = None
    index_name: str | None = None
    expression: str | None = None
    threshold: float
    operator: str = "gte"
    mask_dataset: str | None = None
    mask_band: str | None = None
    mask_min: float | None = None
    mask_max: float | None = None
    scale: int = Field(default=10, gt=0)
    max_cloud_cover: float | None = Field(default=20.0, ge=0.0, le=100.0)
    cloud_filter_property: str | None = None
    pixel_mask_band: str | None = None
    pixel_mask_min: float | None = None
    pixel_mask_max: float | None = None

    @model_validator(mode="after")
    def _validate_target_and_operator(self) -> ThresholdAreaParams:
        targets = sum(x is not None for x in (self.band, self.index_name, self.expression))
        if targets != 1:
            raise ValueError("Provide exactly one of band, index_name, or expression.")
        if self.operator not in VALID_OPERATORS:
            raise ValueError(
                f"Invalid operator '{self.operator}'. "
                f"Must be one of: {', '.join(sorted(VALID_OPERATORS))}."
            )
        return self


class DateRange(BaseModel):
    """Labelled date range for multi-period comparison."""

    label: str = Field(..., min_length=1)
    start_date: str
    end_date: str


class MultiPeriodParams(RegionParams):
    """Parameters for running the same analysis across two or more date ranges."""

    periods: list[DateRange] = Field(..., min_length=2)
    dataset: str = "COPERNICUS/S2_SR_HARMONIZED"
    analysis: str = "zonal_stats"
    band: str | None = None
    bands: str | None = None
    index_name: str | None = None
    expression: str | None = None
    threshold: float | None = None
    operator: str = "gte"
    reducers: str = "mean,median,min,max"
    mask_dataset: str | None = None
    mask_band: str | None = None
    mask_min: float | None = None
    mask_max: float | None = None
    scale: int = Field(default=10, gt=0)
    max_cloud_cover: float | None = Field(default=20.0, ge=0.0, le=100.0)
    cloud_filter_property: str | None = None
    pixel_mask_band: str | None = None
    pixel_mask_min: float | None = None
    pixel_mask_max: float | None = None
    temporal_method: str = "composite"

    @model_validator(mode="after")
    def _validate_multi_period(self) -> MultiPeriodParams:
        if self.analysis not in VALID_MULTI_PERIOD_ANALYSES:
            raise ValueError(
                f"Invalid analysis '{self.analysis}'. "
                f"Must be one of: {', '.join(sorted(VALID_MULTI_PERIOD_ANALYSES))}."
            )
        if self.analysis == "threshold_area" and self.threshold is None:
            raise ValueError("threshold is required when analysis='threshold_area'.")
        if self.operator not in VALID_OPERATORS:
            raise ValueError(
                f"Invalid operator '{self.operator}'. "
                f"Must be one of: {', '.join(sorted(VALID_OPERATORS))}."
            )
        if self.temporal_method not in {"composite", "daily_mean"}:
            raise ValueError("temporal_method must be 'composite' or 'daily_mean'.")
        return self
