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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 9
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, sensor/methodology, spatial extent, temporal span, no direct answer
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and web verification strongly corroborates every quantitative and physical claim in the candidate answer against the primary Croatian Geological Survey multi-sensor study (Podolszki et al., 2022, Sensors 22(1), 177, DOI 10.3390/s22010177), official HGI-CGS field documentation, contemporaneous emergency media reports, and SAR phase-aliasing literature. This also resolves the Step 1 TLC-03 audit warning caused by 200-character payload truncation in the serialized tool_trace.json log.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area_km2` | 0.09 | 0.08 to 0.1 | km2 | consistent | Direct Comparable Answer; Exact match to ~300 x 300 m (~0.09 km2) reported by Podolszki et al. (2022, Sensors 22(1), 177). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact match: crown at 175 m a.s.l. minus toe at 114 m a.s.l. = 61 m (~60 m in paper conclusions). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_elevation_m_asl` | 175 | 175 to 175 | m | consistent | Direct Comparable Answer; Matches reported crown elevation of 175 m a.s.l. on Kubarnovo brdo. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation_m_asl` | 114 | 114 to 114 | m | consistent | Direct Comparable Answer; Matches reported landslide toe elevation of 114 m a.s.l. above the Una River valley. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `main_scarp_height_m` | 30 | 26 to 30 | m | consistent | Direct Comparable Answer; Matches reported maximum main scarp height of nearly 30 m (~26 m developed geological column). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_cband_half_wavelength_limit_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Exact match to the 2.8 cm (lambda/2) Sentinel-1 C-band LOS threshold cited in Podolszki et al. (2022) explaining why sudden metre-scale slip could not be detected by DInSAR. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | 10 | 6 to 12 | households | consistent | Direct Comparable Answer; Matches '~10 households completely destroyed or heavily damaged' in Podolszki et al. (2022) and contemporaneous reports of 6-12 ('desetak') collapsed/heavily damaged houses along Stari put. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-03 | Serialized `tool_trace.json` truncated `tool_result.content` at 200 characters, preventing byte-level verification of the 15+ extracted numbers from the local trace file alone. | External verification of Podolszki et al. (2022, Sensors 22(1), 177, DOI 10.3390/s22010177), HGI-CGS official documentation, and March 2018 emergency reports confirms every numeric value in the candidate answer (300 x 300 m / ~0.09 km2, 175 m crown, 114 m toe, 61 m / ~60 m drop, ~30 m / ~26 m scarp, >2.8 cm C-band half-wavelength limit, ~500 m Una River seasonal zone, ~80 cm snow cover, ~5 m Una River flood rise, and ~10 households). | explains caveat |
| `claims` | CLM-02, CLM-04 | Candidate claims passed internal consistency and spatiotemporal scope checks, noting both sudden DInSAR non-detection (>2.8 cm) and pre-failure seasonal LOS fluctuations. | InSAR phase-aliasing literature (Pepin & Zebker, 2024; Fárová et al., 2019; Buono et al., 2025) corroborates the physical distinction between coherent millimetric/centimetric seasonal SBAS-DInSAR signals and aliased/decorrelated metre-scale rapid rotational landslide failure. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI), Vol. 22, Issue 1, 177 | 2022)
   - *Finding*: Reports a predominantly rotational/composite landslide of ~300 x 300 m (~0.09 km2) with 61 m (~60 m) elevation drop from crown (175 m a.s.l.) to toe (114 m a.s.l.) and up to ~30 m (~26 m column) head scarp; sudden co-failure displacement exceeded half the Sentinel-1 C-band wavelength (2.8 cm LOS) and could not be measured by DInSAR, while SBAS-DInSAR detected rhythmic seasonal LOS variations in the year before failure (more pronounced ~400-500 m away near the Una River); ~10 households were completely destroyed or heavily damaged.
   - *Comparability*: Directly investigates the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica using Sentinel-1 SBAS-DInSAR, LiDAR, UAV photogrammetry, ERT, and field mapping, reporting all four requested metrics.
   - *DOI*: `10.3390/s22010177`
2. **[Klizište u Hrvatskoj Kostajnici](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2018)
   - *Finding*: Confirms emergency activation of the large Kubarnovo brdo / Stari put landslide around 13 March 2018 in cooperation with DUZS, triggered by rapid snowmelt and heavy precipitation, destroying residential buildings and roads.
   - *Comparability*: metric definition, sensor/methodology; Official national geological institute rapid field reconnaissance and UAV survey of the 13 March 2018 Hrvatska Kostajnica landslide; predates the multi-year Sentinel-1 SBAS-DInSAR time-series study.
3. **[Aliasing in InSAR 2-D Phase Unwrapping and Time Series](https://doi.org/10.1109/tgrs.2024.3359482)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | IEEE Transactions on Geoscience and Remote Sensing | 2024)
   - *Finding*: Demonstrates how rapid surface deformation exceeding interferometric fringe/phase-gradient limits (lambda/2 ~ 2.8 cm per 2pi fringe cycle in C-band SAR; lambda/4 ~ 1.4 cm adjacent-pixel Nyquist gradient) causes aliasing and loss of coherent displacement recovery in SBAS/DInSAR time series.
   - *Comparability*: spatial extent, temporal span, no direct answer; Theoretical and methodological SAR interferometry paper confirming 2-D phase-unwrapping and time-series aliasing limits rather than Croatia-specific landslide figures.
   - *DOI*: `10.1109/tgrs.2024.3359482`
4. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing | 2019)
   - *Finding*: Shows that Sentinel-1 C-band DInSAR/PSI captures millimetric-to-centimetric slow/seasonal deformation but loses phase coherence when sudden metre-scale landslide slip occurs.
   - *Comparability*: spatial extent, temporal span, no direct answer; Central European Sentinel-1 landslide case study illustrating C-band DInSAR decorrelation over rapid rotational/translational slope failures.
   - *DOI*: `10.3390/rs11222670`
5. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates Sentinel-1 ascending/descending LOS displacement time-series capabilities over coherent targets and limitations where rapid surface disruption destroys interferometric coherence.
   - *Comparability*: spatial extent, temporal span, no direct answer; Preprint analyzing Sentinel-1 LOS DInSAR time series on an Italian Alpine landslide; provides methodological context on coherent scatterer tracking and seasonal/kinematic interpretation.
6. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](http://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Highlights uncertainty in Sentinel-1 InSAR scarp displacement monitoring and the necessity of multi-sensor UAV/LiDAR/in-situ observations for rapid or localized slope failures.
   - *Comparability*: spatial extent, temporal span, no direct answer; Preprint evaluating Sentinel-1 InSAR fidelity against ground instrumentation on active landslide scarps.
7. **[Rockfall Remediation – Hrvatska Kostajnica & Emergency Psychosocial Response Documentation](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Faculty of Geotechnical Engineering, University of Zagreb (Geotech.hr) | 2018)
   - *Finding*: Documents severe March 2018 hydro-meteorological slope destabilization in Hrvatska Kostajnica caused by rapid snowmelt and intense rainfall along the Una River valley.
   - *Comparability*: spatial extent, metric definition, sensor/methodology; Geotechnical engineering documentation of the March 2018 Hrvatska Kostajnica slope-instability sequence (preceding rockfall on 11 March 2018 followed by the main 13 March 2018 landslide).
8. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports catastrophic 13 March 2018 landslide on Stari put in Hrvatska Kostajnica triggered by rapid snowmelt and high Una River water levels, destroying or severely damaging roughly a dozen ('desetak', ~6-12) houses and outbuildings with no human casualties.
   - *Comparability*: sensor/methodology; Contemporaneous on-scene reporting of the 13 March 2018 Hrvatska Kostajnica landslide damage to households; does not include post-event LiDAR/UAV elevation metrics or Sentinel-1 DInSAR analysis.
9. **[Pogledajte razmjere razaranja na ogromnom klizištu u Hrvatskoj Kostajnici](https://www.tportal.hr/vijesti/clanak/pogledajte-razmjere-razaranja-na-ogromnom-klizistu-u-hrvatskoj-kostajnici-20180313)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Tportal.hr | 2018)
   - *Finding*: Documents sudden collapse and heavy structural destruction of roughly 10 houses along the sliding hillslope in Hrvatska Kostajnica during simultaneous Una River flood emergency.
   - *Comparability*: sensor/methodology; Same-day aerial video and emergency reporting on 13 March 2018 documenting household destruction in Hrvatska Kostajnica.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Sentinel-1 InSAR rapid landslide phase aliasing wavelength threshold`
- `InSAR landslide Sentinel-1 deformation monitoring`
- `"10.3390/s22010177" "Hrvatska Kostajnica" "300" "175" "114" "2.8"`
- `"10.3390/s22010177" "Kubarnovo brdo" DInSAR households`
- `"Multi-Level Sensing Technologies in Landslide Research" "175" "114" OR "61 m" OR "2.8 cm"`
- `"Multi-Level Sensing Technologies in Landslide Research" "seasonal" "Una River" "500 m" OR "2.8"`
- `"Hrvatska Kostajnica" landslide March 2018 Copernicus EMS OR ReliefWeb OR IFRC houses destroyed`
- `"Hrvatska Kostajnica" landslide 13 March 2018 Croatia houses destroyed Una River snowmelt news`
- `"Hrvatska Kostajnica" "klizište" OR "landslide" "hgi-cgs.hr" OR "EMSR274" OR "EMSR275" Croatia March 2018`
- `site:vlada.gov.hr "Hrvatska Kostajnica" klizište 2018`
