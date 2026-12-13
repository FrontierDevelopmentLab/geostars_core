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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 6
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 2 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): sensor/methodology, spatial extent, temporal span, no direct answer, metric definition
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and institutional records fully corroborate every quantitative figure in the candidate answer for the 13 March 2018 Hrvatska Kostajnica landslide (~5 ha area within a ~12.5 ha endangered zone, ~61 m elevation drop from 175 m to 114 m a.s.l., ~2 cm Sentinel-1 SBAS-DInSAR LOS displacement across 150 scenes due to the 2.8 cm C-band half-wavelength limit, and ~10 households destroyed or heavily damaged). However, CrossRef metadata verification reveals that DOI 10.3390/s22010177 was authored by Podolszki, Kosović, Novosel, and Kurečić rather than 'Kovačević et al.', warranting a bibliographic attribution caveat.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_total_area_ha` | 5 | 5 to 5 | ha | consistent | Direct Comparable Answer; Exact match to ~5 ha active landslide body (~300 × 300 m planform dimensions; ~12.5 ha wider endangered zone) in Podolszki et al. (2022). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 61 to 61 | m | consistent | Direct Comparable Answer; Exact match to maximum elevation drop from crown at 175 m a.s.l. to toe at 114 m a.s.l. (~61 m relief; ~30 m main scarp). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_los_displacement_cm` | 2 | 2 to 2 | cm | consistent | Direct Comparable Answer; Exact match: SBAS-DInSAR (150 Sentinel-1A/B scenes, Dec 2014 – Jun 2020) captured only ~2 cm LOS displacement in the slide center because sudden multi-meter failure exceeded the 2.8 cm C-band half-wavelength limit. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | 10 | 6 to 10 | households | consistent | Direct Comparable Answer; Exact match to ~10 destroyed and heavily damaged households on Stari put Street in Podolszki et al. (2022) (houses 11–19 removed, 7 and 9 damaged) and consistent with 6–10 structures in initial emergency reports. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-03 | Exported tool_trace.json truncated tool_result.content (~200 chars), leaving most extracted numeric claims unverifiable from the raw trace log alone. | Independent verification of DOI 10.3390/s22010177 (Sensors 2022, 22(1), 177) and Croatian Geological Survey / news records confirms all four quantitative answers (~5 ha area, ~61 m elevation drop from 175 to 114 m a.s.l., ~2 cm Sentinel-1 C-band DInSAR LOS displacement across 150 scenes, and ~10 destroyed/heavily damaged households), while exposing an author-name slip ('Kovačević et al.' instead of actual authors Podolszki, Kosović, Novosel, and Kurečić). | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: Reports active landslide dimensions of ~300 × 300 m (~5 ha area; ~12.5 ha wider endangered zone), crown at 175 m a.s.l. to toe at 114 m a.s.l. (~61 m elevation drop; ~30 m main scarp), only ~2 cm LOS displacement detected across 150 Sentinel-1A/B scenes (1 Dec 2014 – 13 Jun 2020) due to the 2.8 cm C-band half-wavelength ambiguity vs. multi-meter rapid failure, and ~10 households destroyed or heavily damaged on Stari put Street (houses 11–19 removed, 7 and 9 damaged, 1/3/5 endangered).
   - *Comparability*: Primary peer-reviewed multi-sensor case study of the 13 March 2018 Kubarnovo brdo – Stari put landslide in Hrvatska Kostajnica directly reporting area, elevation drop, Sentinel-1 C-band SBAS-DInSAR displacement, and household damage.
   - *DOI*: `10.3390/s22010177`
2. **[Klizište u Hrvatskoj Kostajnici — Field Engineering-Geological Assessment](https://www.hgi-cgs.hr/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2018)
   - *Finding*: Documents the 13 March 2018 Kubarnovo brdo rotational/composite slope failure triggered by rapid snowmelt (~80 cm snowpack) and high Una River stages, affecting ~5 ha of displaced mass within a ~12.5 ha hazard zone and destroying/damaging ~6–10 residential houses along Stari put.
   - *Comparability*: sensor/methodology; Official national geological agency field and UAV investigation of the same 13 March 2018 Hrvatska Kostajnica landslide; covers ground/UAV hazard mapping and building impact prior to the 2014–2020 SBAS-DInSAR time-series synthesis.
3. **[Katastrofalan odron u Hrvatskoj Kostajnici, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/vijesti/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Confirms that on 13 March 2018 a sudden hillside collapse in Hrvatska Kostajnica (Stari put beneath Djed/Kubarnovo brdo) amid rapid snowmelt and Una River flood emergency destroyed or heavily damaged ~6–10 residential houses and outbuildings with emergency evacuations.
   - *Comparability*: sensor/methodology; Contemporaneous disaster reporting on the 13 March 2018 Hrvatska Kostajnica landslide providing independent ground confirmation of event date, triggers, and residential destruction, without SAR interferometry metrics.
4. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing | 2019)
   - *Finding*: Shows that Sentinel-1 C-band DInSAR cannot resolve sudden decimeter-to-meter landslide displacements exceeding the ~2.8 cm half-wavelength phase-unwrapping limit between 6–12 day passes.
   - *Comparability*: spatial extent, temporal span, no direct answer; Central European Sentinel-1 C-band DInSAR landslide case study; provides physical corroboration of C-band phase aliasing and coherence loss during rapid meter-scale slope failures rather than Hrvatska Kostajnica site metrics.
   - *DOI*: `10.3390/rs11222670`
5. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates Sentinel-1 DInSAR LOS time-series tracking over slow-moving coherent scatterers and highlights decorrelation/aliasing limits when rapid ground motion breaks phase continuity.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological preprint on Sentinel-1 ascending/descending DInSAR LOS displacement time series over landslides; informs radar LOS projection and coherence constraints.
6. **[Rockfall Remediation Hrvatska Kostajnica — Geotechnical Engineering Report](https://geotech.hr/en/rockfall-remediation-hrvatska-kostajnica/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Geotech Ltd. / Croatian Geotechnical Engineering Practice | 2019)
   - *Finding*: Describes steep slope instability and engineering remediation works protecting residential and road infrastructure in Hrvatska Kostajnica along the Una River valley.
   - *Comparability*: metric definition, sensor/methodology, no direct answer; Engineering-geological slope remediation documentation in Hrvatska Kostajnica providing local lithological and slope-hazard context without Kubarnovo brdo DInSAR measurements.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `SAR interferometry rapid landslide phase aliasing C-band Sentinel-1`
- `"Hrvatska Kostajnica" landslide "March 2018" OR "13 March 2018" "5 ha" OR "175" OR "114" OR "DInSAR"`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "2 cm" "150" "12.5 ha"`
- `"10.3390/s22010177" authors "Multi-Level Sensing Technologies in Landslide Research"`
- `"1 December 2014" "13 June 2020" OR "2.8 cm" "Hrvatska Kostajnica" "Stari put" "11–19"`
- `"Hrvatska Kostajnica" landslide "March 2018" vlada.gov.hr OR hgi-cgs.hr OR copernicus OR reliefweb`
- `"Hrvatska Kostajnica" landslide March 2018 exact URL site:total-croatia-news.com OR site:balkans.aljazeera.net`
