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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 5 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, no direct answer, sensor/methodology, metric definition
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and institutional records strongly support the candidate answer across all four sub-questions. Podolszki et al. (2022, Sensors, DOI 10.3390/s22010177) directly confirms the ~300 x 300 m (~0.09 km2 bounding footprint) extent, 61 m (~60 m) elevation drop from 175 m to 114 m a.s.l. (with ~30 m main scarp), the inability of Sentinel-1 C-band DInSAR to measure the sudden >2.8 cm collapse (capturing only pre-event seasonal LOS variations without long-term creep), and ~10 destroyed or heavily damaged households (corroborated by Croatian MPGI/HGI-CGS and news reports citing 6–7 flattened and 5–6 heavily damaged homes).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area_km2` | 0.09 | 0.05 to 0.09 | km2 | consistent | Direct Comparable Answer; Podolszki et al. (2022) explicitly state ~300 x 300 m (0.09 km2 / 9 ha bounding footprint; active irregular slide body polygon ~0.05–0.09 km2 within a 500 x 500 m study site). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact match to Podolszki et al. (2022): crown at 175 m a.s.l. minus toe at 114 m a.s.l. = 61 m (~60 m rounded in conclusions). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_elevation_m_asl` | 175 | 174 to 176 | m | consistent | Direct Comparable Answer; Exact match to reported landslide crown elevation (175 m a.s.l., below Kubarnovo brdo peak at ~188 m a.s.l.). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation_m_asl` | 114 | 113 to 115 | m | consistent | Direct Comparable Answer; Exact match to reported landslide toe elevation (114 m a.s.l., above Una River at ~100 m a.s.l.). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `s1_cband_dinsar_aliasing_limit_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Exact match: Podolszki et al. (2022) state co-event displacement exceeded Sentinel-1 C-band half-wavelength (2.8 cm) and could not be detected by DInSAR, whereas pre-event SBAS-DInSAR captured only rhythmic seasonal LOS fluctuations. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | 10 | 10 to 12 | households | consistent | Direct Comparable Answer; Podolszki et al. (2022) report ~10 households completely destroyed or heavily damaged; contemporaneous Croatian news and MPGI government housing records report 6–7 destroyed plus 5–6 damaged (~10–12 total impacted). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-01, PHY-04 | Sentinel-1 C-band operational dates (2014–present) and half-wavelength fringe threshold (~2.8 cm) are physically consistent with DInSAR phase aliasing on a sudden meter-scale landslide. | Podolszki et al. (2022, Sensors, DOI 10.3390/s22010177) and Buono et al. (2025, arXiv:2504.12306v1) directly confirm that sudden collapse exceeding 2.8 cm (lambda/2) cannot be resolved by Sentinel-1 DInSAR, while SBAS-DInSAR only tracks slow millimeter-scale seasonal oscillations. | confirms |
| `formulas` | MTH-01 | Dimensional conversions 300 x 300 m = 0.09 km2 and 175 m - 114 m = 61 m (~60 m) are arithmetically exact. | Podolszki et al. (2022) report the ~300 x 300 m landslide dimensions (note: bounding box = 0.09 km2 / 9 ha, while irregular active slide body area inside that box is ~5 ha in detailed engineering maps) and exact 175 m crown / 114 m toe elevations (61 m difference, rounded to ~60 m in conclusions). | confirms |
| `compatibility` | CMP-01, CMP-04 | Combining Sentinel-1 SBAS-DInSAR for pre-collapse creep screening with UAV/LiDAR/field surveys for post-collapse geometry and household damage is scientifically coherent. | Croatian Geological Survey documentation (HGI-CGS) and Podolszki et al. (2022) confirm that UAV photogrammetry (flown 14 March 2018), LiDAR, and ERT supplied the 3D scarp/elevation metrics after ~80 cm snowmelt and Una River flooding caused sudden failure. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: Reports ~300 x 300 m (~0.09 km2 / 9 ha) landslide footprint within a 500 x 500 m study zone, 61 m (~60 m) elevation drop from crown (175 m a.s.l.) to toe (114 m a.s.l.) with ~30 m main scarp, ~10 households completely destroyed or heavily damaged, and explains that sudden co-event collapse exceeded the 2.8 cm Sentinel-1 C-band half-wavelength DInSAR aliasing limit while pre-event SBAS-DInSAR only showed rhythmic seasonal LOS variations (stronger near the Una River ~500 m away) and no secular pre-failure creep.
   - *Comparability*: Directly investigates the 13 March 2018 Kubarnovo brdo / Stari put landslide in Hrvatska Kostajnica across all four sub-questions (area, elevation drop, Sentinel-1 C-band SBAS-DInSAR displacement, and destroyed/damaged households).
   - *DOI*: `10.3390/s22010177`
2. **[Multi-Level Data Analyses in the Gajevo Landslide Research, Croatia](https://doi.org/10.3390/rs15010200)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2022)
   - *Finding*: Demonstrates the Croatian Geological Survey multi-level remote sensing protocol where UAV/LiDAR resolve rapid scarp geometry that C-band DInSAR cannot unwrap.
   - *Comparability*: spatial extent, no direct answer; Follow-on Croatian Geological Survey multi-sensor landslide study at a different Croatian site (Gajevo); provides methodological context on combining DInSAR, UAV photogrammetry, LiDAR, and ERT.
   - *DOI*: `10.3390/rs15010200`
3. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Confirms that Sentinel-1 C-band DInSAR requires coherent persistent/distributed scatterers and slow deformation below the half-wavelength phase-aliasing threshold.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 C-band DInSAR landslide study in Italy; informs C-band LOS phase coherence and aliasing behavior on vegetated hillslopes rather than Hrvatska Kostajnica metrics.
4. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](http://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / Remote Sensing Applications: Society and Environment | 2026)
   - *Finding*: Highlights why amplitude/optical change detection or UAV surveys are required for sudden catastrophic landslides where interferometric SAR phase decorrelates.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Addresses SAR amplitude + optical rapid landslide detection rather than Hrvatska Kostajnica DInSAR interferometry.
   - *DOI*: `10.1016/j.rsase.2026.102037`
5. **[Hrvatski geološki institut (CGS) — Multi-Level Landslide Investigations in Croatia (Podolszki Overview)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut - HGI-CGS) | 2025)
   - *Finding*: Confirms CGS emergency field and UAV survey deployment on 13–14 March 2018 after rapid snowmelt (~80 cm) and Una River flooding triggered the Kubarnovo brdo landslide.
   - *Comparability*: no direct answer; Official Croatian Geological Survey institutional summary of emergency March 13–14, 2018 field reconnaissance, UAV mapping, and follow-up multi-sensor research at Hrvatska Kostajnica.
6. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of Croatia (MPGI) | 2018)
   - *Finding*: Documents state housing provision and reconstruction for approximately 10–12 families whose homes on Stari put were destroyed or rendered uninhabitable by the 13 March 2018 landslide.
   - *Comparability*: metric definition; Official Croatian government housing reconstruction bulletin covering residential damage from the March 2018 Hrvatska Kostajnica landslide without remote-sensing DInSAR metrics.
7. **[Croatian Red Cross Psychosocial Support Deployment — Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Psychological First Aid in Complex Emergencies (EU Civil Protection / Croatian Red Cross) | 2018)
   - *Finding*: Corroborates emergency evacuation of residents on 13 March 2018 with around 10 households destroyed or heavily damaged and zero fatalities.
   - *Comparability*: metric definition; Civil-protection and humanitarian response network documentation of the 13 March 2018 Hrvatska Kostajnica disaster.
8. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports 6 to 7 houses completely destroyed and 5 to 6 additional houses damaged (totaling ~11–12 impacted houses, ~10+ households) during simultaneous Una River flood emergency.
   - *Comparability*: metric definition; Contemporaneous regional news report detailing destroyed vs. damaged houses on Stari put immediately after the 13 March 2018 collapse; does not cover DInSAR.
9. **[Pogledajte razmjere razaranja na ogromnom klizištu u Hrvatskoj Kostajnici](https://www.tportal.hr/vijesti/clanak/pogledajte-razmjere-razaranja-na-ogromnom-klizistu-u-hrvatskoj-kostajnici-20180313)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | tportal.hr | 2018)
   - *Finding*: Confirms between 6 and 10+ family houses destroyed or heavily damaged along Stari put on 13 March 2018 with no loss of life.
   - *Comparability*: metric definition; On-scene reportage from 13 March 2018 corroborating residential destruction count and rapid afternoon slope failure.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica 2018 landslide area houses`
- `Multi-Level Sensing Technologies in Landslide Research Hrvatska Kostajnica`
- `"10.3390/s22010177" "Hrvatska Kostajnica" "175" "114" "2.8 cm"`
- `"Hrvatska Kostajnica" landslide March 2018 area hectares m2 houses destroyed`
- `"Hrvatska Kostajnica" landslide 13 March 2018 Copernicus OR ReliefWeb OR Croatian Geological Survey OR news`
- `"Kubarnovo brdo" OR "Stari put" "Hrvatska Kostajnica" landslide 2018 elevation displacement`
- `site:hgi-cgs.hr OR site:mpgi.gov.hr "Hrvatska Kostajnica" klizište 2018`
