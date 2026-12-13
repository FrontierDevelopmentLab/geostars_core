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
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): sensor/methodology, temporal span, metric definition, no direct answer, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External triangulation across peer-reviewed MDPI/CroRIS studies, Croatian Geological Survey records, civil-protection documentation, news archives, and SAR preprints confirms 100% concordance on all quantitative metrics for the 13 March 2018 Kubarnovo brdo landslide (~5 ha modeled body within a ~300 x 300 m envelope and ~12.5 ha endangered zone, ~61 m elevation drop from 175 to 114 m a.s.l., ~2 cm Sentinel-1 DInSAR LOS displacement across 150 scenes due to the 2.8 cm C-band half-wavelength limit, and ~10 destroyed/damaged households). However, external bibliographic records confirm that the cited paper (DOI 10.3390/s22010177) was authored by Podolszki et al. (2022) rather than 'Kovačević et al.'.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_modeled_area_ha` | 5 | 4.5 to 5.5 | ha | consistent | Direct Comparable Answer; Podolszki et al. (2022) Section 4 reports a modeled irregular landslide body area of ~5 ha (within a ~12.5 ha endangered zone and ~300 x 300 m orthogonal footprint). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `endangered_zone_area_ha` | 12.5 | 12 to 13 | ha | consistent | Direct Comparable Answer; Exact match to the ~12.5 ha endangered zone reported in Podolszki et al. (2022). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `max_elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Matches Section 2.1 (~61 m difference between 175 m a.s.l. crown and 114 m a.s.l. toe; rounded to ~60 m in Section 5 Conclusions). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `main_scarp_height_m` | 30 | 28 to 30 | m | consistent | Direct Comparable Answer; Matches Figure 3f ('almost 30 m at the highest point') and Kosović et al. (2019) ('<30 m high'). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_detected_los_displacement_cm` | 2 | 1.8 to 2.2 | cm | consistent | Direct Comparable Answer; Matches Section 3.1 verbatim: 'Only 2 cm displacement was detected in the center of landslide area' across 150 Sentinel-1A/B scenes due to the 2.8 cm C-band half-wavelength ambiguity limit. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `destroyed_or_heavily_damaged_households` | 10 | 6 to 10 | households | consistent | Direct Comparable Answer; Matches Section 5 ('completely destroyed and heavily damaged multiple households (~10)') and Podolszki et al. (2019) ('around ten houses'), with Stari put Street houses 11-19 removed and 7 & 9 damaged. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `entailment` | ENT-01, ENT-03 | All numerical claims match DOI 10.3390/s22010177, but the candidate answer misattributes the first author as 'Kovačević et al.' instead of 'Podolszki et al.'. | OpenAlex, CrossRef, and PMC8749565 confirm DOI 10.3390/s22010177 (Sensors 2022, 22(1), 177) was authored by László Podolszki, Ivan Kosović, Tomislav Novosel, and Tomislav Kurečić of the Croatian Geological Survey. | explains caveat |
| `entailment` | ENT-02 | The candidate phrase '~300 x 300 m, i.e. about ~5 ha' treats the 300 x 300 m bounding dimensions (9 ha rectangular area) as equivalent to the ~5 ha landslide polygon. | Podolszki et al. (2022) and Kosović et al. (2019) separately report ~300 x 300 m as the orthogonal slope-failure envelope (Section 2.1) and ~5 ha as the irregular delineated landslide body inside a ~12.5 ha endangered zone (Section 4). | explains caveat |
| `claims` | CLM-01, CLM-04 | Extracted 22 internally consistent quantitative claims with complete spatiotemporal and methodological scope. | Croatian Geological Survey reports, SAR literature, and contemporaneous news independently corroborate the 13 March 2018 failure date, ~80 cm snowmelt and Una River flood triggers, C-band 2.8 cm half-wavelength DInSAR limitation, and ~10 affected households. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI), 22(1), 177 | 2022)
   - *Finding*: Reports ~300 x 300 m extent and ~5 ha modeled landslide polygon (~12.5 ha endangered zone), ~61 m max elevation drop (175 m crown to 114 m a.s.l. toe; ~30 m main scarp), only 2 cm Sentinel-1 C-band SBAS-DInSAR LOS displacement detected across 150 scenes (vs. multi-meter real slip due to the 2.8 cm half-wavelength limit), and ~10 households destroyed or heavily damaged along Stari put Street.
   - *Comparability*: Primary peer-reviewed multi-sensor case study of the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica reporting exact dimensions, elevation drop, Sentinel-1 SBAS-DInSAR displacement, and household damage.
   - *DOI*: `10.3390/s22010177`
2. **[Landslide Kubarnovo Brdo – Stari Put in Hrvatska Kostajnica](https://www.croris.hr/crosbi/publikacija/resolve/croris/65706)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | 4th Regional Symposium on Landslides in the Adriatic-Balkan Region (ReSyLAB) / CroRIS | 2019)
   - *Finding*: Confirms landslide activation on 13 March 2018 over an ~300 x 300 m area with a clearly visible main scarp <30 m high and ~285 m long.
   - *Comparability*: sensor/methodology; Covers engineering-geological field mapping of the exact 13 March 2018 Kubarnovo brdo - Stari put landslide, without the 2014-2020 Sentinel-1 DInSAR time series.
3. **[Landslide in Hrvatska Kostajnica – collected data and analysis in progress](https://www.croris.hr/crosbi/publikacija/resolve/croris/677417)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Croatian Scientific Bibliography (CroRIS) | 2019)
   - *Finding*: Confirms around 10 houses destroyed in March 2018 and documents application of UAV mapping and Sentinel-1 SBAS-DInSAR to evaluate surface displacement.
   - *Comparability*: temporal span; Preliminary SBAS-DInSAR and UAV photogrammetry report on the March 2018 Hrvatska Kostajnica landslide prior to completion of the 2020 Sentinel-1 stack.
4. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2020)
   - *Finding*: Documents lithostratigraphy of Sarmatian marls and clayey limestones in Hrvatska Kostajnica where the ~30 m landslide scarp outcrop formed.
   - *Comparability*: metric definition, no direct answer; Characterizes Badenian-Sarmatian marly deposits exposed by the 30 m Kubarnovo brdo landslide scarp rather than surface area or DInSAR displacement.
   - *DOI*: `10.4154/gc.2020.15`
5. **[Klizište Kubarnovo brdo - Stari put, Hrvatska Kostajnica](https://www.bib.irb.hr/982514)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (HGI-CGS) / CROSBI Repository | 2018)
   - *Finding*: Confirms the Kubarnovo brdo - Stari put landslide was triggered by rapid snowmelt combined with rainfall and extreme water levels on the Una River saturating slope deposits.
   - *Comparability*: sensor/methodology, no direct answer; Official Croatian Geological Survey rapid field investigation report of the March 2018 event prior to satellite DInSAR and 2021 LiDAR campaigns.
6. **[Emergency Psychosocial Response to the March 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Psychological First Aid in Central Europe (EU Civil Protection / Croatian Red Cross) | 2018)
   - *Finding*: Documents emergency evacuation and support for displaced residents whose homes were destroyed in the March 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: metric definition, sensor/methodology, no direct answer; Civil-protection and humanitarian response summary confirming household evacuations and residential loss in Hrvatska Kostajnica.
7. **[Pogledajte razmjere razaranja na ogromnom klizištu u Hrvatskoj Kostajnici](https://www.tportal.hr/vijesti/clanak/pogledajte-razmjere-razaranja-na-ogromnom-klizistu-u-hrvatskoj-kostajnici-20180313)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Tportal.hr | 2018)
   - *Finding*: Reports catastrophic 13 March 2018 hillside collapse in Hrvatska Kostajnica destroying or heavily damaging ~6-10 residential buildings amid snowmelt and Una River floodwaters, with no fatalities.
   - *Comparability*: temporal span, sensor/methodology; Day-of-event news report (13 March 2018) covering immediate house destruction and evacuations before formal geodetic or SAR mapping.
8. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR tracks coherent slow LOS deformation over persistent scatterers but suffers phase aliasing and coherence loss during rapid paroxysmal slope failures.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 C-band DInSAR landslide case study in Italy informing LOS sensitivity and coherence constraints.
9. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](https://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2026)
   - *Finding*: Shows multi-modal Sentinel-1 SAR amplitude and Sentinel-2 optical imagery effectively delineate rapid landslide scars where interferometric phase coherence breaks down.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Methodological SAR + optical landslide detection preprint contextualizing backscatter/optical scar mapping when DInSAR phase unwraps fail.
   - *DOI*: `10.1016/j.rsase.2026.102037`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Sentinel-1 C-band DInSAR rapid landslide phase gradient wavelength decorrelation`
- `Hrvatska Kostajnica landslide`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "10.3390/s22010177"`
- `"Hrvatska Kostajnica" landslide "March 2018" Copernicus EMS OR Croatian Geological Survey OR IFRC OR ReliefWeb`
- `"Hrvatska Kostajnica" landslide 2018 site:hgi-cgs.hr OR site:vlada.gov.hr OR site:tportal.hr`
