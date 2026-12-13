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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 6
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 2 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, sensor/methodology, no direct answer, spatial extent, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature (Podolszki et al., 2021, DOI: 10.3390/s22010177) and Croatian official records establish that the 13 March 2018 Hrvatska Kostajnica landslide covered ~5 ha (~300 x 300 m; ~12.5 ha endangered zone) with a ~61 m crown-to-toe elevation drop (175 m to 114 m a.s.l.; 26 m main scarp), destroyed or heavily damaged ~10 households (6-7 completely destroyed along Stari put Street), and yielded only ~2 cm of Sentinel-1 C-band DInSAR LOS displacement in the slide center due to >2.8 cm half-wavelength phase decorrelation. By contrast, eve_gee_codegen_rag cited zero sources, crashed with TypeError on Reducer.combine(outputSuffix=...), returned None for all four metrics, and designed physically invalid GEE proxies.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `roi_buffer_area_vs_landslide_area_ha` | 7854 | 5 to 12.5 | ha | uncomparable | Not Comparable; spatial extent, metric definition, no direct answer; Candidate crashed with None for landslide_area_ha, and its hardcoded 5 km ROI buffer (~7,854 ha centered at 45.2167 N, 16.5333 E) with NDVI < 0.3 spans ~1,000x the true ~5 ha core landslide (~300 x 300 m; ~12.5 ha endangered zone). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `entailment` | ENT-01, ENT-04 | Candidate cited zero domain/RAG sources (sources.json = []) and produced None for all four metrics due to a GEE Reducer.combine(outputSuffix=...) TypeError. | Open-access literature (Podolszki et al., 2021, Sensors, DOI: 10.3390/s22010177) and Croatian government/news records directly report all four requested quantities (~5 ha area, ~61 m crown-to-toe / 26 m scarp drop, ~2 cm Sentinel-1 DInSAR displacement due to 2.8 cm half-wavelength decorrelation, and ~10 destroyed/heavily damaged households), proving that RAG synthesis was required because pure GEE code cannot measure C-band SLC phase unwrapping or household destruction counts. | confirms |
| `entailment` | ENT-02 | Candidate script attempted S1_GRD.coherence() for DInSAR displacement (in ha), 2000 SRTM regional relief over a 5 km buffer, and WSF_2015 pixel sums. | Podolszki et al. (2021) and arXiv:2504.12306v1 confirm that Sentinel-1 DInSAR requires complex SLC interferometric phase (not GEE S1_GRD amplitude) and suffered C-band half-wavelength (>2.8 cm) aliasing during the sudden 13 March 2018 collapse, detecting only 2 cm in the slide center despite multi-meter real movement. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: Documents a core landslide area of ~5 ha (~300 x 300 m footprint; ~12.5 ha broader endangered zone), ~61 m crown-to-toe elevation drop (175 m to 114 m a.s.l., with a 26 m head scarp), only 2 cm LOS displacement detected in the landslide center by Sentinel-1 C-band SBAS-DInSAR due to >2.8 cm half-wavelength phase decorrelation during rapid multi-meter collapse, and ~10 households completely destroyed or heavily damaged along Stari put Street.
   - *Comparability*: Directly answers all four sub-questions for the 13 March 2018 Hrvatska Kostajnica landslide using Sentinel-1A/B SBAS-DInSAR, emergency UAV photogrammetry, airborne LiDAR, orthophotos, and ERT.
   - *DOI*: `10.3390/s22010177`
2. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of Croatia (MPGI) | 2018)
   - *Finding*: Official Croatian government housing reconstruction announcement confirming state rehousing for 7 Hrvatska Kostajnica families whose houses were destroyed in the March 2018 landslide.
   - *Comparability*: metric definition, sensor/methodology; Directly corroborates household destruction counts from the March 2018 Hrvatska Kostajnica landslide via official state reconstruction records, without reporting remote-sensing area or DInSAR metrics.
3. **[Croatian Geological Survey Researcher Portfolio: Multi-Level Landslide Investigations in Croatia](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Croatian Geological Survey (HGI-CGS) | 2022)
   - *Finding*: Details the Croatian Geological Survey rapid-response workflow combining UAV photogrammetry, LiDAR DEMs, ERT, and satellite InSAR for the Hrvatska Kostajnica Kubarnovo brdo landslide.
   - *Comparability*: no direct answer; Institutional scientific summary from the national geological survey team that mapped the 14 March 2018 Hrvatska Kostajnica landslide.
4. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports 6 houses completely destroyed and 12 family residential houses completely or partially damaged along Stari put Street in Hrvatska Kostajnica on 13 March 2018 amid rapid snowmelt and Una River flooding.
   - *Comparability*: metric definition, sensor/methodology; Contemporaneous civil-protection reporting on household damage on Stari put Street on 13-14 March 2018; does not report DInSAR or LiDAR geometry.
5. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 C-band LOS DInSAR requires interferometric phase coherence over persistent/distributed scatterers and cannot relies on GRD amplitude imagery or survive sudden multi-meter surface rupture.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 C-band DInSAR landslide case study in Italy; provides physical context on coherent scatterers and phase unwrapping limits.
6. **[Multi-Level Data Analyses in the Gajevo Landslide Research, Croatia](https://doi.org/10.3390/rs15010200)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2022)
   - *Finding*: Shows that small-hectare landslides in Croatian marly/clayey hillslopes require high-resolution UAV/LiDAR DEMs rather than coarse global DEMs or optical vegetation thresholds.
   - *Comparability*: spatial extent, temporal span, no direct answer; Companion Croatian landslide study by the same HGI-CGS research group; contextualizes multi-sensor UAV/LiDAR requirements for small Croatian landslides.
   - *DOI*: `10.3390/rs15010200`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide March 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica 2018 landslide Croatia area displacement`
- `Multi-Level Sensing Technologies in Landslide Research Hrvatska Kostajnica`
- `Sentinel-1 DInSAR rapid landslide phase decorrelation C-band`
- `"Hrvatska Kostajnica" landslide March 2018 Sentinel-1 DInSAR displacement area elevation drop`
- `"Hrvatska Kostajnica" landslide 2018 households houses destroyed damaged hectares meters`
- `"10.3390/s22010177" "Hrvatska Kostajnica" DInSAR displacement area elevation households`
- `"Hrvatska Kostajnica" March 2018 landslide IFRC OR ReliefWeb OR "Croatian Geological Survey" houses households destroyed damaged`
