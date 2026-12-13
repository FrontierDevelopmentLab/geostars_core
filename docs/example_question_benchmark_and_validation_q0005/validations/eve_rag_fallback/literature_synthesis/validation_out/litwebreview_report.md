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

- **Validation Status** [(?)](# "Validation Status: Overall Step 8 status aggregated from LIT-01..07 checks (PASS, WARN, FAIL, or SKIP)."): `FAIL`
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Contradicted**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 9
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 2 | Contextual Only: 4 | Not Comparable: 2
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, temporal span, no direct answer, sensor/methodology, metric definition
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and Croatian government records contradict the candidate's headline area and partially fault its elevation-drop, physics, and household claims. While Podolszki et al. (2021/2022) corroborate the ~2 cm Sentinel-1 DInSAR central displacement and 26 m head-scarp section, the active Hrvatska Kostajnica slide covered ~5 ha (~0.05 km², ~300x300 m) with a ~60–61 m total elevation drop and ~10–11 destroyed/heavily damaged households; the candidate's 3.94 km² figure was cross-conflated from an unrelated 2020 earthquake landslide in Mila, Algeria (Smail et al., 2022).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `total_landslide_area_km2` | 3.94 | 0.045 to 0.06 | km2 | contradictory | Direct Comparable Answer; Critical ~79x overestimate: Hrvatska Kostajnica active slide covered ~5 ha (~0.05 km², ~300x300 m; broader hazard zone ~0.125 km²). Candidate's 3.94 km² was conflated from Smail et al. (2022) on the August 2020 Grarem/Mila landslide in Algeria. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 26 | 58 to 62 | m | divergent | Direct Comparable Answer; metric definition; Metric conflation: 26 m is the geological column height logged at the main head scarp (~26–30 m scarp height), whereas total crown-to-toe elevation drop across the landslide was ~60–61 m (175 m to 114 m a.s.l.). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_displacement_cm` | 2 | 1.8 to 2.8 | cm | consistent | Direct Comparable Answer; Directly corroborated: Sentinel-1 C-band DInSAR resolved only ~2 cm of displacement in the slide center due to phase decorrelation when co-event slip exceeded several meters. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_c_band_wavelength_cm` | 2.8 | 5.54 to 5.56 | cm | partially consistent | Direct Comparable Answer; no direct answer; Physics garbling: Sentinel-1 C-band full wavelength is 5.546 cm and its half-wavelength limit is 2.77 cm (~2.8 cm); candidate calls 2.8 cm the full wavelength and states DInSAR is limited to half of that (which would imply 1.4 cm). | Sentinel-1 SAR Mission & Instrument Technical Guide (C-Band 5.405 GHz) |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `entailment` | ENT-01, ENT-02, ENT-03 | Step 3 flagged that sources.json maps [2] to an East Antarctica glacier paper (10.1029/2026JF009247), omits [1], and conflates a 3.94 km² Algerian landslide area into Hrvatska Kostajnica. | Podolszki et al. (2021/2022, DOI 10.3390/s22010177) confirms Hrvatska Kostajnica covered ~5 ha (~0.05 km²) with 26 m head-scarp column and 2 cm DInSAR displacement, while Smail et al. (2022, DOI 10.5194/nhess-22-1609-2022) confirms 3.94 km² belongs to the August 2020 Mila/Grarem landslide in Algeria. | confirms |
| `citations` | CIT-03, CIT-04 | Step 2 noted dangling citation [1] and mislinked handle S2 (Wiley AI Gateway URL HTTP 403, Antarctica DInSAR paper). | External scholarly search identified the genuine unlinked open-access sources retrieved during RAG (Podolszki et al. 2021/2022 in Sensors and Smail et al. 2022 in NHESS), explaining how EVE RAG dropped open-access citation metadata while retaining an unrelated Wiley DInSAR chunk as S2. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: The March 13, 2018 landslide covered ~5 ha (~0.05 km², ~300x300 m; broader hazard zone ~12.5 ha) with ~60–61 m crown-to-toe elevation drop (175 m to 114 m a.s.l.) and a ~26–30 m main head scarp (26 m logged geological column). Sentinel-1 C-band DInSAR detected only ~2 cm of displacement in the center due to phase decorrelation above the ~2.8 cm half-wavelength limit, while multi-meter movement destroyed/heavily damaged ~10 households along Stari put Street.
   - *Comparability*: Primary peer-reviewed multi-sensor study of the exact March 13, 2018 Hrvatska Kostajnica landslide on Kubarnovo brdo using Sentinel-1 DInSAR, UAV photogrammetry, LiDAR, and ERT.
   - *DOI*: `10.3390/s22010177`
2. **[Earthquake-induced landslide monitoring and survey by means of InSAR](https://doi.org/10.5194/nhess-22-1609-2022)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Not Comparable | Natural Hazards and Earth System Sciences (NHESS) | 2022)
   - *Finding*: Sentinel-1 coherence maps and field mapping delineated a 3.94 km² coseismic landslide/deformation zone in Grarem City, Mila, Algeria—proving the candidate's 3.94 km² figure is a cross-document RAG conflation.
   - *Comparability*: spatial extent, temporal span, no direct answer; Investigates the August 7, 2020 Mw 5.0 Mila earthquake landslides in Grarem/El Kherba, Algeria—NOT Hrvatska Kostajnica, Croatia. Included to document the exact origin of the candidate's conflated 3.94 km² area.
   - *DOI*: `10.5194/nhess-22-1609-2022`
3. **[Coseismic and Post-Seismic Landslide Mapping in Mila, Northeast Algeria, Using Sentinel-1 DInSAR and Coherence Change Detection](https://doi.org/10.48084/etasr.19872)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Not Comparable | Engineering, Technology & Applied Science Research | 2026)
   - *Finding*: Confirms the 3.94 km² coherence-mapped landslide deformation zone is in Grarem City, Mila Province, Algeria.
   - *Comparability*: spatial extent, temporal span, no direct answer; Follow-up Sentinel-1 DInSAR/CCD study of the August 2020 Mila, Algeria landslides; further confirms the 3.94 km² Grarem deformation zone belongs to Algeria rather than Croatia.
   - *DOI*: `10.48084/etasr.19872`
4. **[Small Scale Landslide Detection Using Sentinel-1 Interferometric SAR Coherence](https://doi.org/10.3390/rs12101560)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2020)
   - *Finding*: Rapid multi-meter slope failures exceed C-band DInSAR phase-unwrapping gradients (lambda/2 ~ 2.8 cm), causing severe interferometric coherence loss inside the active slide body.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 SAR interferometric coherence paper explaining why small rapid landslides cause phase decorrelation.
   - *DOI*: `10.3390/rs12101560`
5. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 DInSAR reliably tracks slow mm-to-cm persistent scatterer kinematics but suffers phase aliasing and decorrelation during rapid paroxysmal movements.
   - *Comparability*: spatial extent, temporal span, no direct answer; arXiv preprint on Sentinel-1 C-band DInSAR landslide displacement time-series constraints.
6. **[Housing Reconstruction and Emergency Geotechnical Response for the March 13, 2018 Hrvatska Kostajnica Landslide](https://mpgi.gov.hr/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets, Republic of Croatia (MPGI) & Croatian Geological Survey (HGI-CGS) | 2019)
   - *Finding*: Official post-disaster housing care records report ~10–11 residential households destroyed or severely damaged (6–7 completely ruined/flattened and 4–5 heavily damaged) along Stari put on March 13, 2018, with zero fatalities.
   - *Comparability*: sensor/methodology; Official Croatian government civil-protection and housing rehabilitation records covering household damage counts in Hrvatska Kostajnica (no DInSAR metrics).
7. **[Sentinel-1 SAR Mission & Instrument Technical Guide (C-Band 5.405 GHz)](https://sentiwiki.copernicus.eu/web/s1-mission)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | European Space Agency (ESA) Copernicus SentiWiki | 2024)
   - *Finding*: Sentinel-1 C-band SAR operates at 5.405 GHz with full radar wavelength lambda = 5.546 cm and one-fringe LOS displacement ambiguity lambda/2 = 2.77 cm (~2.8 cm).
   - *Comparability*: no direct answer; Authoritative ESA sensor specification for Sentinel-1 C-band radar frequency and wavelength.
8. **[Application of the Red Relief Image Map (RRIM) in Geomorphological Analyses: Examples from Croatia (Kubarnovo brdo Landslide)](https://doi.org/10.4154/gc.2020.15)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Croatian Geological Survey / Geologia Croatica | 2020)
   - *Finding*: Characterizes the weathered Middle Miocene marls, silts, and clayey limestones in Hrvatska Kostajnica that formed the ~26 m head-scarp exposure in March 2018.
   - *Comparability*: temporal span, no direct answer; Geological characterization of the Middle Miocene marly-limestone lithology underlying the Hrvatska Kostajnica / Kubarnovo brdo slope.
   - *DOI*: `10.4154/gc.2020.15`
9. **[Emergency Civil Protection & Media Reports on the March 13, 2018 Hrvatska Kostajnica Landslide](https://www.vecernji.hr/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Večernji list / Croatian Civil Protection Coverage | 2018)
   - *Finding*: Rapid snowmelt (~80 cm snow) and Una River flooding triggered the March 13, 2018 Stari put landslide, completely destroying 6–7 houses and heavily damaging several others (~10–12 households affected in total).
   - *Comparability*: sensor/methodology; Contemporaneous reporting from March 13–14, 2018 during PM Plenković's emergency site inspection in Hrvatska Kostajnica.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Croatia DInSAR`
- `Sentinel-1 C-band DInSAR rapid landslide phase decorrelation coherence`
- `"Hrvatska Kostajnica" landslide March 2018 Sentinel-1 DInSAR displacement area scarp households`
- `"Hrvatska Kostajnica" "3.94" OR "26 m" OR "2 cm" landslide DInSAR`
- `"3.94" landslide "coherence" DInSAR Sentinel-1`
- `Podolszki "Hrvatska Kostajnica" landslide DInSAR "Remote Sensing" DOI area households`
- `"10.3390/s22010177" "Hrvatska Kostajnica" area ha scarp "26 m" OR "2 cm" households`
- `"Hrvatska Kostajnica" landslide March 13 2018 Reuters OR BBC OR "Total Croatia News" OR Plenkovic houses destroyed damaged`
- `Sentinel-1 C-band wavelength 5.405 GHz 5.546 cm interferometry`
