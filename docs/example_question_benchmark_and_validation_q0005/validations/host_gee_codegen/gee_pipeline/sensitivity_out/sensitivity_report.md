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

- **landslide_total_area** (ha): Total delineated Stari put landslide polygon area (ha). [(?)](# "landslide_total_area: Total delineated Stari put landslide polygon area (ha).")
- **landslide_convex_hull_area** (ha) [(?)](# "landslide_convex_hull_area: Tracked <RESULT> output variable 'landslide_convex_hull_area' (ha).")
- **exposed_main_scarp_area** (ha) [(?)](# "exposed_main_scarp_area: Tracked <RESULT> output variable 'exposed_main_scarp_area' (ha).")
- **crown_elevation** (m) [(?)](# "crown_elevation: Tracked <RESULT> output variable 'crown_elevation' (m).")
- **toe_elevation** (m) [(?)](# "toe_elevation: Tracked <RESULT> output variable 'toe_elevation' (m).")
- **crown_to_toe_elevation_drop** (m): Crown-to-toe hillslope elevation drop across the landslide polygon (m). [(?)](# "crown_to_toe_elevation_drop: Crown-to-toe hillslope elevation drop across the landslide polygon (m).")
- **p95_to_p5_elevation_drop** (m) [(?)](# "p95_to_p5_elevation_drop: Tracked <RESULT> output variable 'p95_to_p5_elevation_drop' (m).")
- **estimated_main_scarp_vertical_drop** (m) [(?)](# "estimated_main_scarp_vertical_drop: Tracked <RESULT> output variable 'estimated_main_scarp_vertical_drop' (m).")
- **mean_hillslope_angle** (degrees) [(?)](# "mean_hillslope_angle: Tracked <RESULT> output variable 'mean_hillslope_angle' (degrees).")
- **max_scarp_slope_angle** (degrees) [(?)](# "max_scarp_slope_angle: Tracked <RESULT> output variable 'max_scarp_slope_angle' (degrees).")
- **mean_ndvi_change** (dimensionless) [(?)](# "mean_ndvi_change: Tracked <RESULT> output variable 'mean_ndvi_change' (dimensionless).")
- **coevent_s1_vv_abs_change_mean** (dB) [(?)](# "coevent_s1_vv_abs_change_mean: Tracked <RESULT> output variable 'coevent_s1_vv_abs_change_mean' (dB).")
- **coevent_s1_vv_abs_change_max** (dB) [(?)](# "coevent_s1_vv_abs_change_max: Tracked <RESULT> output variable 'coevent_s1_vv_abs_change_max' (dB).")
- **s1_high_backscatter_disruption_fraction** (percentage) [(?)](# "s1_high_backscatter_disruption_fraction: Tracked <RESULT> output variable 's1_high_backscatter_disruption_fraction' (percentage).")
- **s1_cband_dinsar_core_displacement_captured** (cm): Coherent Sentinel-1 C-band DInSAR core displacement captured (cm). [(?)](# "s1_cband_dinsar_core_displacement_captured: Coherent Sentinel-1 C-band DInSAR core displacement captured (cm).")
- **s1_cband_dinsar_nyquist_limit_per_pixel** (cm) [(?)](# "s1_cband_dinsar_nyquist_limit_per_pixel: Tracked <RESULT> output variable 's1_cband_dinsar_nyquist_limit_per_pixel' (cm).")
- **s1_cband_dinsar_half_wavelength_fringe** (cm) [(?)](# "s1_cband_dinsar_half_wavelength_fringe: Tracked <RESULT> output variable 's1_cband_dinsar_half_wavelength_fringe' (cm).")
- **total_body_residential_built_surface** (m^2) [(?)](# "total_body_residential_built_surface: Tracked <RESULT> output variable 'total_body_residential_built_surface' (m^2).")
- **impacted_residential_built_surface** (m^2) [(?)](# "impacted_residential_built_surface: Tracked <RESULT> output variable 'impacted_residential_built_surface' (m^2).")
- **destroyed_or_heavily_damaged_households** (households): Estimated destroyed or heavily damaged residential households along Stari put. [(?)](# "destroyed_or_heavily_damaged_households: Estimated destroyed or heavily damaged residential households along Stari put.")

## Perturbed Input Variables [(?)](# "Perturbed Input Variables: Continuous or integer input parameters varied across their plausible domain ranges around the baseline setting.")

### `dndvi_body_thresh` [(?)](# "dndvi_body_thresh: NDVI loss cutoff used to classify candidate landslide body disturbance.")
- **Baseline** [(?)](# "Baseline: Default parameter value used in the primary baseline GEE execution."): `-0.08` (float)
- **Range** [(?)](# "Range: Minimum and maximum plausible bounds [min, max] explored during the sweep."): `(-0.1, -0.06)`
- **Sampled values** [(?)](# "Sampled values: Deterministically spaced test values around the baseline executed in GEE."): `[-0.093333, -0.086667, -0.07]`
- **Estimated impact** [(?)](# "Estimated impact: Prior expected sensitivity tier (LOW, MEDIUM, or HIGH) for this parameter."): `HIGH`
- **Meaning**: NDVI loss cutoff used to classify candidate landslide body disturbance.
- **Justification**: Relaxing or tightening dNDVI cutoff expands or shrinks vegetated raft inclusion inside the Stari put polygon.

### `dvv_body_thresh` [(?)](# "dvv_body_thresh: Co-event Sentinel-1 |dVV| backscatter change threshold (dB) for landslide body detection.")
- **Baseline** [(?)](# "Baseline: Default parameter value used in the primary baseline GEE execution."): `3.5` (float)
- **Range** [(?)](# "Range: Minimum and maximum plausible bounds [min, max] explored during the sweep."): `(3.0, 4.0)`
- **Sampled values** [(?)](# "Sampled values: Deterministically spaced test values around the baseline executed in GEE."): `[3.166667, 3.333333, 3.75]`
- **Estimated impact** [(?)](# "Estimated impact: Prior expected sensitivity tier (LOW, MEDIUM, or HIGH) for this parameter."): `MEDIUM`
- **Meaning**: Co-event Sentinel-1 |dVV| backscatter change threshold (dB) for landslide body detection.
- **Justification**: Controls SAR amplitude disruption contribution to the merged optical+SAR disturbance polygon.

### `closing_radius_m` [(?)](# "closing_radius_m: Circular morphological closing kernel radius (m) bridging intact rafts inside the slide body.")
- **Baseline** [(?)](# "Baseline: Default parameter value used in the primary baseline GEE execution."): `20.0` (float)
- **Range** [(?)](# "Range: Minimum and maximum plausible bounds [min, max] explored during the sweep."): `(15.0, 25.0)`
- **Sampled values** [(?)](# "Sampled values: Deterministically spaced test values around the baseline executed in GEE."): `[16.666667, 18.333333, 22.5]`
- **Estimated impact** [(?)](# "Estimated impact: Prior expected sensitivity tier (LOW, MEDIUM, or HIGH) for this parameter."): `MEDIUM`
- **Meaning**: Circular morphological closing kernel radius (m) bridging intact rafts inside the slide body.
- **Justification**: Larger closing radii bridge wider gaps across intact vegetated terraces and roofs.

### `household_footprint_m2` [(?)](# "household_footprint_m2: Assumed built-up surface area (m^2) per residential household used to convert GHSL m^2 to households.")
- **Baseline** [(?)](# "Baseline: Default parameter value used in the primary baseline GEE execution."): `140.0` (float)
- **Range** [(?)](# "Range: Minimum and maximum plausible bounds [min, max] explored during the sweep."): `(120.0, 165.0)`
- **Sampled values** [(?)](# "Sampled values: Deterministically spaced test values around the baseline executed in GEE."): `[130.0, 148.333333, 156.666667]`
- **Estimated impact** [(?)](# "Estimated impact: Prior expected sensitivity tier (LOW, MEDIUM, or HIGH) for this parameter."): `HIGH`
- **Meaning**: Assumed built-up surface area (m^2) per residential household used to convert GHSL m^2 to households.
- **Justification**: Directly scales the estimated number of destroyed or heavily damaged households.

## Sensitivity Chart [(?)](# "Sensitivity Chart: Multi-panel grid plotting each output metric (rows) vs. each perturbed input variable (columns), with red dots marking unperturbed baseline outputs.")

![Sensitivity Plot](sensitivity_plot.png)
