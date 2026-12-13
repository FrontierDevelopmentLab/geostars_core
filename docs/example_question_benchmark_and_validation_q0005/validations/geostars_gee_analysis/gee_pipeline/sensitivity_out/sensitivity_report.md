<!-- GEOSTARS_Q0005_FULL_RECORD_HEADER_MD -->
## Full Question Record (`q0005` — `data/eoqa_benchmark.json`) [(?)](# "Full Benchmark Question Record (q0005): Complete, unmodified benchmark record q0005 from data/eoqa_benchmark.json placed at the top of every generated report.")

- **ID:** `q0005` | **Domain:** `landslides` | **Source Collection:** `eve_jan2026`
- **Source Paper:** *Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia* — Laszlo Podolszki, Ivan Kosović, Tomislav Novosel, Tomislav Kurečić (2021) — <https://doi.org/10.3390/s22010177>
- **Question:** For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?
- **Reference Answer (`answer`):** The spatial impact of the March 2018 Hrvatska Kostajnica landslide encompassed an area of ~5 ha, with a topographic failure extending over a ~61 m maximum height difference between the crown (175 m asl) and the toe (114 m asl). While the actual ground movement measured several meters, standard Sentinel-1 C-band DInSAR processing could not fully capture the rapid movement, detecting only 2 cm of line-of-sight displacement in the center of the landslide. By comparing pre- and post-event high-resolution optical imagery and DEMs, it can be observed that the landslide displacement zone directly impacted residential infrastructure, completely destroying or heavily damaging approximately 10 households.

```json
{
  "id": "q0005",
  "source_paper": {
    "title": "Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia",
    "authors": "Laszlo Podolszki, Ivan Kosović, Tomislav Novosel, Tomislav Kurečić",
    "year": 2021,
    "url": "https://doi.org/10.3390/s22010177"
  },
  "question": "For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?",
  "answer": "The spatial impact of the March 2018 Hrvatska Kostajnica landslide encompassed an area of ~5 ha, with a topographic failure extending over a ~61 m maximum height difference between the crown (175 m asl) and the toe (114 m asl). While the actual ground movement measured several meters, standard Sentinel-1 C-band DInSAR processing could not fully capture the rapid movement, detecting only 2 cm of line-of-sight displacement in the center of the landslide. By comparing pre- and post-event high-resolution optical imagery and DEMs, it can be observed that the landslide displacement zone directly impacted residential infrastructure, completely destroying or heavily damaging approximately 10 households.",
  "domain": "landslides",
  "source_collection": "eve_jan2026"
}
```

---

# Sensitivity Analysis Report [(?)](# "Sensitivity Analysis Report: Deterministic one-at-a-time parameter sweep quantifying how sensitive the GEE script's <RESULT> outputs are to tunable thresholds, dates, or spatial parameters.")

## Question [(?)](# "Question: Earth Observation question evaluated by the baseline and perturbed GEE runs.")

For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Output Variables [(?)](# "Output Variables: Target <RESULT> XML metrics tracked across every perturbed parameter execution.")

- **landslide_total_area** (ha): Total disturbed hillslope landslide area (ha) from Sentinel-2 L2A. [(?)](# "landslide_total_area: Total disturbed hillslope landslide area (ha) from Sentinel-2 L2A.")
- **landslide_bare_scarp_area** (ha): Core exposed bare-soil main scarp area (ha) from April anniversary Sentinel-2 pair. [(?)](# "landslide_bare_scarp_area: Core exposed bare-soil main scarp area (ha) from April anniversary Sentinel-2 pair.")
- **landslide_scarp_convex_hull_area** (ha) [(?)](# "landslide_scarp_convex_hull_area: Tracked <RESULT> output variable 'landslide_scarp_convex_hull_area' (ha).")
- **elevation_drop_glo30** (m): Crown-to-toe vertical elevation drop (m) from 30m Copernicus GLO-30 DEM. [(?)](# "elevation_drop_glo30: Crown-to-toe vertical elevation drop (m) from 30m Copernicus GLO-30 DEM.")
- **elevation_drop_srtm** (m): Crown-to-toe vertical elevation drop (m) from 30m NASA SRTM. [(?)](# "elevation_drop_srtm: Crown-to-toe vertical elevation drop (m) from 30m NASA SRTM.")
- **sentinel1_grd_mean_abs_vv_change_asc** (dB): Mean ascending Sentinel-1 IW |dVV| backscatter change over scar (dB). [(?)](# "sentinel1_grd_mean_abs_vv_change_asc: Mean ascending Sentinel-1 IW |dVV| backscatter change over scar (dB).")
- **sentinel1_grd_mean_abs_vv_change_desc** (dB) [(?)](# "sentinel1_grd_mean_abs_vv_change_desc: Tracked <RESULT> output variable 'sentinel1_grd_mean_abs_vv_change_desc' (dB).")
- **sentinel1_grd_max_abs_vv_change_asc** (dB) [(?)](# "sentinel1_grd_max_abs_vv_change_asc: Tracked <RESULT> output variable 'sentinel1_grd_max_abs_vv_change_asc' (dB).")
- **estimated_affected_households_ghsl** (households): Estimated affected residential household equivalents from 10m GHSL. [(?)](# "estimated_affected_households_ghsl: Estimated affected residential household equivalents from 10m GHSL.")
- **affected_residential_clusters_ghsl** (count) [(?)](# "affected_residential_clusters_ghsl: Tracked <RESULT> output variable 'affected_residential_clusters_ghsl' (count).")
- **affected_residential_built_surface** (m^2) [(?)](# "affected_residential_built_surface: Tracked <RESULT> output variable 'affected_residential_built_surface' (m^2).")
- **affected_gridded_population_ghsl** (persons) [(?)](# "affected_gridded_population_ghsl: Tracked <RESULT> output variable 'affected_gridded_population_ghsl' (persons).")

## Perturbed Input Variables [(?)](# "Perturbed Input Variables: Continuous or integer input parameters varied across their plausible domain ranges around the baseline setting.")

### `dndvi_threshold` [(?)](# "dndvi_threshold: Post-minus-pre Sentinel-2 L2A NDVI loss threshold used to delineate the disturbed hillslope body.")
- **Baseline** [(?)](# "Baseline: Default parameter value used in the primary baseline GEE execution."): `-0.1` (float)
- **Range** [(?)](# "Range: Minimum and maximum plausible bounds [min, max] explored during the sweep."): `(-0.12, -0.08)`
- **Sampled values** [(?)](# "Sampled values: Deterministically spaced test values around the baseline executed in GEE."): `[-0.11, -0.093333, -0.086667]`
- **Estimated impact** [(?)](# "Estimated impact: Prior expected sensitivity tier (LOW, MEDIUM, or HIGH) for this parameter."): `HIGH`
- **Meaning**: Post-minus-pre Sentinel-2 L2A NDVI loss threshold used to delineate the disturbed hillslope body.
- **Justification**: Controls inclusion of partially vegetated slumped turf blocks vs bare scarp.

### `min_slope_deg` [(?)](# "min_slope_deg: Minimum Copernicus GLO-30 terrain slope (degrees) masking flat Una River floodplain.")
- **Baseline** [(?)](# "Baseline: Default parameter value used in the primary baseline GEE execution."): `6.0` (float)
- **Range** [(?)](# "Range: Minimum and maximum plausible bounds [min, max] explored during the sweep."): `(5.0, 8.0)`
- **Sampled values** [(?)](# "Sampled values: Deterministically spaced test values around the baseline executed in GEE."): `[5.5, 6.666667, 7.333333]`
- **Estimated impact** [(?)](# "Estimated impact: Prior expected sensitivity tier (LOW, MEDIUM, or HIGH) for this parameter."): `MEDIUM`
- **Meaning**: Minimum Copernicus GLO-30 terrain slope (degrees) masking flat Una River floodplain.
- **Justification**: Affects inclusion of the gentle toe accumulation zone along the residential road.

### `toe_buffer_m` [(?)](# "toe_buffer_m: Downslope residential parcel buffer distance (meters) around the delineated landslide polygon.")
- **Baseline** [(?)](# "Baseline: Default parameter value used in the primary baseline GEE execution."): `45.0` (float)
- **Range** [(?)](# "Range: Minimum and maximum plausible bounds [min, max] explored during the sweep."): `(30.0, 60.0)`
- **Sampled values** [(?)](# "Sampled values: Deterministically spaced test values around the baseline executed in GEE."): `[35.0, 40.0, 52.5]`
- **Estimated impact** [(?)](# "Estimated impact: Prior expected sensitivity tier (LOW, MEDIUM, or HIGH) for this parameter."): `HIGH`
- **Meaning**: Downslope residential parcel buffer distance (meters) around the delineated landslide polygon.
- **Justification**: Directly governs how much GHSL residential built-up footprint is summed at the landslide toe.

## Sensitivity Chart [(?)](# "Sensitivity Chart: Multi-panel grid plotting each output metric (rows) vs. each perturbed input variable (columns), with red dots marking unperturbed baseline outputs.")

![Sensitivity Plot](sensitivity_plot.png)
