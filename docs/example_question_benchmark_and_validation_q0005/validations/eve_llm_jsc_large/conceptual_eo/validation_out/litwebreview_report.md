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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 4 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, temporal span, sensor/methodology, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External verification across peer-reviewed literature (Sensors DOI 10.3390/s22010177), Croatian Geological Survey (HGI-CGS) records, civil protection bulletins, SAR interferometry preprints, and contemporaneous news strongly corroborates all four quantitative claims (~5 ha area, ~61 m elevation drop, ~2 cm DInSAR LOS displacement limited by the 2.8 cm C-band half-wavelength, and ~10 destroyed/heavily damaged households). Only a minor bibliographic author-surname substitution ('Kovačević et al.' for 'Podolszki et al.') was noted on the otherwise exact DOI and title.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `total_landslide_area_ha` | 5 | 5 to 9 | ha | consistent | Direct Comparable Answer; Exact match: Podolszki et al. (2022) reports ~5 ha main landslide area within ~300 x 300 m (~9 ha) axial dimensions and a ~12.5 ha wider endangered zone. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact match: Crown at 175 m a.s.l. and toe at 114 m a.s.l. yield a 61 m elevation drop (~60 m rounded in text), with main scarp height reaching nearly 30 m. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_los_displacement_cm` | 2 | 1.5 to 2.8 | cm | consistent | Direct Comparable Answer; Exact match: SBAS-DInSAR over 150 Sentinel-1A/B scenes (1 Dec 2014 - 13 Jun 2020) captured only ~2 cm LOS displacement in the slide center while missing the multi-meter collapse (>2.8 cm half-wavelength limit). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `destroyed_or_heavily_damaged_households` | 10 | 6 to 12 | households | consistent | Direct Comparable Answer; Exact match: Podolszki et al. (2022) reports ~10 households destroyed/heavily damaged (Stari put houses 11-19 removed, 7 and 9 damaged, 1, 3, and 5 endangered); contemporaneous news reports cite 6-12 affected homes. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-01, PHY-04 | Sentinel-1A/B operational window (Dec 2014 - Jun 2020) and C-band half-wavelength fringe cycle (~2.8 cm) physically explain why rapid multi-meter slip aliases in DInSAR. | Podolszki et al. (2022), Fárová et al. (2019), and arXiv:2504.12306v1 confirm that Sentinel-1 C-band DInSAR only resolves centimeter-scale (~2 cm) pre-/post-failure creep and cannot unwrap abrupt multi-meter slope collapse. | confirms |
| `compatibility` | CMP-01, CMP-04 | Irregular ~5 ha landslide polygon fits inside ~300 x 300 m (~9 ha) axial bounds, and multi-level UAV/LiDAR/orthophoto data are required alongside Sentinel-1 DInSAR. | Croatian Geological Survey (HGI-CGS) and Podolszki et al. (2022) explicitly distinguish the ~5 ha main sliding body, ~300 x 300 m planimetric dimensions, and ~12.5 ha wider endangered zone mapped via UAV, LiDAR, and historical orthophotos. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: Documents the 13 March 2018 Kubarnovo brdo landslide covering ~300 x 300 m (~5 ha main landslide body; ~12.5 ha wider endangered zone), crown at 175 m a.s.l. and toe at 114 m a.s.l. (~60-61 m drop, ~30 m main scarp), 150 Sentinel-1A/B DInSAR scenes (Dec 2014 - Jun 2020) capturing only ~2 cm LOS pre-/post-failure shifts because abrupt multi-meter failure exceeded the 2.8 cm half-wavelength ambiguity limit, and ~10 households destroyed or heavily damaged on Stari put Street (houses 11-19 removed, 7 and 9 damaged, 1, 3, and 5 endangered).
   - *Comparability*: Primary peer-reviewed multi-sensor case study (Podolszki, Kosović, Novosel, & Kurečić, 2022; online Dec 2021) directly measuring the 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo) landslide area, elevation drop, Sentinel-1A/B DInSAR displacement, and Stari put household damage.
   - *DOI*: `10.3390/s22010177`
2. **[Istraživanje klizišta Hrvatska Kostajnica višerazinskim metodama (Croatian Geological Survey Case Documentation)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Direct Comparable Answer | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2022)
   - *Finding*: Confirms emergency field and UAV deployment on 14 March 2018 after ~80 cm rapid snowmelt and high Una River levels triggered the ~300 x 300 m rotational/composite slide (~60 m relief, ~30 m scarp) that destroyed and damaged homes on Stari put Street.
   - *Comparability*: Official national geological survey documentation covering the same 13 March 2018 Kubarnovo brdo / Stari put landslide, multi-level UAV/LiDAR/DInSAR/ERT campaign, and residential damage.
3. **[Klizišta — smjernice za smanjenje rizika od katastrofa (Landslide Hazard Guidance)](https://civilna-zastita.gov.hr/UserDocsImages/CIVILNA%20ZA%C5%A0TITA/PDF_ZA%20WEB/Klizi%C5%A1ta_letak%20A4%20-%20web.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Directorate of Civil Protection, Ministry of the Interior of Croatia (MUP RH) | 2020)
   - *Finding*: Documents hydro-meteorological landslide activation mechanisms (rapid snowmelt + intense rainfall saturation) and civil protection evacuation protocols in Croatia.
   - *Comparability*: metric definition, no direct answer; National civil protection hazard bulletin referencing Croatian snowmelt/rainfall landslide emergencies without reporting Sentinel-1 DInSAR interferometric metrics.
4. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports the sudden 13 March 2018 Hrvatska Kostajnica landslide destroying and severely damaging roughly half a dozen to a dozen homes on the hillside above the flooded Una River with zero fatalities due to rapid evacuation.
   - *Comparability*: temporal span, sensor/methodology; Contemporaneous 14 March 2018 on-site journalism reporting immediate household destruction and flood/snowmelt triggers prior to geodetic and Sentinel-1 DInSAR campaigns.
5. **[Rockfall and Slope Instability Remediation — Hrvatska Kostajnica (March 2018)](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Geotech Ltd. Geotechnical Engineering | 2018)
   - *Finding*: Corroborates March 2018 slope saturation, rapid snowmelt, and residential hazard mitigation in Hrvatska Kostajnica.
   - *Comparability*: spatial extent, metric definition; Geotechnical engineering assessment of concurrent March 2018 Hrvatska Kostajnica slope failures and rockfalls triggered by the same snowmelt and rainfall episode.
6. **[Psychological First Aid in the Hrvatska Kostajnica Landslide Emergency (March 2018)](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | PFA-CE / Croatian Red Cross Disaster Response Consortium | 2018)
   - *Finding*: Documents emergency evacuation and rehousing of displaced families from destroyed and endangered Stari put households in Hrvatska Kostajnica.
   - *Comparability*: metric definition, no direct answer; Humanitarian response documentation confirming household displacement on 13 March 2018 without geodetic or SAR measurements.
7. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR cannot resolve sudden meter-scale landslide collapse due to interferometric decorrelation and phase aliasing beyond lambda/2 (~2.8 cm), while capturing centimeter-scale pre-/post-event creep.
   - *Comparability*: spatial extent, no direct answer; Different Central European landslide site; provides direct methodological corroboration of Sentinel-1 C-band DInSAR phase-gradient limits during rapid meter-scale failure.
   - *DOI*: `10.3390/rs11222670`
8. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Shows Sentinel-1 DInSAR LOS time series reliably track slow millimeter-to-centimeter slope creep over coherent scatterers but lose phase continuity across rapid surface rupture.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 DInSAR landslide study in Italy; contextualizes LOS sensitivity and coherence constraints.
9. **[A Probabilistic-Cost Algorithm for Large-Scale 2D Phase Unwrapping](https://arxiv.org/abs/2609.36267v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2026)
   - *Finding*: Confirms 2D phase unwrapping breaks down when spatial deformation gradients exceed the interferometric Nyquist fringe threshold.
   - *Comparability*: spatial extent, no direct answer; Algorithmic InSAR phase-unwrapping preprint providing theoretical support for 2*pi phase ambiguity constraints.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Multi-Level Sensing Technologies in Landslide Research Hrvatska Kostajnica`
- `landslide Sentinel-1 C-band DInSAR phase unwrapping rapid displacement`
- `"Hrvatska Kostajnica" "2018" landslide "175" OR "114" OR "5 ha" OR "12.5 ha" OR "DInSAR" "10.3390/s22010177"`
- `"Hrvatska Kostajnica" March 2018 landslide houses destroyed damaged Una River snowmelt news OR report`
- `"Hrvatska Kostajnica" landslide 2018 Croatian Geological Survey OR Copernicus EMS OR European Commission OR ReliefWeb`
- `"Multi-Level Sensing Technologies in Landslide Research" "5 ha" "12.5"`
- `"Multi-Level Sensing Technologies in Landslide Research" "2 cm" "150" "DInSAR"`
- `"Multi-Level Sensing Technologies in Landslide Research" "7 and 9" "1, 3" "Stari put"`
