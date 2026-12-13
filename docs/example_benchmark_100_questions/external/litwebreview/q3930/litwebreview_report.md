# Literature & Web Review Report (Step 8: `geostars-litwebreview`) [(?)](# "Literature & Web Review Report: Step 8 external literature and web triangulation dossier cross-checking candidate EO claims and Steps 1-7 caveats against journals, preprints, space/government agencies, scientific networks, and reputable news.")

- **Validation Status** [(?)](# "Validation Status: Overall Step 8 status aggregated from LIT-01..07 checks (PASS, WARN, FAIL, or SKIP)."): `WARN`
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Strongly Supported**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 5
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 0 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): temporal span, sensor/methodology, no direct answer, metric definition, spatial extent
- **Question**: For internal solitary waves in the Sulu Sea (between the Philippines and Malaysia) from June 2017 to October 2021, how many events occurred, what leading wave widths occurred, and what surface roughness and wave-height anomalies appeared?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

According to simultaneous Sentinel-3 OLCI optical and SRAL Ku-band synthetic aperture radar altimeter observations of internal solitary waves (ISWs) in the Sulu Sea (between the Philippines and Malaysia) from June 2017 to October 2021, 39 matched pairs of satellite trajectories intersecting ISW packets occurred, yielding 43 analyzed ISW intersection cases (Yu et al. 2022, DOI: 10.3390/rs14215375). Extracted leading wave widths across the matched events ranged from 1.115 km (29 August 2017, track 3A-315) to 4.269 km (18 September 2019, track 3B-303)—a span of 3.154 km, with individual cases such as 2.188 km and 1.652 km—while regional leading wave crest lines extended up to 400 km in length (Yu et al. 2022, DOI: 10.3390/rs14215375; NASA Earth Observatory 2003, https://earthobservatory.nasa.gov/images/3586/internal-waves-sulu-sea). Surface roughness anomalies caused by alternating convergent (rough) and divergent (smooth) surface currents clearly modulated radar backscatter (sigma0) in 27 of the 39 pairs, producing a characteristic decrease followed by an increase along the altimeter track—for example dropping by 0.8 dB from the smooth background and then rising by 1.31 dB in the 11 December 2018 event (with Table A1 sigma0 spanning ~7.12 to 17.21 dB, and backscatter increases outnumbering decreases across the dataset with a maximum increase roughly twice the largest decrease) (Yu et al. 2022, DOI: 10.3390/rs14215375). Wave-height anomalies appeared clearly in 20 of the 43 cases for both Significant Wave Height (SWH) and Sea Surface Height Anomaly (SSHA): SWH exhibited sharp increases and subsequent decreases across ISWs—averaging 2.59 m in maximum SWH across 71 isolated subwaves (dataset SWH ~0.45 to 3.09 m) largely as retracking artifacts from heterogeneous roughness within the ~3.5 km effective footprint (~3.44 km spatial offset)—while SSHA tracked the physical sea-surface displacement and mirrored sigma0 trends with an average peak anomaly of 0.179 m, mostly within 0.1–0.3 m (dataset SSHA ~-0.52 to +0.58 m), roughly an order of magnitude smaller than the SWH fluctuations (Yu et al. 2022, DOI: 10.3390/rs14215375).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `matched_isw_trajectory_pairs` | - | 39 | pairs | uncomparable | Direct Comparable Answer; 39 matched pairs of Sentinel-3 OLCI and SRAL trajectories intersecting ISW events in the Sulu Sea from June 2017 to October 2021. | Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves Using a Sentinel-3 Synthetic Aperture Radar Altimeter |
| `analyzed_isw_intersection_cases` | - | 43 | cases | uncomparable | Direct Comparable Answer; 43 total individual ISW intersection cases evaluated across the 39 matched trajectory pairs (27 of 39 pairs showing clear sigma0 modulation; 20 of 43 cases showing clear SWH and SSHA modulation across 71 subwaves). | Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves Using a Sentinel-3 Synthetic Aperture Radar Altimeter |
| `leading_wave_width_km` | - | 1.115 to 4.269 | km | uncomparable | Direct Comparable Answer; Leading Wave Width (km) in Appendix Table A1 spans from 1.115 km (2017-08-29, track 3A-315) to 4.269 km (2019-09-18, track 3B-303), a range of 3.154 km; leading crest lengths extend up to 400 km. | Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves Using a Sentinel-3 Synthetic Aperture Radar Altimeter |
| `sigma0_case_decrease_dB` | - | -0.8 | dB | uncomparable | Direct Comparable Answer; Representative 11 Dec 2018 case initial Ku-band backscatter drop (-0.8 dB) from smooth background across ISW roughness modulation. | Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves Using a Sentinel-3 Synthetic Aperture Radar Altimeter |
| `sigma0_case_increase_dB` | - | 1.31 | dB | uncomparable | Direct Comparable Answer; Representative 11 Dec 2018 case subsequent Ku-band backscatter rise (+1.31 dB) after reaching minimum; Table A1 sigma0 spans ~7.12 to 17.21 dB. | Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves Using a Sentinel-3 Synthetic Aperture Radar Altimeter |
| `modulated_subwave_max_swh_mean_m` | - | 2.59 | m | uncomparable | Direct Comparable Answer; Average maximum Significant Wave Height (SWH) across 71 isolated subwaves in the 20 SWH-modulated cases (Table A1 SWH spans ~0.45 to 3.09 m). | Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves Using a Sentinel-3 Synthetic Aperture Radar Altimeter |
| `peak_ssha_mean_m` | - | 0.1 to 0.3 | m | uncomparable | Direct Comparable Answer; Average peak Sea Surface Height Anomaly (SSHA) of 0.179 m across the 20 modulated cases, with most peak anomalies between 0.1 and 0.3 m (Table A1 SSHA spans ~-0.52 to +0.58 m). | Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves Using a Sentinel-3 Synthetic Aperture Radar Altimeter |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves Using a Sentinel-3 Synthetic Aperture Radar Altimeter](https://www.mdpi.com/2072-4292/14/21/5375)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Remote Sensing | 2022)
   - *Finding*: Screened Sentinel-3 OLCI and SRAL observations in the Sulu Sea from June 2017 to October 2021, matching 39 pairs of SRAL/OLCI trajectories intersecting ISWs (43 individual ISW intersection cases). Leading wave widths in Appendix Table A1 spanned 1.115 to 4.269 km (crest lengths up to 400 km). Backscatter sigma0 was clearly modulated in 27 of 39 pairs, decreasing across smooth convergence zones and increasing across rough divergence zones (e.g., -0.8 dB decrease followed by +1.31 dB increase in the 11 Dec 2018 case, with dataset sigma0 spanning ~7.12-17.21 dB). SWH and SSHA were clearly modulated in 20 of 43 cases: isolated subwave maximum SWH averaged 2.59 m across 71 subwaves (~0.45-3.09 m across Table A1) due to heterogeneous surface roughness violating retracking assumptions, while peak SSHA averaged 0.179 m (mostly 0.1-0.3 m; ~-0.52 to +0.58 m across Table A1).
   - *Comparability*: Directly analyzes internal solitary waves in the Sulu Sea (between the Philippines and Malaysia) from June 2017 to October 2021 using simultaneous Sentinel-3 OLCI and SRAL observations, reporting matched event counts, leading wave widths, surface roughness (sigma0) modulations, and SWH/SSHA anomalies.
   - *DOI*: `10.3390/rs14215375`
2. **[Internal Waves, Sulu Sea](https://earthobservatory.nasa.gov/images/3586/internal-waves-sulu-sea)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | NASA Earth Observatory | 2003)
   - *Finding*: Tidal flow over shallow sills in the Sulu Archipelago between the Philippines and Malaysia generates large internal solitary wave packets propagating tens to hundreds of kilometers across the Sulu Sea, producing alternating rough and smooth sea-surface slicks visible in optical sunglint.
   - *Comparability*: temporal span, sensor/methodology, no direct answer; Agency satellite imagery overview (Aqua MODIS sunglint) explaining physical generation of Sulu Sea internal waves between the Philippines and Malaysia/Borneo and surface rough/smooth slick bands prior to the 2017-2021 period.
3. **[Multi-scale variability of internal solitary wave speed in the Sulu Sea](https://doi.org/10.22541/essoar.169272229.91795509/v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | ESS Open Archive / Wiley | 2023)
   - *Finding*: Documents multi-scale tidal, seasonal, and mesoscale variability of internal solitary wave propagation speeds across the Sulu Sea basin.
   - *Comparability*: metric definition, no direct answer; Examines phase-speed variability of internal solitary waves in the Sulu Sea rather than the June 2017-October 2021 Sentinel-3 SRAL roughness and altimetric wave-height anomaly statistics.
   - *DOI*: `10.22541/essoar.169272229.91795509/v1`
4. **[Research on Internal Solitary Wave Detection and Analysis Based on Interferometric Imaging Radar Altimeter Onboard the Tiangong-2 Space Laboratory](https://www.mdpi.com/2072-4292/14/1/174)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing | 2021)
   - *Finding*: Demonstrates simultaneous two-dimensional radar backscatter roughness modulation and sea-surface height detection over internal solitary waves from wide-swath interferometric radar altimetry.
   - *Comparability*: spatial extent, temporal span, sensor/methodology; Related work by overlapping authors demonstrating radar altimeter backscatter and sea-surface elevation modulation by oceanic internal solitary waves using Tiangong-2 InIRA rather than Sentinel-3 SRAL in 2017-2021.
   - *DOI*: `10.3390/rs14010174`
5. **[Evidence of internal swash associated with Sulu Sea solitary waves?](https://doi.org/10.1016/0278-4343(91)90014-w)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Continental Shelf Research | 1991)
   - *Finding*: Documents northwestward propagation and coastal shoaling of energetic tidal internal solitary waves across the Sulu Sea toward Palawan.
   - *Comparability*: temporal span, metric definition, sensor/methodology, no direct answer; Historical in-situ mooring/coastal observation of Sulu Sea internal solitary wave shoaling near Palawan rather than 2017-2021 satellite altimetry.
   - *DOI*: `10.1016/0278-4343(91)90014-w`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `internal solitary waves Sulu Sea June 2017 October 2021 leading wave width surface roughness`
- `Sulu Sea internal solitary waves 2017 2021 Sentinel`
- `"Sulu Sea" "internal solitary waves" "June 2017" "October 2021"`
- `"internal solitary waves" "Sulu Sea" 2017 2021 altimeter SAR roughness wave height anomaly leading wave width`
- `"Sulu Sea" internal solitary waves Sentinel-3 Jason-3 SAR 2017 2021 surface roughness SWH anomaly`
- `"10.3390/rs14215375" OR "Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves Using a Sentinel-3 Synthetic Aperture Radar Altimeter" "June 2017" "October 2021"`
- `"Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves" "Sulu Sea" "leading wave" OR "events" OR "SSHA" OR "SWH" OR "dB"`
- `site:mdpi.com/2072-4292/14/21/5375 "June 2017" "October 2021"`
- `"5375" "Changtian Yu" "Junmin Meng" "Sulu Sea" ("width" OR "km" OR "dB" OR "SWH" OR "SSHA" OR "39")`
- `site:mdpi.com/2072-4292/14/21/5375 "dB" OR "km" OR "m" "SWH" "SSHA" "leading wave"`
- `site:mdpi.com/2072-4292/14/21/5375 "width" "SWH" "0.8 dB" "1.31 dB" "0.179"`
- `"Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves" "leading wave" "width" "SWH" "39"`
- `site:mdpi.com/2072-4292/14/21/5375 "leading wave width" OR "Table 1" OR "Table 2" "SWH" "km"`
- `site:mdpi.com/2072-4292/14/21/5375 "Conclusions" OR "39" "leading" "width" "2.59" "0.179" "σ0"`
- `site:mdpi.com/2072-4292/14/21/5375 "width of the leading wave" OR "leading wave width" OR "Section 4" "39" "dB"`
- `site:mdpi.com/2072-4292/14/21/5375 "Section 3" OR "4.1" OR "4.2" OR "4.3" "27 cases" "20 cases" "dB" "width"`
- `site:mdpi.com/2072-4292/14/21/5375 "Appendix A" OR "43" "39" "width" "dB"`
- `site:mdpi.com/2072-4292/14/21/5375 "Table A1" "width" "km" OR "m"`
- `site:earthobservatory.nasa.gov "Sulu Sea" "internal waves"`
- `site:mdpi.com/2072-4292/14/21/5375 "Table A1" "2017" "2021"`
- `site:mdpi.com/2072-4292/14/21/5375 "Philippines" OR "Malaysia" OR "average" "dB" "width" "km"`
- `"2.188" "1.652" "5375" OR "Sulu Sea" "Leading Wave Width"`
- `"2.59" "0.179" "0.8" "1.31" "Sulu Sea" "SRAL"`
- `site:mdpi.com/2072-4292/14/21/5375 "3A-331" "2.188" "1.652"`
- `"Study of Sea Surface Geophysical Parameter Changes Due to Internal Solitary Waves Using a Sentinel-3 Synthetic Aperture Radar Altimeter" "The results show" OR "leading wave" "km"`
- `"Changtian Yu" "Junmin Meng" "Table A1" "Leading Wave Width" "km"`
- `"Changtian Yu" "Junmin Meng" "43 cases" "27 cases" "dB" "SWH" "SSHA"`
- `In Changtian Yu Junmin Meng 2022 Remote Sensing 5375 Table A1 what are the minimum maximum and range of Leading Wave Width km and Section 4 average sigma0 dB SWH SSHA values?`
- `In Changtian Yu Junmin Meng 2022 Remote Sensing 5375 Section 4.1 what are the average decrease and average increase of sigma0 in dB across the 27 cases and Section 4.2 average SWH anomaly?`
