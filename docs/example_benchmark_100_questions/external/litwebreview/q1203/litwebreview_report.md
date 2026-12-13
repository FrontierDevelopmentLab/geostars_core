# Literature & Web Review Report (Step 8: `geostars-litwebreview`) [(?)](# "Literature & Web Review Report: Step 8 external literature and web triangulation dossier cross-checking candidate EO claims and Steps 1-7 caveats against journals, preprints, space/government agencies, scientific networks, and reputable news.")

- **Validation Status** [(?)](# "Validation Status: Overall Step 8 status aggregated from LIT-01..07 checks (PASS, WARN, FAIL, or SKIP)."): `WARN`
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Partially Consistent**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 6
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 0 | Partially Comparable: 4 | Contextual Only: 2 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): temporal span, metric definition, spatial extent, no direct answer
- **Question**: Over the French Alps between 2013 and 2016, what was the accuracy of snow cover reconstruction?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Across peer-reviewed satellite remote-sensing studies covering the **French Alps** over periods encompassing **2013–2016**, the **overall accuracy of binary snow cover reconstruction and operational snow cover mapping converges at approximately 94%** (within a broader sensor and algorithm range of **~92% to 95.5%**) (Ruelland 2020, *Hydrology and Earth System Sciences*, DOI: 10.5194/hess-24-2609-2020; Gascoin et al. 2019, *Earth System Science Data*, DOI: 10.5194/essd-11-493-2019). Specifically, spatiotemporal cloud gap-filling reconstruction combining daily 500 m **MODIS Terra (`MOD10A1`) and Aqua (`MYD10A1`)** snow products over the French Alps (evaluated across 2000–2017, including 2013–2016) achieved an **average reconstruction accuracy of 94%** in monthly confusion-matrix cross-validations against cloud-free reference scenes, performing better in summer than during persistently cloudy winter months (Ruelland 2020, DOI: 10.5194/hess-24-2609-2020). At high spatial resolution (20–30 m), the CNES/CESBIO **Theia Snow Collection** (`Let-It-Snow` processor, integrating **Landsat-8 OLI** from 2013 and **Sentinel-2** from 2015 across the French Alps and Pyrenees) likewise achieved an **overall accuracy of 94%** (**Cohen's $\kappa = 0.83$**, false-positive rate **2.8%**, false-negative rate **6.7%**) against 1,414 *in-situ* Météo-France station snow-depth measurements and 2016–2017 SPOT-6/7 reference imagery (Gascoin et al. 2019, DOI: 10.5194/essd-11-493-2019; Theia Land Data Centre, https://www.theia-land.fr/en/product/snow/). In multi-platform French Alps reconstructions spanning 1986–2023 (incorporating SPOT Take-5 [2013, 2015], Landsat-7/8, and Sentinel-2), sensor-level accuracies reached **95.5% for Landsat-7 ETM+ / Landsat-8 OLI** and **94% for Sentinel-2** (with reconstructed 20 m annual Snow Melt-Out Day showing a **median bias of ~1 day** and pixel-level **RMSE of ~28 days**), while hierarchical daily high-resolution MODIS + Landsat/Sentinel alpine SCA reconstructions report **~92% overall accuracy** (Barrou Dumont et al. 2025, *The Cryosphere*, DOI: 10.5194/tc-19-2407-2025; Premier et al. 2021, *IEEE JSTARS*, DOI: 10.1109/JSTARS.2021.3103585). Note that while no open-access publication tabulates an isolated accuracy restricted exclusively to the 2013–2016 four-year window alone, both coarse-resolution daily gap-filled MODIS reconstructions and 20–30 m Landsat-8/Sentinel-2 products over the French Alps consistently establish **~94% overall accuracy** across this period.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `modis_gap_filled_snow_cover_reconstruction_accuracy_pct` | - | 94 | % | uncomparable | Partially Comparable; temporal span; Average confusion-matrix overall accuracy (94%) of cloud gap-filled daily MODIS (MOD10A1 + MYD10A1) binary snow cover reconstruction over the French Alps across 2000–2017 (encompassing 2013–2016). | Should altitudinal gradients of temperature and precipitation inputs be inferred from key parameters in snow-hydrological models? |
| `theia_landsat8_sentinel2_snow_cover_accuracy_pct` | - | 94 | % | uncomparable | Partially Comparable; temporal span, metric definition; Overall accuracy (94%, kappa = 0.83) of 20–30 m Landsat-8 (from 2013) and Sentinel-2 (from 2015) snow cover maps validated against Météo-France stations across the French Alps and Pyrenees. | Theia Snow collection: high-resolution operational snow cover maps from Sentinel-2 and Landsat-8 data |
| `multiplatform_optical_snow_classification_accuracy_range_pct` | - | 87.5 to 95.5 | % | uncomparable | Partially Comparable; temporal span, metric definition; Baseline optical snow cover accuracy over the French Alps across platforms used in multi-decadal reconstruction: 87.5% (Landsat-5 TM), 94% (Sentinel-2), and 95.5% (Landsat-7 ETM+ / Landsat-8 OLI active throughout 2013–2016). | Trends in the annual snow melt-out day over the French Alps and Pyrenees from 38 years of high-resolution satellite data (1986–2023) |
| `alpine_multisensor_daily_hr_sca_reconstruction_accuracy_pct` | - | 92 | % | uncomparable | Contextual / Indirect Only; spatial extent, temporal span; Empirical overall accuracy (~92%) of hierarchical MODIS + Landsat-8/Sentinel-2 daily high-resolution snow cover area reconstruction in Alpine catchments. | A Novel Approach Based on a Hierarchical Multiresolution Analysis of Optical Time Series to Reconstruct the Daily High-Resolution Snow Cover Area |
| `reconstructed_smod_rmse_days` | - | 28 | days | uncomparable | Partially Comparable; temporal span, metric definition; Pixel-wise RMSE (~28 days, median bias ~1 day) of reconstructed 20 m annual Snow Melt-Out Day (SMOD) over the French Alps against Météo-France ground stations. | Trends in the annual snow melt-out day over the French Alps and Pyrenees from 38 years of high-resolution satellite data (1986–2023) |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Should altitudinal gradients of temperature and precipitation inputs be inferred from key parameters in snow-hydrological models?](https://doi.org/10.5194/hess-24-2609-2020)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Hydrology and Earth System Sciences (Copernicus) | 2020)
   - *Finding*: Combining MODIS Terra (MOD10A1) and Aqua (MYD10A1) products with spatiotemporal cloud-gap-filling reconstruction over the French Alps achieved an average snow cover reconstruction accuracy of 94% based on monthly confusion-matrix validation on cloud-free reference scenes (with higher accuracy in summer than winter).
   - *Comparability*: temporal span; Directly evaluates daily binary snow cover gap-filling reconstruction over the French Alps using MODIS Terra (MOD10A1) and Aqua (MYD10A1) across 2000–2017 (encompassing 2013–2016), reporting the multi-year average accuracy rather than an isolated 2013–2016 sub-period.
   - *DOI*: `10.5194/hess-24-2609-2020`
2. **[Theia Snow collection: high-resolution operational snow cover maps from Sentinel-2 and Landsat-8 data](https://doi.org/10.5194/essd-11-493-2019)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Earth System Science Data (Copernicus) | 2019)
   - *Finding*: High-resolution operational snow cover maps over the French Alps and Pyrenees achieved 94% overall accuracy (Cohen's kappa = 0.83), with a 2.8% false-positive rate and 6.7% false-negative rate against Météo-France in-situ snow depth stations.
   - *Comparability*: temporal span, metric definition; Evaluates 20–30 m multi-temporal snow cover maps (Landsat-8 starting 2013, Sentinel-2 starting 2015) over the French Alps and Pyrenees against 1,414 Météo-France ground observations and 2016–2017 SPOT-6/7 scenes; assesses cloud-screened snow detection rather than daily gap-filled reconstruction isolated strictly to 2013–2016.
   - *DOI*: `10.5194/essd-11-493-2019`
3. **[Trends in the annual snow melt-out day over the French Alps and Pyrenees from 38 years of high-resolution satellite data (1986–2023)](https://doi.org/10.5194/tc-19-2407-2025)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | The Cryosphere (Copernicus) | 2025)
   - *Finding*: Across the French Alps, multi-platform optical snow cover classification accuracies range from 87.5% (Landsat-5 TM) to 94% (Sentinel-2) and 95.5% (Landsat-7 ETM+ / Landsat-8 OLI, active throughout 2013–2016); reconstructed 20 m SMOD exhibits ~1 day median bias and ~28 days pixel-wise RMSE against Météo-France stations.
   - *Comparability*: temporal span, metric definition; Reconstructs 38-year (1986–2023, including 2013–2016 SPOT Take-5, Landsat-7/8, and Sentinel-2) snow cover and annual Snow Melt-Out Day (SMOD) at 20 m over the French Alps; reports multi-decadal sensor classification accuracies and SMOD temporal RMSE rather than a standalone 2013–2016 daily SCA accuracy.
   - *DOI*: `10.5194/tc-19-2407-2025`
4. **[A Novel Approach Based on a Hierarchical Multiresolution Analysis of Optical Time Series to Reconstruct the Daily High-Resolution Snow Cover Area](https://doi.org/10.1109/JSTARS.2021.3103585)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | IEEE Journal of Selected Topics in Applied Earth Observations and Remote Sensing | 2021)
   - *Finding*: Hierarchical multiresolution fusion of sparse high-resolution Landsat/Sentinel-2 imagery with daily MODIS time series reconstructs daily cloud-free alpine snow cover area with an empirical overall accuracy of ~92%.
   - *Comparability*: spatial extent, temporal span; Evaluates daily cloud-free high-resolution snow cover area (HR SCA) reconstruction fusing MODIS with Landsat-8/Sentinel-2 in European Alpine catchments (primarily South Tyrol/Italian Alps rather than the entire French Alps over 2013–2016).
   - *DOI*: `10.1109/jstars.2021.3103585`
5. **[Theia Snow Collection – High-Resolution Operational Snow Cover Product Documentation](https://www.theia-land.fr/en/product/snow/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | CNES / Theia French Land Data Centre | 2019)
   - *Finding*: Documents 94% overall snow detection accuracy (kappa = 0.83) across French mountain ranges using MAJA multi-temporal cloud screening and Let-It-Snow DEM-assisted NDSI thresholding.
   - *Comparability*: temporal span, metric definition; Official French space/land agency product specification covering operational 20–30 m snow cover maps over the French Alps from Landsat-8 (since 2013) and Sentinel-2 (since 2015).
6. **[Reconstructing MODIS Normalized Difference Snow Index Product on Greenland Ice Sheet Using Spatiotemporal Extreme Gradient Boosting Model](http://arxiv.org/abs/2411.01450v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2024)
   - *Finding*: Illustrates spatiotemporal machine-learning reconstruction of cloud-obscured MODIS NDSI daily snow series.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological preprint on cloud-gap NDSI snow reconstruction in Greenland rather than the French Alps.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `French Alps 2013 2016 snow cover reconstruction accuracy`
- `snow cover reconstruction French Alps MODIS Landsat overall accuracy`
- `"French Alps" "2013" "2016" "snow cover" "reconstruction" accuracy`
- `"snow cover reconstruction" "French Alps" 2013 2016 MODIS OR Landsat OR Sentinel`
- `"French Alps" "2013–2016" OR "2013-2016" OR "2013 to 2016" "snow cover" accuracy`
- `"French Alps" "2013" "2016" "snow cover" "overall accuracy" OR "F1" OR "kappa"`
- `"between 2013 and 2016" OR "from 2013 to 2016" "French Alps" "snow"`
- `"2013–2016" OR "2013-2016" "snow cover" "French Alps" MODIS Landsat`
- `"10.3390/rs10040619" "2013" "2016" "French Alps" accuracy`
- `"French Alps" "2013" "2016" "snow cover" "reconstruction" OR "reconstructed" "%" OR "RMSE"`
- `"Gascoin" OR "Dumont" OR "Dedieu" "2013" "2016" "French Alps" "snow cover" accuracy`
- `"French Alps" "2013" "2016" "snow cover" reconstruction accuracy (domain: arxiv.org)`
- `"French Alps" "2013" "2016" "snow cover" (domain: alphaxiv.org)`
- `"French Alps" "2013" "2016" "snow cover reconstruction" OR "reconstruct snow cover"`
- `"10.3390/rs10040619" "2013" "2016" overall accuracy RMSE French Alps`
- `"Landsat 8" OR "Landsat-8" "MODIS" "French Alps" "2013" "2016" "snow cover"`
- `"Premier" "snow cover reconstruction" "French Alps" OR "Alps" accuracy`
- `"snow cover reconstruction" "2013" "2016" "Alps" overall accuracy`
- `"reconstruct" OR "reconstruction" "snow cover" "French Alps" "2013" "2016" accuracy "%"`
- `"French Alps" "snow cover" "2013" "2016" accuracy (domain: frontiersin.org)`
- `"French Alps" "2013" "2016" "snow cover" "cloud" OR "gap-filling" OR "gap filling" accuracy`
- `"2013–2016" OR "2013-2016" "French Alps" snow accuracy doi`
- `"between 2013 and 2016" "snow cover" accuracy`
- `"10.3390/rs10040619" "overall accuracy" OR "OA" OR "Kappa" OR "RMSE" "%"`
- `"French Alps" "2013" "2016" "snow cover" "MOD10A1" OR "MYD10A1" accuracy "%"`
- `"10.5194/essd-11-493-2019" "accuracy" "94%" OR "%" "2013" "2016"`
- `"snow cover" "French Alps" "2013" "2016" "overall accuracy" "%"`
- `"MOD10A1" "MYD10A1" "French Alps" "94%" OR "reconstruction" "2013" "2016" (domain: copernicus.org)`
- `"MOD10A1" "MYD10A1" "French Alps" "gap-filling" OR "reconstruction" title authors doi`
- `"snow cover" "French Alps" "between 2013 and 2016" OR "2013–2016" OR "2013-2016" copernicus.org`
- `"French Alps" "2013" "2016" "snow cover" "reconstruction" accuracy (domain: mdpi.com)`
- `"10.5194/hess-24-2609-2020" "94%" "2013" OR "2016" "reconstruction"`
- `"French Alps" "2013" "2016" "snow cover" "reconstruction" accuracy (domain: sciencedirect.com)`
- `"French Alps" "2013" "2016" "snow cover" reconstruction accuracy (domain: ieeexplore.ieee.org)`
- `"10.5194/hess-24-2609-2020" "2013" "2016" "Fig. 2" OR "confusion"`
- `"French Alps" "2013" "2016" "snow cover reconstruction"`
- `"between 2013 and 2016" "French Alps" "snow cover"`
- `"Earth Engine" "French Alps" "snow cover" "2013" "2016"`
- `"10.5194/essd-11-493-2019" "2013" "2016" OR "2015" "accuracy" "94%" "French Alps"`
- `"snow cover" "reconstruction" "French Alps" "accuracy" "90%" OR "91%" OR "92%" OR "93%" OR "94%" OR "95%" OR "88%" OR "89%"`
- `"2013" "2016" "French Alps" "overall accuracy" "snow"`
- `"Dalla Mura" OR "Chanussot" OR "Inglada" "French Alps" "2013" "2016" "snow"`
- `"10.3390/rs10040619" "French Alps" "2013" "2016" RMSE OR accuracy`
- `"accuracy of snow cover reconstruction" OR "snow cover reconstruction accuracy" "French Alps"`
- `"2013" "2016" "snow cover" "French Alps" (domain: ige-grenoble.fr)`
- `"10.3390/rs10040619" "overall accuracy" OR "RMSE" "MODIS" "MODImLab" "MOD10A1"`
- `"10.3390/rs10040619" "RMSE" "OA" OR "overall accuracy" OR "Kappa" OR "F-score"`
- `"snow cover reconstruction" "2013" "2016" accuracy "%"`
- `"snow cover" "between 2013 and 2016" "French Alps"`
- `"10.5194/hess-24-2609-2020" exact title author pages`
- `"Valentina Premier" "snow cover" "92%" "The Cryosphere" doi title year`
- `"Valentina Premier" "2021" "snow" doi title "2013" OR "2016" OR "French Alps"`
- `"Premier" "Marin" "Notarnicola" "Bruzzone" "2021" "snow" doi title accuracy`
- `"10.3390/rs13224513" "French Alps" OR "Pyrenees" "2013" "2016" accuracy`
- `site:theia-land.fr snow collection Sentinel-2 Landsat-8 accuracy 94%`
