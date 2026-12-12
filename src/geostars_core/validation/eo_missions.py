"""Curated offline Earth Observation mission, sensor physics, and physical bounds catalog."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class EOMissionSpec(BaseModel):
    """Reference technical specifications for an Earth Observation satellite or dataset."""

    model_config = ConfigDict(frozen=True)

    mission_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    aliases: tuple[str, ...] = ()
    start_year: int
    end_year: int | None = None
    modalities: tuple[str, ...] = ()
    nominal_resolutions_m: tuple[float, ...] = ()
    bands: tuple[str, ...] = ()
    has_optical: bool = False
    has_thermal: bool = False
    has_sar: bool = False
    has_lidar: bool = False
    has_gravimetry: bool = False
    static_epoch: bool = False
    notes: str = ""


class PhysicalBoundSpec(BaseModel):
    """Expected physical numeric bounds for a canonical EO quantity or spectral index."""

    model_config = ConfigDict(frozen=True)

    metric: str = Field(..., min_length=1)
    aliases: tuple[str, ...] = ()
    min_value: float | None = None
    max_value: float | None = None
    unit: str = ""
    description: str = ""


EO_MISSION_CATALOG: tuple[EOMissionSpec, ...] = (
    EOMissionSpec(
        mission_id="sentinel-1",
        name="Sentinel-1 (C-band SAR)",
        aliases=(
            "sentinel-1",
            "sentinel 1",
            "s1_grd",
            "copernicus/s1",
            "sentinel-1a",
            "sentinel-1b",
        ),
        start_year=2014,
        end_year=None,
        modalities=("sar", "radar"),
        nominal_resolutions_m=(10.0, 20.0, 40.0),
        bands=("VV", "VH", "HH", "HV", "angle"),
        has_sar=True,
        notes="C-band (~5.405 GHz) active SAR; cloud-penetrating; no optical or thermal bands.",
    ),
    EOMissionSpec(
        mission_id="sentinel-2",
        name="Sentinel-2 (MSI Optical)",
        aliases=(
            "sentinel-2",
            "sentinel 2",
            "s2_sr",
            "copernicus/s2",
            "sentinel-2a",
            "sentinel-2b",
        ),
        start_year=2015,
        end_year=None,
        modalities=("optical", "multispectral"),
        nominal_resolutions_m=(10.0, 20.0, 60.0),
        bands=(
            "B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B8A", "B9", "B10", "B11", "B12",
            "QA60", "SCL",
        ),
        has_optical=True,
        has_thermal=False,
        notes=(
            "13 optical/NIR/SWIR bands (443-2190 nm) at 10/20/60 m; "
            "no thermal infrared (LST) band."
        ),
    ),
    EOMissionSpec(
        mission_id="sentinel-3",
        name="Sentinel-3 (OLCI / SLSTR / SRAL)",
        aliases=("sentinel-3", "sentinel 3", "olci", "slstr", "copernicus/s3"),
        start_year=2016,
        end_year=None,
        modalities=("optical", "thermal", "altimetry"),
        nominal_resolutions_m=(300.0, 500.0, 1000.0),
        bands=("Oa01", "Oa08", "Oa17", "S7", "S8", "S9"),
        has_optical=True,
        has_thermal=True,
        notes="OLCI optical (300 m) and SLSTR thermal/fire (500-1000 m) + SRAL radar altimeter.",
    ),
    EOMissionSpec(
        mission_id="sentinel-5p",
        name="Sentinel-5P (TROPOMI)",
        aliases=("sentinel-5p", "sentinel 5p", "tropomi", "copernicus/s5p"),
        start_year=2017,
        end_year=None,
        modalities=("atmospheric", "spectrometer"),
        nominal_resolutions_m=(3500.0, 5500.0, 7000.0),
        bands=("NO2", "SO2", "CO", "CH4", "O3", "HCHO", "AER_AI"),
        notes="Atmospheric trace-gas spectrometer (~3.5x5.5 km); not a high-res surface imager.",
    ),
    EOMissionSpec(
        mission_id="landsat-5",
        name="Landsat 5 (TM)",
        aliases=("landsat-5", "landsat 5", "landsat/lt05"),
        start_year=1984,
        end_year=2013,
        modalities=("optical", "thermal"),
        nominal_resolutions_m=(30.0, 120.0),
        bands=(
            "B1", "B2", "B3", "B4", "B5", "B6", "B7",
            "SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B7", "ST_B6",
        ),
        has_optical=True,
        has_thermal=True,
        notes="Thematic Mapper (1984-2013): 30 m optical/SWIR + 120 m thermal B6.",
    ),
    EOMissionSpec(
        mission_id="landsat-7",
        name="Landsat 7 (ETM+)",
        aliases=("landsat-7", "landsat 7", "landsat/le07"),
        start_year=1999,
        end_year=2024,
        modalities=("optical", "thermal"),
        nominal_resolutions_m=(15.0, 30.0, 60.0),
        bands=(
            "B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8",
            "SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B7", "ST_B6",
        ),
        has_optical=True,
        has_thermal=True,
        notes="ETM+ (1999-2024); Scan Line Corrector failed May 31, 2003 (SLC-off stripes).",
    ),
    EOMissionSpec(
        mission_id="landsat-8",
        name="Landsat 8 (OLI / TIRS)",
        aliases=("landsat-8", "landsat 8", "landsat/lc08"),
        start_year=2013,
        end_year=None,
        modalities=("optical", "thermal"),
        nominal_resolutions_m=(15.0, 30.0, 100.0),
        bands=(
            "B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9", "B10", "B11",
            "SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6", "SR_B7", "ST_B10",
        ),
        has_optical=True,
        has_thermal=True,
        notes="Launched Feb 2013: 30 m OLI optical (15 m pan B8) + 100 m TIRS thermal B10/B11.",
    ),
    EOMissionSpec(
        mission_id="landsat-9",
        name="Landsat 9 (OLI-2 / TIRS-2)",
        aliases=("landsat-9", "landsat 9", "landsat/lc09"),
        start_year=2021,
        end_year=None,
        modalities=("optical", "thermal"),
        nominal_resolutions_m=(15.0, 30.0, 100.0),
        bands=(
            "B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9", "B10", "B11",
            "SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6", "SR_B7", "ST_B10",
        ),
        has_optical=True,
        has_thermal=True,
        notes="Launched Sep 2021: 14-bit OLI-2 + TIRS-2 paired with Landsat 8 for 8-day revisit.",
    ),
    EOMissionSpec(
        mission_id="modis",
        name="MODIS (Terra / Aqua)",
        aliases=("modis", "mod09", "mod11", "mod13", "myd11", "myd13", "mcd64"),
        start_year=2000,
        end_year=None,
        modalities=("optical", "thermal"),
        nominal_resolutions_m=(250.0, 500.0, 1000.0),
        bands=("sur_refl_b01", "sur_refl_b02", "LST_Day_1km", "NDVI", "EVI", "BurnDate"),
        has_optical=True,
        has_thermal=True,
        notes="Terra (2000+) and Aqua (2002+): coarse 250 m / 500 m / 1 km daily global coverage.",
    ),
    EOMissionSpec(
        mission_id="viirs",
        name="VIIRS (Suomi NPP / NOAA-20)",
        aliases=("viirs", "vnp", "suomi npp"),
        start_year=2011,
        end_year=None,
        modalities=("optical", "thermal", "nighttime_lights"),
        nominal_resolutions_m=(375.0, 500.0, 750.0),
        bands=("I1", "I2", "I3", "I4", "I5", "M11", "DNB"),
        has_optical=True,
        has_thermal=True,
        notes="Launched Oct 2011: 375 m I-bands (active fire) & 750 m M-bands / DNB night lights.",
    ),
    EOMissionSpec(
        mission_id="grace",
        name="GRACE (Gravimetry)",
        aliases=("grace",),
        start_year=2002,
        end_year=2017,
        modalities=("gravimetry",),
        nominal_resolutions_m=(300000.0,),
        bands=("lwe_thickness",),
        has_gravimetry=True,
        notes="Twin-satellite gravimetry (2002-2017) for terrestrial water/ice mass (~300 km).",
    ),
    EOMissionSpec(
        mission_id="grace-fo",
        name="GRACE-FO (Follow-On Gravimetry)",
        aliases=("grace-fo", "grace fo", "grace follow-on"),
        start_year=2018,
        end_year=None,
        modalities=("gravimetry",),
        nominal_resolutions_m=(300000.0,),
        bands=("lwe_thickness",),
        has_gravimetry=True,
        notes="Launched May 2018; continues GRACE gravity mass anomaly record (~300 km).",
    ),
    EOMissionSpec(
        mission_id="icesat-2",
        name="ICESat-2 (ATLAS Lidar Altimetry)",
        aliases=("icesat-2", "icesat 2", "atlas"),
        start_year=2018,
        end_year=None,
        modalities=("lidar", "altimetry"),
        nominal_resolutions_m=(13.0, 17.0),
        bands=("h_li", "atl03", "atl06", "atl08"),
        has_lidar=True,
        notes="Launched Sep 2018: 532 nm photon-counting lidar altimetry for ice/canopy elevation.",
    ),
    EOMissionSpec(
        mission_id="smap",
        name="SMAP (L-band Soil Moisture)",
        aliases=("smap",),
        start_year=2015,
        end_year=None,
        modalities=("microwave_radiometer",),
        nominal_resolutions_m=(9000.0, 10000.0, 36000.0),
        bands=("ssm", "susm", "soil_moisture"),
        notes=(
            "Launched Jan 2015: L-band radiometer soil moisture at 9-36 km "
            "(radar failed Jul 2015)."
        ),
    ),
    EOMissionSpec(
        mission_id="srtm",
        name="SRTM (Shuttle Radar Topography Mission)",
        aliases=("srtm", "usgs/srtmgl1"),
        start_year=2000,
        end_year=2000,
        modalities=("dem", "insar"),
        nominal_resolutions_m=(30.0, 90.0),
        bands=("elevation",),
        has_sar=True,
        static_epoch=True,
        notes=(
            "Single Feb 2000 static elevation snapshot (60N-56S); "
            "not suitable for elevation change alone."
        ),
    ),
    EOMissionSpec(
        mission_id="era5",
        name="ERA5 / ERA5-Land (ECMWF Reanalysis)",
        aliases=("era5", "era5-land", "ecmwf/era5"),
        start_year=1940,
        end_year=None,
        modalities=("reanalysis", "meteorology"),
        nominal_resolutions_m=(9000.0, 11132.0, 27750.0),
        bands=("temperature_2m", "total_precipitation", "u_component_of_wind_10m"),
        notes="ECMWF global atmospheric reanalysis (1940+, ~28 km; ERA5-Land 1950+, ~9 km).",
    ),
    EOMissionSpec(
        mission_id="chirps",
        name="CHIRPS (Precipitation)",
        aliases=("chirps", "ucsb-chg/chirps"),
        start_year=1981,
        end_year=None,
        modalities=("precipitation",),
        nominal_resolutions_m=(5566.0,),
        bands=("precipitation",),
        notes=(
            "Quasi-global (50S-50N) infrared + station precipitation record "
            "from 1981 (~0.05 deg)."
        ),
    ),
    EOMissionSpec(
        mission_id="gpm",
        name="GPM IMERG (Precipitation)",
        aliases=("gpm", "imerg", "nasa/gpm_l3"),
        start_year=2000,
        end_year=None,
        modalities=("precipitation",),
        nominal_resolutions_m=(10000.0, 11132.0),
        bands=("precipitation", "precipitationCal"),
        notes="GPM Core launched 2014; IMERG retrospective extends back to June 2000 (~0.1 deg).",
    ),
)

EO_MISSION_BY_ID: dict[str, EOMissionSpec] = {m.mission_id: m for m in EO_MISSION_CATALOG}

EO_PHYSICAL_BOUNDS: tuple[PhysicalBoundSpec, ...] = (
    PhysicalBoundSpec(
        metric="ndvi",
        aliases=("ndvi",),
        min_value=-1.0,
        max_value=1.0,
        description="Normalized Difference Vegetation Index is mathematically bounded in [-1, 1].",
    ),
    PhysicalBoundSpec(
        metric="ndwi",
        aliases=("ndwi", "mndwi"),
        min_value=-1.0,
        max_value=1.0,
        description="Normalized Difference Water Index is bounded in [-1, 1].",
    ),
    PhysicalBoundSpec(
        metric="nbr",
        aliases=("nbr",),
        min_value=-1.0,
        max_value=1.0,
        description="Normalized Burn Ratio is bounded in [-1, 1] (dNBR in [-2, 2]).",
    ),
    PhysicalBoundSpec(
        metric="dnbr",
        aliases=("dnbr", "delta nbr", "Δnbr"),
        min_value=-2.0,
        max_value=2.0,
        description="Differenced Normalized Burn Ratio (dNBR) is bounded in [-2, 2].",
    ),
    PhysicalBoundSpec(
        metric="ndbi",
        aliases=("ndbi",),
        min_value=-1.0,
        max_value=1.0,
        description="Normalized Difference Built-up Index is bounded in [-1, 1].",
    ),
    PhysicalBoundSpec(
        metric="albedo",
        aliases=("albedo", "surface albedo", "reflectance"),
        min_value=0.0,
        max_value=1.0,
        description="Surface albedo and scaled reflectance lie in [0, 1] (or [0, 100]%).",
    ),
    PhysicalBoundSpec(
        metric="emissivity",
        aliases=("emissivity", "surface emissivity"),
        min_value=0.0,
        max_value=1.0,
        description="Thermal surface emissivity lies in [0, 1].",
    ),
    PhysicalBoundSpec(
        metric="lst_celsius",
        aliases=("lst", "land surface temperature", "surface temperature"),
        min_value=-95.0,
        max_value=90.0,
        unit="°C",
        description="Earth surface temperatures in Celsius lie approximately within [-95, 90] °C.",
    ),
    PhysicalBoundSpec(
        metric="lst_kelvin",
        aliases=("lst", "land surface temperature", "brightness temperature"),
        min_value=175.0,
        max_value=365.0,
        unit="K",
        description="Earth surface temperatures in Kelvin lie approximately within [175, 365] K.",
    ),
)


def list_eo_missions(mission: str | None = None) -> list[EOMissionSpec]:
    """Return all curated EO mission specs, or filter by mission ID / alias substring."""
    if not mission or not mission.strip():
        return list(EO_MISSION_CATALOG)
    q = mission.strip().lower()
    return [
        spec
        for spec in EO_MISSION_CATALOG
        if q in spec.mission_id.lower()
        or q in spec.name.lower()
        or any(q in alias.lower() for alias in spec.aliases)
    ]
