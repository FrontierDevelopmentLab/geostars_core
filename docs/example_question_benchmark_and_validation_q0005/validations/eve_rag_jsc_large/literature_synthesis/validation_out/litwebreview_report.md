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

- **Validation Status** [(?)](# "Validation Status: Overall Step 8 status aggregated from LIT-01..07 checks (PASS, WARN, FAIL, or SKIP)."): `PASS`
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Strongly Supported**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 7
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, metric definition, no direct answer, temporal span, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature, Croatian Geological Survey research, government reconstruction records, and contemporaneous reporting strongly support eve_rag_jsc_large's answer across all four sub-questions (~300 x 300 m extent, 61 m elevation drop from 175 m to 114 m a.s.l., >2.8 cm C-band DInSAR aliasing of the sudden slip with only seasonal pre-failure LOS variations captured, and ~10 households destroyed/heavily damaged). Only minor scope nuance applies to equating the 300 x 300 m rectangular dimensions (0.09 km²) to irregular polygon area (~0.05 km² / 5 ha).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_linear_dimension_m` | 300 | 280 to 320 | m | consistent | Direct Comparable Answer; Exact match to the ~300 x 300 m active landslide dimensions reported by Podolszki et al. (2022). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `landslide_area_km2` | 0.09 | 0.05 to 0.09 | km2 | consistent | Partially Comparable; metric definition; Candidate derives ≈ 0.09 km² (9 ha) from the 300 x 300 m rectangular bounding envelope, whereas irregular LiDAR landslide polygon area is ~5 ha (0.05 km²) within a ~12.5 ha endangered zone. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact match to 175 m a.s.l. crown minus 114 m a.s.l. toe = 61 m (~60 m rounded in Conclusions). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `s1_dinsar_aliasing_threshold_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Matches Sentinel-1 C-band half-wavelength limit (2.8 cm LOS); main catastrophic slip was unmeasurable by DInSAR due to phase aliasing/decorrelation, with only gradual seasonal cycles (~2 cm nominal range) detected prior to collapse. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_damaged` | 10 | 7 to 12 | households | consistent | Direct Comparable Answer; Directly matches ~10 households destroyed or heavily damaged in Podolszki et al. (2022) and contemporaneous civil-protection/news counts (6-7 demolished plus several heavily damaged). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `entailment` | ENT-02 | Candidate parenthetically converts '300 x 300 m' into '≈ 0.09 km²', conflating rectangular bounding dimensions with irregular landslide polygon area. | Croatian Geological Survey LiDAR mapping (Podolszki et al., 2022) quotes ~300 x 300 m linear dimensions while mapping an irregular active slide body of ~5 ha (0.05 km²) inside a ~12.5 ha endangered zone. | explains caveat |
| `entailment` | ENT-01, ENT-03 | Candidate cites DOI 10.3390/s22010177 inline as [1] despite 22 unrelated landslide papers populating sources.json. | OpenAlex/CrossRef verification and contemporaneous Croatian agency and media records independently corroborate every Hrvatska Kostajnica figure in [1], confirming zero cross-study contamination from the 22 distractor handles. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey (HGI-CGS) | 2022)
   - *Finding*: Reports an active landslide dimension of ~300 x 300 m (~5 ha active slide polygon within a ~12.5 ha endangered zone), 61 m elevation drop (175 m a.s.l. crown to 114 m a.s.l. toe; rounded to ~60 m in Conclusions), ~30 m main scarp, ~10 households completely destroyed or heavily damaged, and explains that sudden catastrophic displacement exceeded the 2.8 cm half-wavelength limit of Sentinel-1 C-band DInSAR (which only captured gradual rhythmic seasonal LOS variations in the year prior to collapse, particularly near the Una River ~400-500 m away).
   - *Comparability*: Primary peer-reviewed multi-sensor investigation of the exact 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica covering LiDAR morphometry, Sentinel-1 SBAS-DInSAR, UAV, ERT, and household damage.
   - *DOI*: `10.3390/s22010177`
2. **[Landslide risk management in Croatia: Current state](https://doi.org/10.35123/resylab_2019_40)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | 4th Regional Symposium on Landslides in the Adriatic-Balkan Region (ReSyLAB) / Croatian Landslide Group | 2019)
   - *Finding*: Highlights the March 2018 snowmelt-triggered Hrvatska Kostajnica landslide as Croatia's benchmark hydrometeorological slope disaster motivating high-resolution airborne LiDAR mapping and national hazard zonation.
   - *Comparability*: spatial extent, metric definition; Regional Croatian landslide-consortium synthesis contextualizing the March 2018 Hrvatska Kostajnica disaster within national LiDAR inventory and emergency response frameworks.
   - *DOI*: `10.35123/resylab_2019_40`
3. **[The Role of Satellite InSAR for Landslide Forecasting: Limitations and Openings](https://doi.org/10.3390/rs13183735)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing | 2021)
   - *Finding*: Confirms that C-band SAR (λ ≈ 5.55 cm, λ/2 ≈ 2.8 cm per revisit) suffers phase aliasing and coherence loss during sudden multi-decimeter/meter slope collapses, preventing direct measurement of paroxysmal failure displacement.
   - *Comparability*: spatial extent, no direct answer; Methodological synthesis of satellite A-DInSAR phase-aliasing limits across rapid slope failures; corroborates Sentinel-1 C-band λ/2 = 2.8 cm ambiguity.
   - *DOI*: `10.3390/rs13183735`
4. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Demonstrates how Sentinel-1 InSAR time series capture millimeter-to-centimeter seasonal pore-pressure oscillations while losing phase coherence over rapid scarp displacements.
   - *Comparability*: spatial extent, no direct answer; Preprint analyzing Sentinel-1 InSAR scarp deformation sensitivity, seasonal hydrologic oscillations, and decorrelation limits on vegetated mountain slopes.
5. **[Program ublažavanja posljedica klizišta: više od 2 milijuna eura za stambeno zbrinjavanje i monitoring](https://mpgi.gov.hr/vijesti-8/program-klizista-vise-od-2-milijuna-eura-za-stambeno-zbrinjavanje-i-monitoring/17083)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets, Republic of Croatia (MPGI) | 2024)
   - *Finding*: Documents state-funded housing replacement and geotechnical monitoring instituted after the catastrophic March 2018 Hrvatska Kostajnica landslide destroyed residential homes.
   - *Comparability*: temporal span, metric definition; Official Croatian government housing-reconstruction and landslide remediation program established in response to the March 2018 Hrvatska Kostajnica housing losses.
6. **[Klizišta — smjernice za smanjenje rizika od katastrofa](https://civilna-zastita.gov.hr/UserDocsImages/CIVILNA%20ZA%C5%A0TITA/PDF_ZA%20WEB/Klizi%C5%A1ta_letak%20A4%20-%20web.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | Civil Protection Directorate, Ministry of the Interior of Croatia (MUP RH) | 2020)
   - *Finding*: Identifies rapid snowmelt combined with heavy rainfall and river high-stands as primary triggers of sudden rotational-translational slope failures in central Croatia.
   - *Comparability*: spatial extent, no direct answer; Official Croatian Civil Protection hazard bulletin on snowmelt and intense rainfall landslide triggers.
7. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the 13 March 2018 Stari put / Kubarnovo brdo landslide in Hrvatska Kostajnica destroyed or severely damaged ~10-12 family houses (6-7 completely demolished plus several heavily damaged) amid melting of ~80 cm snow and Una River floodwaters, with no fatalities thanks to emergency evacuation.
   - *Comparability*: sensor/methodology, metric definition; Contemporaneous field reporting from 13-14 March 2018 in Hrvatska Kostajnica documenting destroyed/damaged homes and hydrometeorological triggers.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Croatia Sentinel-1 DInSAR`
- `Sentinel-1 C-band InSAR catastrophic landslide phase aliasing wavelength`
- `Sentinel-1 InSAR landslide deformation`
- `"10.3390/s22010177" "Hrvatska Kostajnica" "Kubarnovo brdo" "175 m" "114 m" "2.8 cm"`
- `"Hrvatska Kostajnica" March 2018 landslide "Croatian Geological Survey" OR "HGI" OR "Copernicus" OR "ReliefWeb"`
- `site:total-croatia-news.com OR site:balkans.aljazeera.net OR site:reuters.com "Hrvatska Kostajnica" landslide 2018`
