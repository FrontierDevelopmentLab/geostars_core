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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 11
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 3 | Contextual Only: 5 | Not Comparable: 1
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, temporal span, no direct answer, sensor/methodology, metric definition
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature triangulation against Podolszki et al. (2022, Sensors) and contemporary Croatian records refutes key quantitative claims in the candidate answer. Specifically, the claimed 3.94 km2 area is a 31x–79x cross-event RAG contamination from the 2020 Mila, Algeria earthquake (Smail et al., 2022, NHESS), whereas the actual Hrvatska Kostajnica landslide covered ~0.05 km2 (~5 ha; ~0.125 km2 endangered zone) with a ~61 m total elevation drop (vs. 26 m sampled head-scarp column) and ~7–12 destroyed or heavily damaged households along Stari put; only the ~2 cm Sentinel-1 DInSAR displacement magnitude is corroborated, albeit with a garbled 2.8 cm wavelength explanation.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `total_landslide_area_km2` | 3.94 | 0.05 to 0.125 | km2 | contradictory | Direct Comparable Answer; CRITICAL RAG CONTAMINATION: Candidate claims 3.94 km2 (394 ha), which actually comes from Grarem City, Mila, Algeria (Smail et al., 2022, NHESS). In Hrvatska Kostajnica, Podolszki et al. (2022) report an active landslide body of ~5 ha (0.05 km2; ~300 x 300 m ~0.09 km2) inside a ~12.5 ha (0.125 km2) wider endangered zone—31x to 79x smaller than 3.94 km2. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 26 | 60 to 61 | m | divergent | Direct Comparable Answer; Metric conflation: Total crown-to-toe elevation drop across the landslide body is ~61 m (~175 m a.s.l. crown to ~114 m a.s.l. toe). The candidate's 26 m figure refers to the height of the sampled geological column at the head scarp (where the main scarp reached up to ~30 m), understating total elevation drop by ~57%. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_displacement_cm` | 2 | 1.5 to 2.8 | cm | consistent | Direct Comparable Answer; Concordant on DInSAR magnitude: Podolszki et al. (2022) confirm Sentinel-1 C-band SBAS-DInSAR only registered ~2 cm in the landslide center despite multi-meter true displacement because rapid movement exceeded the ~2.8 cm half-wavelength limit. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_c_band_wavelength_cm` | 2.8 | 5.54 to 5.6 | cm | partially consistent | Direct Comparable Answer; no direct answer; Physics error: Candidate states 2.8 cm is Sentinel-1's radar wavelength and that DInSAR is limited to half that value; true Sentinel-1 C-band wavelength (5.405 GHz) is ~5.55–5.6 cm, and ~2.8 cm is already the half-wavelength. | Sentinel-1 Mission Overview — 4th ESA Advanced Course on Radar Polarimetry |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-03, PHY-04 | Candidate misstates Sentinel-1 C-band wavelength as 2.8 cm (true ~5.55 cm) and conflates wavelength, half-wavelength fringe spacing (~2.8 cm), and phase-aliasing/decorrelation limits. | ESA Sentinel-1 specifications (5.405 GHz, ~5.55 cm) and Podolszki et al. (2022, Sensors) explicitly state ~2.8 cm is the half-wavelength of C-band Sentinel-1 (~5.6 cm), confirming our Step 1 physics warning. | confirms |
| `compatibility` | CMP-03, CMP-04 | Suspected scale mismatch in the 3.94 km2 landslide area, conflation of 26 m head-scarp height with total elevation drop, and omission of numeric household count ('multiple households'). | Literature triangulation proves 3.94 km2 was cross-contaminated from an Algerian earthquake study (Smail et al., 2022, NHESS) vs. ~0.05 km2 active slide (~0.125 km2 hazard zone) in Hrvatska Kostajnica; confirms 26 m is the sampled scarp geological column rather than the ~61 m crown-to-toe elevation drop; and supplies the missing count of ~7–12 destroyed/heavily damaged households (6 completely destroyed, odd numbers 11–19 on Stari put, plus 7 and 9 damaged). | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: Active landslide covered ~5 ha (0.05 km2; ~300 x 300 m) inside a ~12.5 ha (0.125 km2) endangered zone, with ~61 m total elevation drop (~175 m to ~114 m a.s.l.; ~26 m sampled geological column / up to ~30 m main scarp), ~2 cm DInSAR LOS signal (unable to resolve multi-meter rapid slip above the 2.8 cm half-wavelength threshold of 5.6 cm C-band SAR), and ~7–12 houses along Stari put destroyed or heavily damaged (numbers 11–19 destroyed/removed, 7 and 9 damaged).
   - *Comparability*: Primary peer-reviewed case study of the March 13, 2018 Kubarnovo brdo / Stari put landslide in Hrvatska Kostajnica using UAV, LiDAR, ERT, and 150 Sentinel-1A/B SBAS-DInSAR scenes.
   - *DOI*: `10.3390/s22010177`
2. **[Earthquake-induced landslide monitoring and survey by means of InSAR](https://doi.org/10.5194/nhess-22-1609-2022)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Not Comparable | Natural Hazards and Earth System Sciences (NHESS) | 2022)
   - *Finding*: Mapped a 3.94 km2 ground-crack and landslide deformation zone around Grarem City (Mila, Algeria) using Sentinel-1 DInSAR and Coherence Change Detection—demonstrating cross-event RAG contamination in the candidate answer.
   - *Comparability*: spatial extent, temporal span; Covers the August 7, 2020 Mw 5.0 earthquake in Mila, Algeria (Grarem City and Kherba), NOT the March 2018 Hrvatska Kostajnica landslide; explains the origin of the candidate's misattributed 3.94 km2 coherence-map figure.
   - *DOI*: `10.5194/nhess-22-1609-2022`
3. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band SAR (wavelength 5.6 cm, half-wavelength 2.8 cm) suffers phase aliasing and coherence loss during rapid landslide episodes.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 C-band DInSAR/PSI landslide study in Central Europe; confirms C-band wavelength (~5.6 cm) and half-wavelength (~2.8 cm) fringe limits.
   - *DOI*: `10.3390/rs11222670`
4. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Highlights that reliable Sentinel-1 DInSAR displacement tracking requires persistent radar coherence and ascending/descending LOS decomposition, failing over rapidly decorrelating failure cores.
   - *Comparability*: spatial extent, temporal span, no direct answer; Preprint examining Sentinel-1 ascending/descending LOS DInSAR time-series constraints over European alpine landslides.
5. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](http://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / Remote Sensing Applications: Society and Environment | 2026)
   - *Finding*: Fusing Sentinel-2 optical bare-soil exposure with Sentinel-1 SAR improves spatial delineation of rapid landslide scars where interferometric phase alone decorrelates.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Methodological preprint on fusing Sentinel-1 SAR backscatter and Sentinel-2 optical bare-soil change for landslide scar mapping.
   - *DOI*: `10.1016/j.rsase.2026.102037`
6. **[Sentinel-1 Mission Overview — 4th ESA Advanced Course on Radar Polarimetry](https://eo4society.esa.int/wp-content/uploads/2021/01/4thRadarPolarimetry_Sentinel-1_Mission_Overview.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | European Space Agency (ESA) | 2021)
   - *Finding*: Confirms Sentinel-1 C-band SAR operates at 5.405 GHz center frequency, corresponding to a ~5.55 cm radar wavelength (refuting the candidate's claim of a 2.8 cm wavelength).
   - *Comparability*: no direct answer; Official ESA technical specification for Sentinel-1 C-band SAR carrier frequency and wavelength.
7. **[Croatian Geological Survey (HGI-CGS) Engineering Geology Dossier — László Podolszki (Hrvatska Kostajnica Landslide)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut) | 2025)
   - *Finding*: Documents national geological survey emergency mapping and multi-sensor monitoring of the March 13, 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica.
   - *Comparability*: no direct answer; Official national geological survey bibliography and project record documenting HGI-CGS field, UAV, LiDAR, ERT, and DInSAR surveys of the March 2018 Hrvatska Kostajnica landslide.
8. **[Values and challenges of DInSAR derived velocity estimates for landslide hazard assessment and mapping](https://doi.org/10.5194/egusphere-egu22-11186)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | EGU General Assembly (Copernicus) | 2022)
   - *Finding*: Explains why C-band DInSAR systematically underestimates or misses rapid meter-scale slope failures due to phase aliasing beyond lambda/4 per pixel and coherence loss.
   - *Comparability*: spatial extent, no direct answer; Geoscientific community assessment of DInSAR phase-aliasing and velocity saturation on fast-moving landslides.
   - *DOI*: `10.5194/egusphere-egu22-11186`
9. **[Rockfall Remediation and March 2018 Slope Hazards in Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Geotech Ltd. Geotechnical Engineering | 2018)
   - *Finding*: Corroborates the March 2018 rapid thaw of ~80 cm snow cover and heavy rain triggering severe slope failures and threatening residential streets in Hrvatska Kostajnica.
   - *Comparability*: spatial extent, metric definition; Engineering report on concurrent March 2018 snowmelt/rain slope instabilities in Hrvatska Kostajnica (Djed hill rockfall and Una valley slopes).
10. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH (Catastrophic Landslide in Hrvatska Kostajnica)](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Direct Comparable Answer | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the March 13, 2018 landslide on Stari put in Hrvatska Kostajnica completely destroyed or heavily damaged ~6 to 10+ family houses, forcing emergency evacuations during Una River flooding.
   - *Comparability*: metric definition; Contemporaneous March 14, 2018 news dispatch from Hrvatska Kostajnica directly reporting residential household destruction along Stari put.
11. **[Croatian Red Cross Psychosocial Response to the March 13, 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Other Web / Report | Tier 4 (General Web) | Partially Comparable | Psychological First Aid in Complex Emergencies (EU Civil Protection / Croatian Red Cross) | 2018)
   - *Finding*: Documents immediate evacuation and emergency sheltering of displaced households after the March 13, 2018 landslide destroyed homes in Hrvatska Kostajnica.
   - *Comparability*: metric definition; Humanitarian civil-protection dispatch documenting emergency shelter and household evacuations in Hrvatska Kostajnica on March 13, 2018.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR (openalex, arxiv, crossref)`
- `Hrvatska Kostajnica March 2018 landslide Croatia (openalex, crossref)`
- `"Hrvatska Kostajnica" landslide March 2018 Sentinel-1 DInSAR area elevation drop`
- `"Hrvatska Kostajnica" 2018 landslide houses destroyed damaged area ha m2`
- `Copernicus EMS Hrvatska Kostajnica landslide March 2018 Croatia`
- `"Hrvatska Kostajnica" "DInSAR" "Sentinel-1" landslide DOI OR mdpi OR springer`
- `"Hrvatska Kostajnica" landslide "3.94" OR "26 m" OR "2 cm" OR "61 m" OR "Kubarnovo"`
- `arxiv "DInSAR" "Sentinel-1" landslide phase aliasing decorrelation C-band`
- `"1424-8220/22/1/177" OR "s22010177" "Hrvatska Kostajnica" area elevation DInSAR houses households`
- `"3.94" "coherence" landslide "Sentinel-1"`
- `"Earthquake-induced landslide monitoring and survey by means of InSAR" "3.94" DOI nhess`
- `"Podolszki" "Hrvatska Kostajnica" "Stari put" "11" "19" "7" "9" houses households`
- `Sentinel-1 SAR C-band 5.405 GHz wavelength interferometry landslide (esa.int)`
