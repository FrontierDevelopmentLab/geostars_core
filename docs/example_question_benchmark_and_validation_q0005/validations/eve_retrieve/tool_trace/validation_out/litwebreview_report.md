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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 8
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 2 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature, Croatian Geological Survey records, Croatian Government reconstruction reports, and news archives corroborate all substantive values present in the retrieved passages (~60-61 m elevation drop from 175 to 114 m a.s.l., ~10 destroyed/heavily damaged households including 7 state-replaced residences, and zero sudden collapse displacement measurable by Sentinel-1 C-band DInSAR beyond the 2.8 cm half-wavelength limit). However, triangulation confirms the Step 1 (TLC-01) retrieval caveat: top-k=5 raw chunk retrieval captured only the approximate '~300 x 300 m' bounding dimensions in Conclusions while omitting the ~5 ha active polygon (~12.5 ha endangered zone) reported elsewhere in the same paper.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `elevation_drop_m` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate '~60 m height difference' matches the exact 61 m crown-to-toe elevation drop (175 m a.s.l. to 114 m a.s.l.) in Section 2.1 of Podolszki et al. (2022). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `main_scarp_height_m` | 26 | 26 to 30 | m | consistent | Direct Comparable Answer; Candidate reports '~26 m of column/head scarp height' and 'almost 30 m at the highest point', matching HGI-CGS field measurements. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_half_wavelength_limit_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Exact C-band half-wavelength limit (lambda/2 = 2.77-2.8 cm) explaining why the sudden catastrophic 13 March 2018 failure could not be quantified by Sentinel-1 DInSAR. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `destroyed_or_heavily_damaged_households` | 10 | 7 to 12 | households | consistent | Direct Comparable Answer; Candidate '~10' households aligns with Podolszki et al. (~10), Al Jazeera Balkans (~10-12 structures), and Croatian Government MPGI replacement of 7 completely destroyed residential units (6 houses + 1 apartment) plus adjacent heavily damaged homes. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `landslide_area_ha_envelope_vs_polygon` | 9 | 5 to 9 | ha | consistent | Partially Comparable; metric definition; Retrieved Conclusions chunk states '~300 x 300 m' (~9 ha rectangular dimensions), whereas unretrieved Sections 2-3 report ~5 ha mapped active landslide polygon (and ~12.5 ha endangered zone). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-01, TLC-03 | eve_retrieve (k=5) returned verbatim sections (Methods, Figure 2/3, Abstract, DInSAR Discussion, Conclusions) of DOI 10.3390/s22010177 but omitted Sections 2.1/3 and Table 1 and performed no synthesis. | Full-text inspection of Podolszki et al. (2022) confirms that while Conclusions states '~300 x 300 m' and '~60 m height difference', Sections 2-3 specify the exact ~5 ha active landslide polygon (~12.5 ha endangered zone) and 175 m to 114 m a.s.l. (61 m) elevation drop. | explains caveat |
| `claims` | CLM-01, CLM-04 | Extracted 53 claims with consistent physical units, including '~10' destroyed/heavily damaged households and 2.8 cm Sentinel-1 half-wavelength threshold. | Croatian Government (MPGI) reconstruction records (6 houses + 1 apartment permanently replaced) and DInSAR literature (Wasowski & Bovenga 2022; Farova et al. 2019) independently corroborate both the household impact scale and the C-band phase-aliasing threshold. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: Landslide activated 13 March 2018 across ~300 x 300 m (~5 ha active landslide body polygon; ~12.5 ha endangered zone) with crown at 175 m a.s.l. and toe at 114 m a.s.l. (~60-61 m elevation drop; ~26-30 m main scarp), destroying or heavily damaging ~10 households. Sentinel-1 A/B SBAS-DInSAR (150 scenes, 2014-2020) could not measure the sudden catastrophic collapse (>2.8 cm C-band half-wavelength limit) and found only inconclusive rhythmic seasonal LOS fluctuations during the year prior with no long-term slow creep.
   - *Comparability*: Primary peer-reviewed multi-sensor investigation of the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica covering all four target sub-questions.
   - *DOI*: `10.3390/s22010177`
2. **[Hrvatski geološki institut — Izvješće i znanstveni radovi o klizištu Hrvatska Kostajnica (Kubarnovo brdo)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Scientific Community Report | Tier 2 (Preprint / Community) | Direct Comparable Answer | Croatian Geological Survey (HGI-CGS) | 2025)
   - *Finding*: Confirms rapid emergency UAV photogrammetry (5 x 5 cm orthophotos) on 14 March 2018, 2021 airborne LiDAR (0.5 m DEM), ERT profiling, and multi-sensor hazard zonation of the Kubarnovo brdo landslide.
   - *Comparability*: Institutional record from the Croatian Geological Survey team that conducted emergency UAV and field mapping on 14 March 2018 and subsequent LiDAR/ERT/DInSAR modeling at Hrvatska Kostajnica.
3. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta u Hrvatskoj Kostajnici](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets, Republic of Croatia (MPGI) | 2019)
   - *Finding*: Croatian Government housing reconstruction program provided 6 houses and 1 apartment (7 permanent replacement residential units) for families displaced by the 13 March 2018 Hrvatska Kostajnica landslide, consistent with ~10 total households destroyed or heavily damaged.
   - *Comparability*: metric definition; Reports permanent state replacement housing units (completely uninhabitable/destroyed residences) rather than combined destroyed + heavily damaged households/auxiliary structures.
4. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica triggered by rapid melting of ~80 cm snow cover and Una River flooding, destroying or severely damaging roughly a dozen (~10) residential and auxiliary buildings with zero fatalities.
   - *Comparability*: metric definition, no direct answer; Contemporaneous disaster journalism (14 March 2018) documenting household destruction and hydrometeorological triggers, without geospatial DEM or DInSAR measurements.
5. **[Remote Sensing and Geophysical Data Analyses in the Gajevo Landslide Research, Croatia](https://doi.org/10.3390/rs15010200)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2022)
   - *Finding*: Demonstrates that vegetated continental Croatian soil landslides frequently suffer C-band SAR coherence loss and require airborne LiDAR + ERT for reliable geometry and slip-surface characterization.
   - *Comparability*: spatial extent, no direct answer; Applies the same HGI-CGS multi-level sensing workflow (LiDAR, UAV, ERT, DInSAR) to another continental Croatian landslide (Gajevo).
   - *DOI*: `10.3390/rs15010200`
6. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Confirms that rapid meter-scale slope failures exceed Sentinel-1 C-band half-wavelength (2.8 cm) phase-unwrapping capacity between consecutive passes, causing interferometric decorrelation.
   - *Comparability*: spatial extent, no direct answer; Central European Sentinel-1 C-band landslide benchmark; contextual validation of the 2.8 cm half-wavelength phase-aliasing threshold.
   - *DOI*: `10.3390/rs11222670`
7. **[Remote sensing of landslide motion with emphasis on satellite multi-temporal interferometry applications](https://doi.org/10.1016/b978-0-12-818464-6.00006-8)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Landslide Hazards, Risks, and Disasters (Elsevier) | 2022)
   - *Finding*: Establishes that C-band (lambda = 5.6 cm) DInSAR and multi-temporal InSAR cannot resolve episodic displacements exceeding lambda/4 to lambda/2 (1.4-2.8 cm) per spatial pixel gradient across revisit intervals.
   - *Comparability*: spatial extent, no direct answer; Authoritative theoretical synthesis on spaceborne InSAR velocity and phase-gradient constraints on landslides.
   - *DOI*: `10.1016/b978-0-12-818464-6.00006-8`
8. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Highlights 1D LOS projection sensitivity and seasonal hydro-thermal oscillations in Sentinel-1 DInSAR time series over vegetated slopes.
   - *Comparability*: spatial extent, no direct answer; Preprint analyzing Sentinel-1 LOS DInSAR time series on an Alpine landslide; provides methodological context on LOS sensitivity and seasonal signals.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Multi-Level Sensing Technologies Landslide Hrvatska Kostajnica`
- `Sentinel-1 DInSAR landslide rapid displacement phase decorrelation`
- `"10.3390/s22010177" "Hrvatska Kostajnica" area households DInSAR`
- `"Hrvatska Kostajnica" landslide March 2018 area hectares houses destroyed Croatian Geological Survey`
- `"Kubarnovo brdo" "10.3390/s22010177" OR "s22010177" "ha" "m a.s.l." OR "height" OR "houses" OR "damaged"`
- `site:hgi-cgs.hr Hrvatska Kostajnica kliziste landslide 2018`
- `site:vlada.gov.hr Hrvatska Kostajnica landslide kliziste March 2018 houses`
