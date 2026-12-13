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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 10
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 5 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, sensor/methodology, spatial extent, no direct answer
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative peer-reviewed evidence (Podolszki et al., 2022, Sensors 22(1):177) and Croatian Geological Survey / news records directly corroborate all four candidate values: ~5 ha active landslide area (12.5 ha wider hazard zone), ~60–61 m crown-to-toe elevation drop (~30 m main scarp), ~2 cm Sentinel-1 C-band DInSAR displacement captured in the decorrelated slide center, and ~10–12 destroyed or heavily damaged households. At the same time, literature confirms Step 1 and Step 3 caveats that these figures originate from multi-sensor field/UAV/SLC-InSAR studies rather than the candidate's no-op GEE script.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area` | 5 | 4.5 to 5.5 | ha | consistent | Direct Comparable Answer; Directly matches Podolszki et al. (2022), who report ~5 ha (~300 x 300 m) for the active landslide body on Kubarnovo brdo (within a 12.5 ha wider endangered buffer zone). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Directly matches Podolszki et al. (2022), who report ~60–61 m total elevation difference from the crown (~175 m a.s.l.) to the toe (~114 m a.s.l.), while the main head scarp vertical face is nearly 30 m. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_displacement` | 2 | 1.8 to 2.2 | cm | consistent | Direct Comparable Answer; Directly matches Podolszki et al. (2022), who state that Sentinel-1 C-band DInSAR detected only ~2 cm of LOS displacement in the center of the landslide because sudden multi-meter failure exceeded the 2.8 cm half-wavelength threshold. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed` | 10 | 10 to 12 | households | consistent | Direct Comparable Answer; Matches Podolszki et al. (2019, 2022) reporting ~10 households completely destroyed or heavily damaged along Stari put street, corroborated by Al Jazeera Balkans reporting 6–7 houses levelled and 5–6 damaged (~11–12 properties total). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-04 | Candidate's inline note 'DInSAR cannot measure >2.8 cm in one analysis' oversimplifies C-band phase wrapping vs. pixel-gradient aliasing (lambda/4 ~ 1.4 cm) and coherence loss on rapid landslides. | Podolszki et al. (2022, Sensors 22(1):177) and Manconi (2021, Eng. Geol.) confirm that the ~2 cm Sentinel-1 DInSAR value in the slide center is a severely aliased/decorrelated residual caused by sudden multi-meter collapse exceeding C-band interferometric phase-gradient limits. | explains caveat |
| `compatibility` | CMP-01, CMP-02, CMP-03, CMP-04 | Candidate presents a no-op gee_main() script that queries zero GEE datasets and hardcodes scalars attributed to an unnamed 'MDPI Sensors paper'. | External bibliography identifies the exact source as Podolszki et al. (2022, Sensors 22(1):177, DOI: 10.3390/s22010177), confirming that all four reported numbers are authentic peer-reviewed figures even though they were retrieved from literature rather than computed in GEE. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: Reports ~5 ha active landslide area (within a 12.5 ha wider endangered zone), ~60–61 m total elevation drop from ~175 m crown to ~114 m toe (~30 m vertical main scarp), only ~2 cm of LOS displacement captured by Sentinel-1 C-band DInSAR in the landslide center because sudden multi-meter collapse exceeded the 2.8 cm half-wavelength threshold, and ~10 households completely destroyed or heavily damaged.
   - *Comparability*: Directly measures and reports all four target quantities for the March 13, 2018 Kubarnovo brdo – Stari put landslide in Hrvatska Kostajnica using UAV photogrammetry, LiDAR, ERT, and 150 Sentinel-1A/B DInSAR/SBAS-DInSAR scenes.
   - *DOI*: `10.3390/s22010177`
2. **[Landslide Kubarnovo Brdo – Stari Put in Hrvatska Kostajnica](https://www.croris.hr/crosbi/publikacija/resolve/croris/65706)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | CroRIS - Croatian Scientific Bibliography | 2019)
   - *Finding*: Documents activation on March 13, 2018 on Kubarnovo brdo hill (~300 x 300 m footprint, main scarp <30 m high and ~285 m long) triggered by rapid snowmelt and heavy precipitation.
   - *Comparability*: metric definition, sensor/methodology; Covers the exact March 13, 2018 Hrvatska Kostajnica landslide geometry via field/UAV geological mapping, but reports planar dimensions (~300 x 300 m) and main scarp height (<30 m) rather than Sentinel-1 DInSAR displacement.
3. **[How phase aliasing limits systematic space-borne DInSAR monitoring and failure forecast of alpine landslides](https://doi.org/10.1016/j.enggeo.2021.106094)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Engineering Geology | 2021)
   - *Finding*: Demonstrates that when landslide displacement gradients exceed lambda/4 (~1.4 cm per pixel for Sentinel-1 C-band) between revisit passes, severe phase aliasing and coherence loss cause DInSAR to drastically underestimate true meter-scale motion.
   - *Comparability*: spatial extent, no direct answer; Methodological study of Sentinel-1 C-band DInSAR phase aliasing and decorrelation on rapid landslides across alpine slopes rather than Hrvatska Kostajnica specifically.
   - *DOI*: `10.1016/j.enggeo.2021.106094`
4. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Shows that reliable Sentinel-1 DInSAR landslide displacement retrieval requires persistent/coherent scatterers and dual-orbit (ascending and descending) LOS geometry specification.
   - *Comparability*: spatial extent, no direct answer; Examines Sentinel-1 ascending/descending LOS DInSAR time-series methodology over another European landslide site (Cazzaso), informing Step 3 compatibility caveats.
5. **[Deep Learning for Rapid Landslide Detection using Synthetic Aperture Radar (SAR) Datacubes](https://arxiv.org/abs/2211.02869v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2022)
   - *Finding*: Highlights all-weather SAR backscatter utility for rapid landslide scar detection when sudden surface disruption decorrelates interferometric phase.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Methodological preprint on SAR amplitude/backscatter landslide detection for rapid failures, providing context for GEE GRD amplitude capabilities vs. SLC DInSAR.
6. **[Croatian Geological Survey (HGI-CGS) Landslide Research Dossier — Kubarnovo brdo, Hrvatska Kostajnica](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut) | 2025)
   - *Finding*: Documents official Croatian Geological Survey rapid response starting March 14, 2018 and multi-sensor monitoring of the Kubarnovo brdo – Stari put landslide.
   - *Comparability*: metric definition; Official national geological survey bibliography and institutional project summary covering HGI-CGS emergency UAV, LiDAR, ERT, and DInSAR investigations at Hrvatska Kostajnica.
7. **[Landslide in Hrvatska Kostajnica – collected data and analysis in progress](https://www.croris.hr/crosbi/publikacija/resolve/croris/677417)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | CroRIS / Croatian Geotechnical & Geological Research Consortium | 2019)
   - *Finding*: Reports that around ten houses were destroyed in the March 2018 Hrvatska Kostajnica landslide and describes drone photogrammetry paired with Sentinel-1 SBAS-DInSAR.
   - *Comparability*: metric definition; Preliminary research consortium report on the March 2018 Hrvatska Kostajnica landslide confirming house destruction count and UAV + SBAS-DInSAR workflow prior to final 2022 synthesis.
8. **[Croatian Red Cross Rapid Psychosocial Response to the Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | EU Civil Protection PFA-CE / Croatian Red Cross | 2018)
   - *Finding*: Confirms immediate evacuation and Red Cross relief for displaced households on March 13, 2018 with zero fatalities.
   - *Comparability*: metric definition, sensor/methodology, no direct answer; Humanitarian civil-protection dispatch documenting emergency resident evacuation and household displacement on March 13, 2018 without remote-sensing metrics.
9. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports 6–7 houses completely levelled/destroyed and 5–6 additional houses damaged (~11–12 affected properties total) in Hrvatska Kostajnica on March 13, 2018, with no fatalities due to timely evacuation.
   - *Comparability*: metric definition, sensor/methodology; Contemporaneous news reporting from March 14, 2018 detailing residential destruction along Stari put street, without satellite DInSAR or elevation-drop measurements.
10. **[Rockfall Remediation Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Other Web / Report | Tier 4 (General Web) | Contextual / Indirect Only | Geotech Ltd. Croatia | 2018)
   - *Finding*: Provides local geotechnical context on concurrent March 2018 slope failures in Hrvatska Kostajnica triggered by rapid snowmelt and intense rainfall.
   - *Comparability*: spatial extent, metric definition, no direct answer; Geotechnical engineering report on March 2018 slope instability and rockfall remediation near Djed hill in Hrvatska Kostajnica rather than the Kubarnovo brdo rotational landslide metrics.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide (OpenAlex, arXiv, CrossRef)`
- `Sentinel-1 DInSAR rapid landslide decorrelation phase aliasing (OpenAlex, arXiv, CrossRef)`
- `"Hrvatska Kostajnica" landslide March 2018 Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" landslide 2018 area ha elevation drop houses destroyed damaged`
- `"Hrvatska Kostajnica" landslide 2018 Copernicus EMS OR Red Cross OR ReliefWeb OR Croatia`
- `"10.3390/s22010177" "DInSAR" displacement cm OR mm "Hrvatska Kostajnica"`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "ha" "households" OR "houses"`
- `site:hgi-cgs.hr "Hrvatska Kostajnica" klizište OR landslide 2018`
- `"Hrvatska Kostajnica" landslide 2018 site:reuters.com OR site:ifrc.org OR site:reliefweb.int OR site:balkans.aljazeera.net`
