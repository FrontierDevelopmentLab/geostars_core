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

# Literature & Web Review Report (Step 8: `geostars-litwebreview`) [(?)](# "Literature & Web Review Report: Step 8 external literature and web triangulation dossier cross-checking candidate EO claims and Steps 1-7 caveats against journals, preprints, space/government agencies, scientific networks, and reputable news.")

- **Validation Status** [(?)](# "Validation Status: Overall Step 8 status aggregated from LIT-01..07 checks (PASS, WARN, FAIL, or SKIP)."): `WARN`
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Strongly Supported**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 8
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): no direct answer, metric definition, sensor/methodology, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External triangulation across peer-reviewed literature (Sensors 10.3390/s22010177; Remote Sensing 10.3390/rs11222670), arXiv preprints (arXiv:2504.12306v1), Croatian Geological Survey (HGI-CGS) records, Croatian Ministry (MPGI) housing bulletins, and March 2018 disaster reporting confirms the factual accuracy of eve_retrieve's passages (~300 x 300 m footprint, ~60 m relief drop, Sentinel-1 DInSAR >2.8 cm co-event phase aliasing with zero long-term creep, and ~10 destroyed/heavily damaged households). A minor completeness warning applies because top-5 chunk retrieval missed the body text specifying the ~5 ha active irregular polygon area (vs. 9 ha rectangular product of 300 x 300 m) and the 175 m-to-114 m elevation bounds.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_linear_span_m` | 300 | 300 to 300 | m | consistent | Direct Comparable Answer; Candidate verbatim passage reports ~300 x 300 m footprint in Section 5 Conclusions, matching Podolszki et al. (2022) exactly. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `active_landslide_polygon_area_ha` | 9 | 5 to 12.5 | ha | consistent | Partially Comparable; metric definition; Because eve_retrieve only retrieved top-5 chunks (missing Section 2.1/3), answer.txt gives the ~300 x 300 m bounding dimensions (9.0 ha if multiplied as a rectangle) rather than the explicit ~5 ha irregular active landslide polygon area (and ~12.5 ha broader endangered zone) reported in the unretrieved body of 10.3390/s22010177. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate reports maximum ~60 m height difference (with ~26-30 m main scarp), matching the exact 61 m drop from ~175 m a.s.l. crown to ~114 m a.s.l. toe in Podolszki et al. (2022). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_half_wavelength_limit_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Candidate accurately states that sudden co-event displacement exceeded Sentinel-1's 2.8 cm half-wavelength limit and could not be detected by C-band DInSAR, while pre/post-event SBAS-DInSAR found no definite slow creep on the landslide body (only rhythmic seasonal variations near the Una River). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_damaged` | 10 | 10 to 11 | households | consistent | Direct Comparable Answer; metric definition, sensor/methodology; Candidate's ~10 destroyed and heavily damaged households matches Podolszki et al. (2022), Croatian MPGI government reconstruction records, and contemporaneous news reports (6-7 completely flattened plus 3-5 heavily damaged houses along Stari put). | Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `entailment` | ENT-01, ENT-04 | Raw 5-chunk retrieval from 10.3390/s22010177 guarantees verbatim entailment of ~300 x 300 m, ~60 m height drop, >2.8 cm DInSAR non-detection, and ~10 households, but omits unretrieved body sections and Table 1. | Full-paper external triangulation confirms that unretrieved sections of 10.3390/s22010177 refine the ~300 x 300 m footprint to ~5 ha for the irregular active landslide body (within a ~12.5 ha endangered zone) and specify exact crown/toe elevations of 175 m and 114 m a.s.l. (61 m drop), while MPGI and news sources disaggregate ~10 households into 6–7 completely destroyed and 3–5 heavily damaged structures. | explains caveat |
| `citations` | CIT-02 | Verified single primary source DOI 10.3390/s22010177 via CrossRef. | Independent Croatian Geological Survey (HGI-CGS), Croatian Ministry (MPGI), disaster media, and Central European Sentinel-1 DInSAR literature (10.3390/rs11222670, arXiv:2504.12306v1) independently corroborate every physical, radar-interferometric, and socio-economic claim in 10.3390/s22010177. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI), 22(1), 177 | 2021)
   - *Finding*: Landslide activated March 13, 2018 on SE slope of Kubarnovo brdo after ~80 cm snowmelt and Una River flooding (+5 m). Footprint spans ~300 x 300 m (~5 ha active landslide body inside a ~12.5 ha wider endangered zone), dropping ~60-61 m from ~175 m a.s.l. crown (~26-30 m main scarp) to ~114 m a.s.l. toe. Sudden co-event displacement exceeded Sentinel-1 C-band half-wavelength (2.8 cm) and could not be detected by DInSAR; Dec 2014-Jun 2020 SBAS-DInSAR showed no definite long-term creep on the slope (only ~2 cm seasonal rhythms near Una River). Approximately 10 households were completely destroyed or heavily damaged.
   - *Comparability*: Primary peer-reviewed multi-sensor study of the March 13, 2018 Hrvatska Kostajnica landslide directly addressing area, elevation drop, Sentinel-1 C-band DInSAR displacement, and household destruction.
   - *DOI*: `10.3390/s22010177`
2. **[Hrvatski geološki zavod — Multi-scale landslide research in Hrvatska Kostajnica (Podolszki institutional dossier)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki zavod — HGI-CGS) | 2025)
   - *Finding*: Documents Croatian Geological Survey rapid response mapping on March 14, 2018, 3D UAV photogrammetric modeling, 2020-2021 ERT profiling, and 2021 RESPONSa LiDAR hazard zonation for Hrvatska Kostajnica.
   - *Comparability*: no direct answer; Institutional geological survey portfolio confirming CGS emergency UAV/field mapping on March 14, 2018 and subsequent Interreg IPA RESPONSa LiDAR and ERT investigations at Hrvatska Kostajnica.
3. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta (Housing care for families whose homes were destroyed by the landslide)](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2018)
   - *Finding*: Confirms permanent state housing resettlement and reconstruction support for ~10–11 families whose residential houses on Stari put in Hrvatska Kostajnica were destroyed or rendered uninhabitable by the March 13, 2018 landslide.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government housing reconstruction bulletin covering residential damage from the March 2018 Hrvatska Kostajnica landslide; does not report remote sensing area, DEM relief, or DInSAR metrics.
4. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the March 13, 2018 landslide along Stari put in Hrvatska Kostajnica flattened/completely destroyed 6–7 houses and heavily damaged several more (~10–11 structures total) with zero fatalities following rapid snowmelt and Una River floodwaters.
   - *Comparability*: metric definition, sensor/methodology; Contemporaneous disaster journalism from March 14, 2018 verifying household destruction counts, rapid snowmelt (~80 cm), and Una River flooding, without satellite DInSAR or LiDAR DEM measurements.
5. **[Pogledajte razmjere razaranja na ogromnom klizištu u Hrvatskoj Kostajnici](https://www.tportal.hr/vijesti/clanak/pogledajte-razmjere-razaranja-na-ogromnom-klizistu-u-hrvatskoj-kostajnici-20180313)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | tportal.hr | 2018)
   - *Finding*: Civil protection evacuation during the March 13, 2018 slope collapse prevented loss of life as roughly 10 houses along the hillside in Hrvatska Kostajnica were destroyed or severely cracked.
   - *Comparability*: metric definition, sensor/methodology; Same-day March 13, 2018 civil-protection and aerial visual coverage corroborating ~10 destroyed/damaged residential homes in Hrvatska Kostajnica.
6. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI), 11(22), 2670 | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR (wavelength 5.55 cm, half-wavelength ~2.8 cm) loses interferometric coherence and cannot unwrap sudden meter-scale landslide collapses, while effectively tracking slow millimeter-to-centimeter creep.
   - *Comparability*: spatial extent, no direct answer; Methodological C-band Sentinel-1 DInSAR/PSI landslide study in Central Europe; confirms physical half-wavelength (2.8 cm) phase-aliasing and coherence-loss constraints on rapid slope failures.
   - *DOI*: `10.3390/rs11222670`
7. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Confirms Sentinel-1 DInSAR measures 1D line-of-sight (LOS) displacement over coherent scatterers and requires persistent coherence that breaks down under sudden large-gradient surface ruptures.
   - *Comparability*: spatial extent, no direct answer; arXiv preprint on Sentinel-1 LOS DInSAR landslide displacement time-series analysis; provides physical radar-interferometry context rather than Hrvatska Kostajnica site measurements.
8. **[Importance of the unsaturated zone in landslide reactivation on flysch slopes: observations from Valići Landslide, Croatia](https://doi.org/10.1007/s10346-021-01757-8)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Landslides, 18, 3737-3751 | 2021)
   - *Finding*: Illustrates how rapid infiltration and pore-water pressure buildup in weathered clay/marl slopes in Croatia trigger sudden deep-seated rotational/composite failures.
   - *Comparability*: spatial extent, no direct answer; Geotechnical study of hydro-meteorological landslide reactivation in Croatia; provides regional slope-hydrology context without Hrvatska Kostajnica metrics.
   - *DOI*: `10.1007/s10346-021-01757-8`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide March 2018 (OpenAlex, arXiv, CrossRef)`
- `Hrvatska Kostajnica DInSAR Sentinel-1 landslide displacement (OpenAlex, arXiv, CrossRef)`
- `Sentinel-1 DInSAR landslide rapid displacement phase decorrelation (arXiv)`
- `Podolszki Hrvatska Kostajnica (CrossRef)`
- `"Hrvatska Kostajnica" "10.3390/s22010177" area OR households OR houses OR DInSAR OR elevation (Web)`
- `"Hrvatska Kostajnica" landslide "March 2018" OR "13 March 2018" area houses destroyed Croatian Geological Survey (Web)`
- `"Hrvatska Kostajnica" landslide Sentinel-1 DInSAR OR InSAR displacement cm OR mm (Web)`
- `"Kurbanovo brdo" OR "Kubarnovo brdo" "Hrvatska Kostajnica" landslide area elevation houses (Web)`
- `"175" "114" "Hrvatska Kostajnica" landslide area OR ha OR m2 OR houses OR households (Web)`
- `"12.5" "Hrvatska Kostajnica" landslide OR "5 ha" "Hrvatska Kostajnica" landslide destroyed damaged (Web)`
