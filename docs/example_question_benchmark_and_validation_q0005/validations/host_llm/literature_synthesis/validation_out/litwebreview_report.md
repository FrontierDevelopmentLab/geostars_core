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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, spatial extent, temporal span, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Cross-checking against the authoritative Croatian Geological Survey case study (Podolszki et al., 2022, Sensors 22(1):177) yields mixed quantitative concordance: household damage (11–12 vs. ~10–12), crown-to-toe elevation difference (60–90 m vs. ~60–61 m from 175 to 114 m a.s.l.), and Sentinel-1 C-band DInSAR limitation (~1–6 cm / unmeasurable core vs. 2 cm detected in center due to the 2.8 cm half-wavelength ceiling) align well, whereas total active landslide area (15–20 ha vs. ~5 ha active / ~12.5 ha endangered zone) is materially overestimated by ~3.5x and main scarp height (10–15 m vs. ~26–30 m) is underestimated.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_total_area_ha` | 17.5 | 5 to 9 | ha | divergent | Direct Comparable Answer; Material overestimation (~3.5x): Podolszki et al. (2022, Croatian Geological Survey) report an active landslide area of ~5 ha (dimensions ~300 x 300 m) and a wider endangered zone of ~12.5 ha. Candidate claims 15–20 ha (midpoint 17.5 ha), and even its broad 10–23 ha uncertainty note misses the ~5 ha active landslide body. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_to_toe_elevation_drop_m` | 75 | 60 to 61 | m | consistent | Direct Comparable Answer; Podolszki et al. (2022) report a maximum crown-to-toe height difference of ~60–61 m (crown at 175 m a.s.l. to toe at 114 m a.s.l.). Candidate's 60–90 m relief range touches 60 m at its lower edge (midpoint 75 m is +23% higher). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `main_scarp_height_m` | 12.5 | 26 to 30 | m | divergent | Direct Comparable Answer; Candidate estimates DEM lowering of 4–12 m with maximum main crown scarp height of ~10–15 m (midpoint 12.5 m), whereas CGS field/UAV surveys in Podolszki et al. (2022) document a main scarp reaching almost 30 m at its highest point (26 m logged geological column). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_displacement_cm` | 2 | 2 to 2.8 | cm | consistent | Direct Comparable Answer; Podolszki et al. (2022) report that Sentinel-1 C-band SBAS-DInSAR detected only 2 cm of LOS displacement in the center of the landslide area because sudden multi-meter failure exceeded the 2.8 cm half-wavelength limit. Candidate states 'effectively none / unmeasurable... or at most a few centimeters (~1–6 cm in LOS)', accurately capturing the 2.8 cm half-wavelength physics and cm-scale DInSAR ceiling, though attributing cm-scale signals to margins/creep rather than the 2 cm central residual. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | 11.5 | 10 to 12 | households | consistent | Direct Comparable Answer; Podolszki et al. (2022) report ~10 households completely destroyed or heavily damaged along Stari put Street (odd numbers 11–19 removed, 7 and 9 damaged), and contemporaneous news/civil reports cite 6–7 destroyed and 10–12 total destroyed/damaged with 0 fatalities, aligning well with candidate's 11–12 houses. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `citations` | CIT-01 | No DOIs, arXiv IDs, URLs, or author-year citations were provided in the candidate response. | Peer-reviewed literature exists directly answering all four sub-questions—most notably Podolszki et al. (2022, Sensors, DOI: 10.3390/s22010177)—confirming that omitting literature retrieval caused parametric drift on landslide area and scarp height. | explains caveat |
| `entailment` | ENT-01, ENT-04 | Quantitative claims relied entirely on unreferenced internal parametric recall. | External verification shows why ungrounded recall is risky: while event date (13 March 2018), street (Stari put), household toll (~10–12), crown-to-toe relief (~60–61 m), and Sentinel-1 C-band 2.8 cm half-wavelength failure were recalled reasonably well, the active landslide area (~5 ha) was overestimated by ~3.5x (15–20 ha) and main scarp height (~26–30 m) was underestimated (10–15 m). | qualifies |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2022)
   - *Finding*: Reports active landslide area of ~5 ha (~300 x 300 m; wider endangered zone ~12.5 ha), crown-to-toe elevation difference of ~60–61 m (crown at 175 m a.s.l., toe at 114 m a.s.l., main scarp up to ~26–30 m high), only 2 cm LOS displacement captured by Sentinel-1 C-band DInSAR in the landslide center due to the 2.8 cm half-wavelength limit vs. multi-meter sudden movement, and ~10 households completely destroyed or heavily damaged along Stari put Street.
   - *Comparability*: Primary peer-reviewed case study by the Croatian Geological Survey covering the exact 13 March 2018 Kubarnovo brdo / Stari put landslide in Hrvatska Kostajnica across UAV, LiDAR, Sentinel-1 SBAS-DInSAR (150 scenes, Dec 2014–Jun 2020), ERT, and building damage mapping.
   - *DOI*: `10.3390/s22010177`
2. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica / Croatian Geological Survey | 2020)
   - *Finding*: Confirms continuous late Badenian to early Sarmatian pelitic/marly sedimentation at the Hrvatska Kostajnica landslide geological column (~26 m scarp exposure) predisposing the hillslope to sliding.
   - *Comparability*: metric definition, no direct answer; Characterizes the Badenian–Sarmatian Middle Miocene marly and pelitic sediments exposed in the 26 m Hrvatska Kostajnica landslide scarp column without reporting area, DInSAR, or household totals.
   - *DOI*: `10.4154/gc.2020.15`
3. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Demonstrates Sentinel-1 C-band InSAR coherence and phase-gradient limitations over steep, vegetated, rapidly deforming landslide scarps.
   - *Comparability*: spatial extent, temporal span, no direct answer; Evaluates Sentinel-1 C-band InSAR fidelity and scarp displacement uncertainty on a different deep-seated landslide (El Forn, Andorra); provides SAR physics context only.
4. **[InSAR Phase Denoising: A Review of Current Technologies and Future Directions](https://arxiv.org/abs/2001.00769v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / IEEE Geoscience and Remote Sensing Magazine | 2020)
   - *Finding*: Confirms that rapid surface deformation exceeding half a radar wavelength per pixel induces severe interferometric decorrelation and phase-unwrapping aliasing.
   - *Comparability*: spatial extent, no direct answer; Methodological review of InSAR interferogram phase denoising, phase aliasing, and Nyquist phase-unwrapping bounds.
   - *DOI*: `10.1109/mgrs.2019.2955120`
5. **[Croatian Geological Survey (HGI-CGS) Geohazard Dossier — Dr. sc. Laszlo Podolszki](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut) | 2025)
   - *Finding*: Documents official Croatian Geological Survey emergency mapping (14 March 2018) and multi-year GeoTwinn/safEarth monitoring of the Hrvatska Kostajnica landslide.
   - *Comparability*: no direct answer; Official national geological survey institutional record documenting HGI-CGS field, UAV, LiDAR, ERT, and DInSAR investigations of the March 2018 Hrvatska Kostajnica landslide.
6. **[Psychological First Aid and Humanitarian Rapid Response — March 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | EU Civil Protection / Croatian Red Cross (PFA-CE) | 2018)
   - *Finding*: Confirms rapid evacuation of Stari put residents into temporary accommodation with zero fatalities during the 13 March 2018 landslide collapse.
   - *Comparability*: metric definition; Civil-protection and humanitarian response summary covering immediate resident evacuations and shelter support on 13–14 March 2018 without remote-sensing measurements.
7. **[Geotechnical & Slope Hazard Remediation Studies in Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Geotech Engineering & Hazard Practice (Croatia) | 2019)
   - *Finding*: Highlights widespread slope instability in Hrvatska Kostajnica triggered by extreme March 2018 snowmelt and precipitation.
   - *Comparability*: spatial extent, metric definition, no direct answer; Engineering-geological slope instability documentation in Hrvatska Kostajnica focused on adjacent rockfall remediation rather than the Kubarnovo brdo rotational slide metrics.
8. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports 6 to 7 family houses completely destroyed and roughly 10 to 12 residential structures destroyed or damaged in Hrvatska Kostajnica on 13 March 2018 with no casualties.
   - *Comparability*: sensor/methodology; Immediate on-site news report (14 March 2018) corroborating destroyed and damaged house counts along Stari put street, without satellite DInSAR or LiDAR area measurements.
9. **[Ovo je splet nesretnih okolnosti koji je pokrenuo strašno klizište tla u Hrvatskoj Kostajnici](https://www.tportal.hr/vijesti/clanak/ovo-je-splet-nesretnih-okolnosti-koji-je-pokrenuo-strasno-kliziste-tla-u-hrvatskoj-kostajnici-foto-20180314/print)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | tportal.hr | 2018)
   - *Finding*: Confirms rapid melting of ~80 cm snowpack combined with Una River flooding triggered the 13 March 2018 Stari put landslide, destroying or severely damaging ~10 family homes.
   - *Comparability*: sensor/methodology; National Croatian news report detailing hydrometeorological triggers (~80 cm rapid snowmelt and high Una River stage) and ~10 destroyed/heavily damaged houses.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Croatia Sentinel-1 InSAR`
- `Hrvatska Kostajnica landslide March 2018`
- `Sentinel-1 C-band DInSAR rapid landslide decorrelation`
- `"Hrvatska Kostajnica" landslide March 2018 area elevation "Sentinel-1" OR "DInSAR" OR "InSAR"`
- `"Hrvatska Kostajnica" landslide 2018 hectares OR "ha" OR "m2" houses destroyed damaged`
- `"Hrvatska Kostajnica" landslide 13 March 2018 Copernicus OR "Croatian Geological Survey" OR ReliefWeb OR IFRC`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" landslide DOI OR "Remote Sensing" OR "Landslides" OR "MDPI"`
- `"Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia" "households" OR "ha" OR "elevation" OR "displacement"`
