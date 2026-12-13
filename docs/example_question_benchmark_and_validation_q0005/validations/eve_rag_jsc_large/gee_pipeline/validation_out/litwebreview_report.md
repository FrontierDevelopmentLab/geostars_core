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
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Divergent**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 9
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 5 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, sensor/methodology, spatial extent, no direct answer, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External verification against Podolszki et al. (Sensors 2022), Croatian Geological Survey (HGI-CGS) field reports, NASA ASF InSAR documentation, and contemporaneous news confirms eve_rag_jsc_large's elevation drop (~61 m, 175 m to 114 m a.s.l.), ~300 x 300 m outer dimensions, C-band 2.8 cm half-wavelength aliasing explanation, and ~10 destroyed/heavily damaged households. However, full-text inspection reveals two partial omissions caused by incomplete RAG chunking: Section 3.1 explicitly reports that 'only 2 cm' LOS displacement was detected at the landslide center by Sentinel-1 SBAS-DInSAR, and Section 4.6 refines the active landslide body area from the ~300 x 300 m (0.09 km2) bounding footprint to ~5 ha (0.05 km2).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_linear_dimension_m` | 300 | 300 to 300 | m | consistent | Direct Comparable Answer; Exact match to Sections 2.1 and 5 of Podolszki et al. (2022), which report ~300 x 300 m planar dimensions. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `landslide_area_km2` | 0.09 | 0.05 to 0.09 | km2 | consistent | Partially Comparable; metric definition; Candidate multiplied the ~300 x 300 m bounding dimensions from Sections 2.1/5 to obtain ~0.09 km2 (9 ha), omitting Section 4.6's LiDAR/UAV mapped active landslide body polygon area of ~5 ha (0.05 km2) within a ~12.5 ha endangered zone. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact match: Section 2.1 reports ~61 m maximum height difference (175 m a.s.l. crown minus 114 m a.s.l. toe) and Section 5 rounds this to ~60 m; candidate accurately cites both. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_elevation_m_asl` | 175 | 175 to 175 | m | consistent | Direct Comparable Answer; Exact match to the 175 m a.s.l. landslide crown elevation in Podolszki et al. (2022). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation_m_asl` | 114 | 114 to 114 | m | consistent | Direct Comparable Answer; Exact match to the 114 m a.s.l. landslide toe elevation in Podolszki et al. (2022). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_half_wavelength_aliasing_limit_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Exact match to the 2.8 cm Sentinel-1 C-band half-wavelength limit reported in Sections 3.1 and 4.2 of Podolszki et al. (2022) and NASA ASF specifications (lambda/2 = 2.773 cm). Note, however, that candidate omitted Section 3.1's explicit statement that 'Only 2 cm displacement was detected in the center of landslide area'. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | 10 | 7 to 12 | households | consistent | Direct Comparable Answer; Exact match to Section 5 of Podolszki et al. (2022) ('~10' households completely destroyed or heavily damaged; odd house numbers 11-19 removed and 7, 9 damaged on Stari put Street) and regional news reports ('desetak kuća', ~7-12 structures). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `integrity` | INT-01 | Step 1 failed INT-01 ('Graph has no nodes') because eve_rag_jsc_large is a non-code RAG prose response evaluated under gee_pipeline mode. | Podolszki et al. (2022) and HGI-CGS (2018) show that answering all four parts of q0005 requires 150-scene Sentinel-1A/B SLC SBAS-DInSAR processing, 0.5 m airborne LiDAR/UAV DEMs, and Stari put Street cadastral damage inspections—none of which can be computed from GEE's GRD-only catalog alone. | explains caveat |
| `sanity` | SAN-03, SAN-05 | Step 2 confirmed COPERNICUS/S1_GRD existence and 197 Sentinel-1 scenes over Hrvatska Kostajnica between 2017-03-01 and 2018-04-01. | Section 3.1 of Podolszki et al. (2022) corroborates dense multi-year Sentinel-1A/B orbital coverage over the site, analyzing 150 SLC scenes spanning 1 December 2014 to 13 June 2020. | confirms |
| `compatibility` | CMP-01, CMP-03, CMP-04 | Step 3 warned (CMP-03) that the candidate omitted quantitative SBAS-DInSAR LOS displacement figures and relied on a ~300 x 300 m bounding-box area (~0.09 km2) instead of a mapped polygon area, while validating its C-band phase-aliasing physics (CMP-01, CMP-04). | Full-text verification of Podolszki et al. (2022) directly confirms Step 3's CMP-03 warning: RAG retrieval captured Sections 2.1, 4.2, and 5 (~300 x 300 m, >2.8 cm limit, seasonal changes) but missed Section 3.1 ('Only 2 cm displacement was detected in the center of landslide area') and Section 4.6 ('landslide area of ~5 ha' = 0.05 km2). | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: On 13 March 2018, snowmelt (~80 cm), rainfall, and Una River flooding (+5 m) triggered a rotational/composite landslide spanning ~300 x 300 m (~5 ha mapped landslide body within a ~12.5 ha endangered zone), with ~61 m elevation drop (175 m crown to 114 m toe; 26 m geological column / ~30 m main scarp). SBAS-DInSAR across 150 Sentinel-1A/B scenes (Dec 2014–Jun 2020) detected only 2 cm LOS displacement in the landslide center because actual meter-scale collapse exceeded the 2.8 cm C-band half-wavelength limit, while ~10 households along Stari put Street were destroyed or heavily damaged.
   - *Comparability*: Primary peer-reviewed multi-sensor study of the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica directly reporting area (~300 x 300 m extent; ~5 ha active landslide body model), elevation drop (~61 m from 175 m to 114 m a.s.l.; ~60 m in conclusions), Sentinel-1A/B SBAS-DInSAR displacement (only 2 cm LOS detected at landslide center due to >2.8 cm C-band half-wavelength aliasing), and household damage (~10 households).
   - *DOI*: `10.3390/s22010177`
2. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Geologia Croatica | 2020)
   - *Finding*: Documents the 26 m head-scarp geological column exposed by the March 2018 Hrvatska Kostajnica landslide, identifying Upper Badenian to Lower Sarmatian marls and clayey limestones rich in high shrink-swell smectite clays that predisposed multiple weak sliding surfaces.
   - *Comparability*: metric definition, sensor/methodology; Investigates the exact 13 March 2018 Kubarnovo brdo landslide main scarp in Hrvatska Kostajnica (26 m geological column), focusing on stratigraphy and clay mineralogy rather than DInSAR or household counts.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Klizište u Hrvatskoj Kostajnici (Landslide in Hrvatska Kostajnica — Rapid Field & UAV Survey Report)](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2018)
   - *Finding*: HGI-CGS emergency teams deployed with DUZS on 14 March 2018 to map the catastrophic Stari put landslide triggered by rapid snowmelt and precipitation, acquiring 5 cm UAV orthophotos and delineating the active slide and endangered residential zone.
   - *Comparability*: sensor/methodology; Official national geological survey rapid response report for the 13 March 2018 Stari put / Kubarnovo brdo landslide in Hrvatska Kostajnica; covers emergency field and UAV photogrammetric mapping rather than Sentinel-1 DInSAR.
4. **[Sentinel-1 InSAR Processing & C-Band Wavelength Specifications](https://hyp3-docs.asf.alaska.edu/sentinel1/)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | NASA Earthdata / Alaska Satellite Facility (ASF DAAC) | 2024)
   - *Finding*: Sentinel-1 C-band SAR operates at lambda = 5.546 cm, so one 2-pi interferometric phase cycle equals lambda/2 = 2.773 cm (~2.8 cm) of LOS displacement; rapid meter-scale surface failures exceed the maximum detectable phase gradient and cause interferometric decorrelation.
   - *Comparability*: spatial extent, no direct answer; Space-agency technical documentation on Sentinel-1 C-band SAR interferometry (center frequency 5.405 GHz, wavelength 5.546 cm, half-wavelength fringe ambiguity 2.773 cm); corroborates physical DInSAR aliasing limit without site-specific Croatia metrics.
5. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Sentinel-1 DInSAR LOS time series effectively resolve millimeter-to-centimeter slow slope creep over coherent scatterers, whereas rapid episodic displacements induce phase aliasing and temporal decorrelation.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 DInSAR landslide study in Alpine terrain; provides independent preprint corroboration of C-band LOS time-series capabilities and coherence constraints.
6. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR cannot unwrap rapid decimeter-to-meter landslide collapse exceeding the ~2.8 cm half-wavelength gradient between acquisitions, though post- or pre-event peripheral motions remain detectable.
   - *Comparability*: spatial extent, temporal span, no direct answer; Analogous Central European rotational landslide evaluated with Sentinel-1 C-band DInSAR; confirms phase decorrelation during rapid main-body collapse.
   - *DOI*: `10.3390/rs11222670`
7. **[Psychosocial First Aid & Emergency Response to the March 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Croatian Red Cross / EU Civil Protection PFA-CE Consortium | 2018)
   - *Finding*: Confirms emergency evacuation and shelter support for displaced families in Hrvatska Kostajnica after the 13 March 2018 landslide destroyed and severely damaged multiple residential homes without loss of life.
   - *Comparability*: metric definition, sensor/methodology; Disaster-response consortium documentation of the 13 March 2018 Hrvatska Kostajnica landslide humanitarian impact and household evacuations; does not report remote-sensing elevation or DInSAR metrics.
8. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH (Catastrophic Landslide in Croatia, Landslides Activated in BiH)](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica destroyed or heavily damaged roughly a dozen residential structures (~7–12 houses/outbuildings) amid rapid snowmelt and high Una River levels, with all residents escaping alive.
   - *Comparability*: metric definition, sensor/methodology; Contemporaneous 14 March 2018 news report on the Hrvatska Kostajnica landslide; directly corroborates destroyed/damaged house count and snowmelt/Una flood triggers.
9. **[Klizište u Hrvatskoj Kostajnici uništilo desetak kuća, premijer obećao pomoć (Landslide in Hrvatska Kostajnica Destroyed About Ten Houses)](https://www.radio-banovina.hr/kliziste-u-hrvatskoj-kostajnici-unistilo-desetak-kuca-premijer-obecao-pomoc/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Radio Banovina | 2018)
   - *Finding*: Documents on-site civil protection and Prime Ministerial inspection on 13 March 2018 confirming approximately ten houses ('desetak kuća') destroyed or heavily damaged along Stari put in Hrvatska Kostajnica.
   - *Comparability*: metric definition, sensor/methodology; Regional news dispatch from the disaster site on 13 March 2018 directly reporting the household destruction count ('desetak kuća' = ~10 houses).

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide March 2018 Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" March 2018 landslide area elevation households destroyed Copernicus EMS OR Croatian Geological Survey`
- `"Kubarnovo brdo" OR "Hrvatska Kostajnica" landslide 13 March 2018 houses destroyed Reuters OR BBC OR ReliefWeb OR IFRC`
- `"Hrvatska Kostajnica" landslide March 2018 "ha" OR "m2" OR "houses" Bernat Gazibara OR Krkac OR Pollak OR Kurecic`
- `site:hgi-cgs.hr "Hrvatska Kostajnica" kliziste OR landslide`
- `site:sentiwiki.copernicus.eu OR site:sentinel.esa.int Sentinel-1 interferometry wavelength C-band 5.546`
- `"Hrvatska Kostajnica" landslide March 2018 site:bbc.com OR site:theguardian.com OR site:dw.com OR site:balkans.aljazeera.net OR site:total-croatia-news.com`
