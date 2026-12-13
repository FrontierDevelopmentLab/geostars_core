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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 8
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, spatial extent, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Cross-checking against Croatian Geological Survey multi-sensor research (Podolszki et al., 2021, Sensors 22:177) and contemporary emergency reports yields partial quantitative concordance: the candidate's Sentinel-1 C-band DInSAR assessment (unmeasurable co-event displacement due to >2.8 cm lambda/2 decorrelation) and household impact (11–12 homes vs. 10–12 reported) are highly accurate, and its 60–90 m crown-to-toe relief brackets the 61 m LiDAR value at the lower bound. However, parametric recall overestimates the ~5 ha active landslide footprint by ~3x (claiming 15–20 ha, even above the 12.5 ha endangered zone) and underestimates the 26–30 m head-scarp drop (claiming 10–15 m max).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `active_landslide_area_ha` | 17.5 | 5 to 9 | ha | divergent | Direct Comparable Answer; Candidate claims 15–20 ha (midpoint 17.5 ha), overestimating the ~5 ha active landslide body (~300 x 300 m footprint, <=9 ha bounding box) by ~2x–3.5x and even exceeding the broader 12.5 ha endangered hazard zone. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_to_toe_elevation_drop_m` | 75 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate reports 60–90 m crown-to-toe topographic relief (midpoint 75 m; lower bound 60 m matches the published 61 m drop from 175 m a.s.l. crown to 114 m a.s.l. toe within ~23% at midpoint). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `head_scarp_vertical_drop_m` | 12.5 | 26 to 30 | m | divergent | Direct Comparable Answer; Candidate estimates local main scarp vertical drop at 4–12 m (max 10–15 m, midpoint 12.5 m), underestimating the published 26–30 m head scarp height by ~2x. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_landslide_displacement_cm` | 0 | 0 to 2.8 | cm | consistent | Direct Comparable Answer; Strong agreement: candidate states 'Effectively none / unmeasurable (coherence loss & phase aliasing)' on the main landslide body (or <=1–6 cm marginal), matching Podolszki et al. (2021) finding that 150-scene Sentinel-1 SBAS-DInSAR captured no measurable co-event or pre-failure landslide displacement because rapid collapse exceeded the 2.8 cm half-wavelength threshold. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | 11.5 | 10 to 12 | households | consistent | Direct Comparable Answer; Candidate reports 11–12 households (6–7 destroyed + 4–5 heavily damaged), closely matching Podolszki et al. (~10 households) and civil/HEP/Al Jazeera reports (12 properties: 6–7 flattened + 5–6 heavily damaged). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `integrity` | INT-01 | Graph has no nodes because host_llm is a parametric prose-only arm with no Mermaid DAG or GEE code. | Podolszki et al. (2021, Sensors 22:177) show that deriving exact Hrvatska Kostajnica landslide geometry required UAV photogrammetry, 0.5 m LiDAR DEMs, and 150-scene Sentinel-1 SLC SBAS-DInSAR—none of which can be obtained from ungrounded parametric recall alone. | explains caveat |
| `compatibility` | CMP-01, CMP-03 | Candidate accurately explains Sentinel-1 C-band phase-aliasing/decorrelation physics (lambda/2 ~ 2.8 cm) and notes GEE COPERNICUS/S1_GRD lacks interferometric phase, while omitting specific Sentinel-1 SBAS/SLC acquisition parameters. | Podolszki et al. (2021) analyzed 150 Sentinel-1A/B SLC scenes (Dec 2014 – Jun 2020) via SBAS-DInSAR and confirmed both the exact 2.8 cm half-wavelength failure threshold on the 13 March 2018 collapse and the absence of pre-failure creep on the Kubarnovo brdo slope. | confirms |
| `compatibility` | CMP-04 | Step 3 warned that the candidate hedged two definitions of elevation drop (4–12 m / max 10–15 m scarp drop vs. 60–90 m crown-to-toe relief) and gave broad parametric recall ranges (15–20 ha area). | Published 0.5 m LiDAR & UAV data in Podolszki et al. (2021) resolve this ambiguity: total crown-to-toe elevation drop is 61 m (matching the lower bound of candidate's 60–90 m relief), whereas the head scarp is up to 26–30 m high (twice candidate's 10–15 m scarp estimate) and active landslide area is ~5 ha (far smaller than candidate's 15–20 ha). | qualifies |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: Active landslide body covers ~5 ha (~300 × 300 m; broader endangered hazard zone ~12.5 ha within a 25 ha study area), with ~61 m crown-to-toe elevation drop (175 m to 114 m a.s.l.), up to 26 m vertical head scarp, ~10 destroyed/heavily damaged households, and no measurable co-event or pre-failure Sentinel-1 C-band DInSAR displacement on the landslide body due to rapid >2.8 cm (lambda/2) failure decorrelation.
   - *Comparability*: Peer-reviewed case study of the exact 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo / Stari Put) landslide integrating Sentinel-1A/B SBAS-DInSAR (150 scenes, 2014–2020), UAV photogrammetry, 0.5 m LiDAR DEM, and ERT.
   - *DOI*: `10.3390/s22010177`
2. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2020)
   - *Finding*: Confirms Middle Miocene marl and clastic sedimentary stratigraphy in Hrvatska Kostajnica susceptible to saturation-induced slope failure.
   - *Comparability*: metric definition, no direct answer; Characterizes the Middle Miocene marl and clastic lithology underlying Hrvatska Kostajnica slopes without reporting March 2018 landslide area or DInSAR displacement.
   - *DOI*: `10.4154/gc.2020.15`
3. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](http://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Demonstrates Sentinel-1 InSAR limitations and uncertainty across steep landslide scarps when deformation gradients exceed C-band coherence thresholds.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 InSAR landslide scarp study at El Forn (Andorra); provides physical context on C-band InSAR fidelity limits on steep active scarps.
4. **[InSAR Phase Denoising: A Review of Current Technologies and Future Directions](http://arxiv.org/abs/2001.00769v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / IEEE Geoscience and Remote Sensing Magazine | 2020)
   - *Finding*: Reviews interferometric phase aliasing and spatial decorrelation when pixel-to-pixel surface displacement exceeds the radar half/quarter-wavelength limit.
   - *Comparability*: spatial extent, no direct answer; Methodological review of InSAR phase decorrelation and phase-unwrapping Nyquist limits; contextual support for C-band DInSAR failure on rapid landslides.
   - *DOI*: `10.1109/mgrs.2019.2955120`
5. **[Croatian Geological Survey (HGI-CGS) — Multi-Level Landslide Research Summary (Hrvatska Kostajnica)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (HGI-CGS) | 2022)
   - *Finding*: Documents HGI-CGS deployment on 14 March 2018 and multi-sensor monitoring (UAV, 0.5 m LiDAR, Sentinel-1 SBAS-DInSAR, ERT) of the Kubarnovo brdo landslide.
   - *Comparability*: no direct answer; Official institutional summary from Croatia's national geological survey documenting the emergency UAV, LiDAR, ERT, and Sentinel-1 DInSAR campaigns at Hrvatska Kostajnica.
6. **[HEP Vjesnik (2/2018) — Field Report on the 13 March 2018 Hrvatska Kostajnica Landslide](https://www.hep.hr/UserDocsImages/dokumenti/vjesnik/2018/2_2018.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Hrvatska elektroprivreda (HEP — Croatian National Power Utility) | 2018)
   - *Finding*: Confirms utility crews warned residents immediately before collapse (0 fatalities), with 6–7 houses flattened and 5–6 additional houses heavily damaged (~12 properties total) along Stari Put.
   - *Comparability*: sensor/methodology; Directly reports ground-verified household damage and infrastructure impact on Stari Put street in Hrvatska Kostajnica on 13 March 2018, without EO/DInSAR metrics.
7. **[Psychosocial First Aid Central Europe / Croatian Red Cross — Hrvatska Kostajnica Landslide Evacuation Response](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | PFA-CE / Croatian Red Cross Disaster Response Network | 2018)
   - *Finding*: Confirms immediate emergency evacuation and psychosocial support for displaced residents from ~10–12 destroyed or uninhabitable homes in Hrvatska Kostajnica.
   - *Comparability*: metric definition, sensor/methodology; Disaster response network report corroborating household evacuations and social impact in Hrvatska Kostajnica on 13 March 2018.
8. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH (14 March 2018)](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports 6–7 houses completely destroyed and 5–6 heavily damaged (~12 houses affected, ~23 residents evacuated, 0 fatalities) following rapid melt of ~80 cm snow and Una River flooding.
   - *Comparability*: sensor/methodology; Contemporaneous on-site journalism reporting civil-protection counts of destroyed and heavily damaged houses on Stari Put street on 13–14 March 2018.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica 2018 landslide Sentinel-1 InSAR`
- `Hrvatska Kostajnica landslide March 2018 Croatia area UAV`
- `"Hrvatska Kostajnica" landslide March 2018 "Sentinel-1" DInSAR displacement area elevation drop`
- `"Hrvatska Kostajnica" landslide 2018 houses destroyed damaged hectares "Stari Put"`
- `"Hrvatska Kostajnica" landslide Copernicus EMS OR ESA OR Croatian Geological Survey 2018`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" area ha OR m2 elevation DInSAR`
- `"10.3390/s22010177" OR "s22010177" "DInSAR" "Sentinel-1" displacement cm OR mm households OR houses`
- `"Kubarnovo brdo" OR "Hrvatska Kostajnica" landslide 2018 "ha" OR "hectares" OR "m2" scarp "households" OR "houses"`
