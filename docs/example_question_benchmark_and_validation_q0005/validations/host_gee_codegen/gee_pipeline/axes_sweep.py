"""Multi-axis sensitivity runner across temporal_shift, spatial_shift, threshold_variation, and dataset_substitution."""

import json
import geemap
from replication_script import gee_main as run_base


def _extract_area_ha(xml_str: str) -> float:
    import re
    m = re.search(r"<VARIABLE_NAME>landslide_total_area</VARIABLE_NAME>\s*<VALUE>([0-9.\-]+)</VALUE>", xml_str)
    if not m:
        raise ValueError("Could not parse landslide_total_area")
    return float(m.group(1))


def _extract_all(xml_str: str) -> dict:
    import re
    out = {}
    for name, val in re.findall(
        r"<VARIABLE_NAME>([^<]+)</VARIABLE_NAME>\s*<VALUE>([0-9.\-]+)</VALUE>", xml_str
    ):
        out[name] = float(val)
    return out


def gee_main() -> tuple[str, geemap.Map]:
    runs = {
        # Temporal shift: anniversary spring 2017 pre-event window + inclusive March 2018 S1 dates
        "temporal_anniversary_spring": run_base(
            s2_pre_start="2017-04-01",
            s2_pre_end="2017-07-01",
            s1_pre_start="2018-03-01",
            s1_pre_end="2018-03-13",
            s1_post_start="2018-03-14",
            s1_post_end="2018-03-26",
        )[0],
        # Temporal shift 2: extended post-event Apr-Jul 2018 window
        "temporal_extended_post": run_base(
            s2_post_start="2018-03-25",
            s2_post_end="2018-07-31",
        )[0],
        # Spatial shift +0.0005 deg (~50 m NE)
        "spatial_shift_ne": run_base(
            west=16.5585, south=45.2277, east=16.5627, north=45.2305
        )[0],
        # Spatial shift -0.0005 deg (~50 m SW)
        "spatial_shift_sw": run_base(
            west=16.5575, south=45.2267, east=16.5617, north=45.2295
        )[0],
        # Spatial expansion (+0.0008 deg buffer around AOI to test AOI clipping constraint)
        "spatial_expanded_aoi": run_base(
            west=16.5572, south=45.2264, east=16.5630, north=45.2308
        )[0],
        # Threshold +10% stricter
        "threshold_plus10pct": run_base(
            dndvi_body_thresh=-0.088, dred_body_thresh=0.022, dvv_body_thresh=3.85
        )[0],
        # Threshold -10% looser
        "threshold_minus10pct": run_base(
            dndvi_body_thresh=-0.072, dred_body_thresh=0.018, dvv_body_thresh=3.15
        )[0],
        # Dataset substitution: Copernicus DEM GLO-30 replacing NASA SRTM 30 m
        "dataset_copernicus_glo30": run_base(
            dem_dataset_id="COPERNICUS/DEM/GLO30", dem_band="DEM"
        )[0],
    }

    parsed = {k: _extract_all(v) for k, v in runs.items()}
    print("AXES_JSON:" + json.dumps(parsed))

    xml_blocks = []
    for k, metrics in parsed.items():
        xml_blocks.append(
            f"<RESULT>\n  <VARIABLE_NAME>{k}_area_ha</VARIABLE_NAME>\n"
            f"  <VALUE>{metrics['landslide_total_area']:.2f}</VALUE>\n  <UNITS>ha</UNITS>\n</RESULT>"
        )
    return "\n".join(xml_blocks), geemap.Map()
