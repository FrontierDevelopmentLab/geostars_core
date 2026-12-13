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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, no direct answer, metric definition, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External peer-reviewed evidence from the Croatian Geological Survey (Podolszki et al., 2021, DOI: 10.3390/s22010177), European hazard literature (Mateos et al., 2020), and contemporaneous emergency reports strongly corroborates geostars_gee_analysis's GEE-derived landslide area (5.54 ha vs ~5 ha), elevation drop (62.35 m / 60.00 m vs ~61 m), and household impact (~9 / 8.8 vs ~10 destroyed or heavily damaged). Podolszki et al. (2021) also confirm geostars_gee_analysis's exact C-band 2.8 cm half-wavelength decorrelation diagnosis, while supplying the specific SLC DInSAR figure (~2 cm detected in the slide center) unavailable inside GEE's GRD-only catalog.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_total_area` | 5.54 | 4.5 to 5.5 | ha | consistent | Direct Comparable Answer; Candidate Sentinel-2 L2A disturbed hillslope body (5.54 ha, anchored by a 1.00 ha anniversary bare-soil main scarp) closely matches the ~5 ha active landslide area (~10.8% relative difference vs 5.0 ha) mapped by HGI-CGS UAV/LiDAR in Podolszki et al. (2021). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_glo30` | 62.35 | 60 to 61.5 | m | consistent | Direct Comparable Answer; Candidate GLO-30 crown-to-toe drop (62.35 m, from ~177.7 m to ~115.3 m) agrees within ~2.2% of the LiDAR-derived ~61 m height drop (from ~175 m crown to ~114 m toe) reported by Podolszki et al. (2021). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_srtm` | 60 | 60 to 61.5 | m | consistent | Direct Comparable Answer; Candidate 30 m SRTM crown-to-toe vertical relief (60.00 m) matches the published ~60–61 m landslide elevation drop. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `estimated_affected_households_ghsl` | 8.8 | 6 to 11 | households | consistent | Partially Comparable; sensor/methodology, metric definition; Candidate GHSL 10 m residential footprint estimate (8.8 house equivalents, rounded to ~9 households in prose) aligns closely with field-verified reports of ~10 destroyed or heavily damaged households (6 completely destroyed plus 4–5 heavily damaged), despite deriving exposure from satellite built-up surface rather than field structural inspection. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `citations` | CIT-01 | No DOIs, arXiv IDs, URLs, or author-year citations were included in geostars_gee_analysis's answer or sources.json. | Because geostars_gee_analysis operated purely as an empirical GEE pipeline without literature retrieval, it missed citing Podolszki et al. (2021, Sensors, DOI: 10.3390/s22010177), which reports the exact SLC DInSAR residual central displacement (~2 cm) that cannot be derived from GEE's GRD archive. | explains caveat |
| `entailment` | ENT-01, ENT-02 | Candidate transparently disclosed that GEE lacks Sentinel-1 SLC phase for DInSAR (reporting GRD |dVV| = 1.90–1.99 dB instead) and argued from radar physics that C-band (~2.8 cm/fringe) decorrelates over catastrophic multi-meter slip. | Podolszki et al. (2021) independently confirm the exact same physical mechanism—stating verbatim that Sentinel-1 C-band DInSAR cannot measure single-pass displacements exceeding its 2.8 cm half-wavelength and therefore captured only ~2 cm in the landslide center despite multi-meter real displacement. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: Documents an active landslide area of ~5 ha (~300 x 300 m; ~12.5 ha wider endangered zone), a crown-to-toe height drop of ~61 m (crown ~175 m to toe ~114 m a.s.l., ~26–30 m headscarp), ~10 destroyed or heavily damaged households, and only ~2 cm of Sentinel-1 C-band DInSAR displacement detected in the slide center because multi-meter movement exceeded the 2.8 cm half-wavelength phase ambiguity threshold.
   - *Comparability*: Primary peer-reviewed Croatian Geological Survey multi-sensor study of the March 13, 2018 Kubarnovo brdo–Stari put landslide in Hrvatska Kostajnica, directly reporting landslide area (~5 ha), crown-to-toe elevation drop (~61 m, 175 m to 114 m a.s.l.), Sentinel-1 C-band DInSAR detected displacement (~2 cm in slide center due to the 2.8 cm half-wavelength limit), and destroyed/heavily damaged households (~10).
   - *DOI*: `10.3390/s22010177`
2. **[Integration of landslide hazard into urban planning across Europe](https://doi.org/10.1016/j.landurbplan.2019.103740)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Landscape and Urban Planning | 2020)
   - *Finding*: Highlights the March 2018 Hrvatska Kostajnica slope failure as a benchmark European case where rapid snowmelt and river flooding triggered residential destruction (~10 homes impacted) in an unzoned hillside settlement.
   - *Comparability*: spatial extent, no direct answer; Pan-European geological survey synthesis co-authored by HGI-CGS researcher L. Podolszki contextualizing the March 2018 Hrvatska Kostajnica residential landslide disaster within European urban planning frameworks without tabulating all four target site metrics.
   - *DOI*: `10.1016/j.landurbplan.2019.103740`
3. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2020)
   - *Finding*: Shows that Hrvatska Kostajnica hillslopes comprise Middle Miocene clay-rich marls and silty limestones susceptible to weathering and pore-pressure-induced rotational sliding.
   - *Comparability*: metric definition, no direct answer; Characterizes the local Middle Miocene marl and carbonate lithostratigraphy around Hrvatska Kostajnica that governs slope instability rather than post-event 2018 landslide geometry.
   - *DOI*: `10.4154/gc.2020.15`
4. **[Croatian Geological Survey (HGI-CGS) Engineering-Geological Bibliography & Kubarnovo Brdo–Stari Put Prospection Record](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2025)
   - *Finding*: Confirms official HGI-CGS emergency UAV/field prospection launched March 14, 2018 on the Kubarnovo brdo–Stari put landslide and multi-year DInSAR/LiDAR/ERT monitoring.
   - *Comparability*: no direct answer; Official Croatian Geological Survey institutional record cataloging HGI-CGS Internal Report 19/18 (Inženjerskogeološka Prospekcija na Području Hrvatske Kostajnice: Klizište Kubarnovo Brdo–Stari Put) and subsequent multi-sensor campaigns.
5. **[GeoERA HOLLIS & Psychological First Aid Central Europe (Croatian Red Cross Response to Hrvatska Kostajnica Landslide)](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Psychological First Aid Central Europe / Croatian Red Cross | 2018)
   - *Finding*: Documents immediate evacuation and shelter assistance for displaced Stari put families following the March 13, 2018 landslide with zero fatalities.
   - *Comparability*: metric definition, no direct answer; Humanitarian and disaster-response consortium documentation of the March 2018 Hrvatska Kostajnica emergency evacuation rather than remote-sensing morphometry.
6. **[Klizište u Hrvatskoj Kostajnici uništilo desetak kuća, premijer obećao pomoć](https://www.radio-banovina.hr/kliziste-u-hrvatskoj-kostajnici-unistilo-desetak-kuca-premijer-obecao-pomoc/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Radio Banovina | 2018)
   - *Finding*: Reports on March 13, 2018 that the Stari put hillslope failure in Hrvatska Kostajnica destroyed or severely damaged around ten ('desetak') houses during snowmelt and Una River flooding.
   - *Comparability*: sensor/methodology; Contemporaneous March 13, 2018 on-site regional news report covering only household destruction (~10 houses) and crisis response during PM Andrej Plenković's visit, without remote-sensing area, elevation, or DInSAR figures.
7. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR requires coherent persistent/distributed scatterers in SLC complex phase imagery and loses coherence under rapid vegetated slope failure.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 ascending/descending DInSAR landslide case study in Italy; informs C-band LOS phase coherence requirements rather than Hrvatska Kostajnica measurements.
8. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](https://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / Remote Sensing Applications: Society and Environment | 2026)
   - *Finding*: Confirms that 10 m Sentinel-2 optical vegetation loss paired with Sentinel-1 C-band GRD amplitude disruption reliably delineates rapid landslide scars when interferometric coherence fails.
   - *Comparability*: spatial extent, no direct answer; Methodological preprint on fusing Sentinel-2 optical reflectance change and Sentinel-1 GRD backscatter amplitude for landslide boundary delineation.
   - *DOI*: `10.1016/j.rsase.2026.102037`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide March 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica 2018 landslide Croatia area houses damaged`
- `"Hrvatska Kostajnica" landslide March 2018 area elevation drop Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" landslide 13 March 2018 houses destroyed damaged households Croatia`
- `"Hrvatska Kostajnica" landslide Copernicus EMS OR ESA OR Sentinel-1 interferometry displacement 2018`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" landslide area hectares OR m2 OR km2 DOI`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "households" OR "houses" "ha" OR "m2" "cm" exact quote`
- `"Mateos" "Landscape and Urban Planning" 2020 "Hrvatska Kostajnica" OR "Integration of landslide hazard into urban planning across Europe" DOI`
- `"Andrej Plenkovic" "Hrvatska Kostajnica" landslide March 2018 houses`
