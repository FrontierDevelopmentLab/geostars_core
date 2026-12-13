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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 7
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 2 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): temporal span, no direct answer, spatial extent, metric definition, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative peer-reviewed research by the Croatian Geological Survey (Podolszki et al., 2022, Sensors) establishes that the 13 March 2018 Hrvatska Kostajnica landslide covered ~5 ha (~300 x 300 m / ~9 ha footprint) with a ~61 m crown-to-toe elevation drop (175 m to 114 m a.s.l.), destroyed or heavily damaged ~10 households, and registered only 2 cm of Sentinel-1 C-band DInSAR LOS displacement in the slide center due to C-band's 2.8 cm half-wavelength limit. By contrast, the candidate arm invoked zero grounding tools, substituted synthetic placeholders (~355.4 ha box, zeroed S1_GRD amplitude, static 2000 SRTM, and non-existent 'OSM/building_footprints'), and crashed at runtime without answering any part of the question.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area_ha (hardcoded candidate polygon vs. published landslide area)` | 355.4 | 5 to 9 | ha | contradictory | Direct Comparable Answer; Candidate script crashed at runtime (no <RESULT> emitted), and its hardcoded 0.02 x 0.02 deg polygon (~355.4 ha) overestimates the published ~5 ha active landslide model (~9 ha for the ~300 x 300 m footprint) by >39x. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `mean_displacement_cm (candidate zeroed S1_GRD placeholder vs. Sentinel-1 C-band DInSAR)` | 0 | 2 to 2.8 | cm | divergent | Direct Comparable Answer; Candidate multiplies amplitude-only COPERNICUS/S1_GRD VV backscatter by 0.0 (0 cm) before crashing; published Sentinel-1A/B C-band DInSAR detected 2 cm LOS displacement in the landslide center, capped by the 2.8 cm half-wavelength phase-unwrapping threshold despite multi-meter real failure. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-01, TLC-02, TLC-03 | Empty tool trace (0 calls) with ungrounded GEE code using amplitude-only COPERNICUS/S1_GRD (multiply(0.0)), static year-2000 SRTM, a ~355 ha dummy rectangle, and non-existent 'OSM/building_footprints', crashing with EEException. | Podolszki et al. (2022, Sensors, DOI: 10.3390/s22010177) confirm that (1) C-band DInSAR requires complex Sentinel-1 SLC phase pairs (not GEE S1_GRD backscatter) and still captures only 2 cm in the slide center due to the 2.8 cm half-wavelength phase-unwrapping limit, and (2) accurate post-failure geometry (~5 ha body / ~300 x 300 m, ~61 m drop from 175 m to 114 m a.s.l.) and household damage (~10 homes) required UAV photogrammetry, LiDAR, and field surveys. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://www.mdpi.com/1424-8220/22/1/177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2022)
   - *Finding*: The 13 March 2018 composite landslide covered ~300 x 300 m (~9 ha footprint; ~5 ha modeled active landslide body within a ~12.5 ha endangered zone), with a ~61 m height drop from crown (175 m a.s.l.) to toe (114 m a.s.l.), completely destroying or heavily damaging ~10 households. Across 150 Sentinel-1A/B scenes (2014-2020), C-band DInSAR captured only 2 cm LOS displacement in the landslide center (versus multi-meter actual movement) due to phase decorrelation exceeding the 2.8 cm C-band half-wavelength limit.
   - *Comparability*: Directly investigates the 13 March 2018 Hrvatska Kostajnica landslide on Kubarnovo brdo and explicitly reports landslide area, crown-to-toe elevation drop, Sentinel-1 C-band DInSAR captured displacement, and destroyed/heavily damaged households.
   - *DOI*: `10.3390/s22010177`
2. **[Landslide in Hrvatska Kostajnica – collected data and analysis in progress](https://www.croris.hr/crosbi/publikacija/resolve/croris/677417)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Croatian Scientific Bibliography (CroRIS) / 4th ReSyLAB | 2019)
   - *Finding*: Documents post-event field mapping and high-resolution UAV photogrammetry (5 x 5 cm orthophotos) acquired immediately after the 13 March 2018 failure on Kubarnovo brdo.
   - *Comparability*: temporal span, no direct answer; Covers the same March 2018 Hrvatska Kostajnica landslide emergency UAV and geological investigation prior to completion of the 2014-2020 Sentinel-1 DInSAR and 2021 LiDAR synthesis.
3. **[Landslide hazard analysis in national-scale for landslide risk assessment in Croatia](https://doi.org/10.35123/resylab_2019_29)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Proceedings of the 4th Regional Symposium on Landslides in the Adriatic-Balkan Region (ReSyLAB) | 2019)
   - *Finding*: Highlights regional slope susceptibility in Pannonian and central Croatia driven by extreme precipitation and rapid snowmelt events.
   - *Comparability*: spatial extent, no direct answer; Evaluates national-scale landslide hazard across Croatia rather than site-specific metrics for the March 2018 Hrvatska Kostajnica failure.
   - *DOI*: `10.35123/resylab_2019_29`
4. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 DInSAR requires complex SLC phase pairs across ascending/descending geometries and suffers coherence loss when surface deformation gradients exceed the C-band half-wavelength.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 C-band DInSAR landslide case study in Italy; informs interferometric phase-unwrapping and SLC orbit requirements rather than Hrvatska Kostajnica numbers.
5. **[Croatian Geological Survey (HGI-CGS) Engineering Geology Portfolio — Hrvatska Kostajnica Landslide Investigations](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut) | 2025)
   - *Finding*: Confirms official HGI-CGS field deployment on 14 March 2018, UAV photogrammetry, 2021 LiDAR DEM acquisition, and multi-sensor hazard zonation for Hrvatska Kostajnica.
   - *Comparability*: no direct answer; Official national geological survey record summarizing HGI-CGS emergency response and multi-sensor landslide investigations at Hrvatska Kostajnica.
6. **[Croatian Red Cross Psychosocial Support Deployment — Hrvatska Kostajnica Landslide (13 March 2018)](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | PFA-CE Consortium / Croatian Red Cross | 2018)
   - *Finding*: Documents emergency evacuation and psychosocial support for residents whose homes were destroyed or rendered uninhabitable on 13 March 2018 in Hrvatska Kostajnica.
   - *Comparability*: metric definition, sensor/methodology; Humanitarian emergency response report on the 13 March 2018 Hrvatska Kostajnica landslide focusing on displaced families rather than remote-sensing measurements.
7. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports catastrophic 13 March 2018 slope failure in Hrvatska Kostajnica destroying and severely damaging multiple residential houses (initial counts of 6-7 destroyed and additional damaged homes) without fatalities.
   - *Comparability*: sensor/methodology; Contemporaneous news report from 14 March 2018 corroborating residential house destruction along Stari put in Hrvatska Kostajnica during Una River flooding and snowmelt.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica 2018 landslide Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide March 2018 area displacement`
- `"Hrvatska Kostajnica" 2018 landslide "Sentinel-1" DInSAR area elevation displacement`
- `"Hrvatska Kostajnica" March 2018 landslide houses destroyed damaged area hectares OR m2`
- `"Hrvatska Kostajnica" landslide 2018 Copernicus OR ESA OR "Croatian Geological Survey" OR IFRC OR ReliefWeb`
- `landslide "Hrvatska Kostajnica" DInSAR phase unwrapping OR coherence Sentinel-1 C-band`
- `"10.3390/s22010177" OR "Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" area ha OR m2 elevation DInSAR households`
- `"Stari put" "Hrvatska Kostajnica" "300" "175" OR "114" "households" OR "houses" landslide 2018`
