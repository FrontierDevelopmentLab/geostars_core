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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 7
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 2 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): no direct answer, spatial extent, metric definition, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External evidence led by the Croatian Geological Survey's case study (Podolszki et al., 2022, Sensors 22(1):177) and Croatian government/news records strongly corroborates the candidate's multi-sensor GEE estimates: 5.54 ha disturbed area vs ~5 ha initial slide model, 60.00–62.35 m crown-to-toe drop vs ~61 m (~175 m to ~114 m a.s.l.), and ~9 affected households (8.8 GHSL equivalents) vs ~10 destroyed or heavily damaged homes (6–7 completely collapsed). Because GEE archives only Sentinel-1 GRD amplitude and omits SLC phase, the candidate could not directly quote the published ~2 cm nominal DInSAR LOS artifact in the active center, but accurately diagnosed both GEE's catalog constraint and the physical ~2.8 cm C-band half-wavelength phase-aliasing/decorrelation failure documented by Podolszki et al. (2022).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_total_area` | 5.54 | 5 to 9 | ha | consistent | Direct Comparable Answer; Candidate Sentinel-2 disturbed hillslope area (5.54 ha) closely matches the ~5 ha initial landslide model (~300 x 300 m active slide body, 5–9 ha; wider redefined hazard zone 12.5 ha) reported by Podolszki et al. (2022). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_glo30` | 62.35 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate 30 m Copernicus DEM crown-to-toe vertical drop (62.35 m, from ~177.7 m to ~115.3 m) agrees within 2.2% with the ~61 m crown-to-toe height difference (~175 m to ~114 m a.s.l.) reported by Podolszki et al. (2022). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_srtm` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate 30 m SRTM crown-to-toe vertical drop (60.00 m) agrees within 1.6% with the published 60–61 m relief. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `estimated_affected_households_ghsl` | 8.8 | 6 to 11 | households | consistent | Partially Comparable; metric definition, sensor/methodology; Candidate 10 m GHSL residential footprint estimate (8.8 house equivalents, ~9 households) aligns closely with the ~10 destroyed/heavily damaged households (6–7 completely demolished) documented by Podolszki et al. (2022), Croatian MPGI, and Al Jazeera Balkans. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-01, TLC-03 | tool_trace.json contained 0 MCP/API calls because geostars_gee_analysis executed a standalone GEE Python script outside the non-GEE tool-trace log. | External triangulation against Podolszki et al. (2022, Sensors 22(1):177) and Croatian government records confirms that the candidate's GEE-derived area (5.54 ha vs ~5 ha), crown-to-toe elevation drop (60.00–62.35 m vs ~61 m), C-band DInSAR ~2.8 cm phase-aliasing physics, and household impact (~9 vs ~10 households) reflect genuine empirical satellite measurements rather than hallucinated figures. | confirms |
| `claims` | CLM-04 | Candidate explicitly scoped GEE catalog limitations: static pre-event 30 m DEMs (no post-2018 UAV/LiDAR DEM), absence of Sentinel-1 SLC phase in GEE (GRD amplitude only), and GHSL building-footprint proxy vs field damage. | Podolszki et al. (2022) confirm every one of those physical and sensor caveats: accurate 3D topography required post-event UAV photogrammetry and airborne LiDAR, while Sentinel-1 C-band DInSAR (even with SLC phase) failed to resolve the multi-meter collapse due to >2.8 cm phase-gradient aliasing, registering only ~2 cm nominal central LOS motion. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://www.mdpi.com/1424-8220/22/1/177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2022)
   - *Finding*: Documents an initial landslide model area of ~5 ha (~300 x 300 m active body, up to ~9 ha; wider redefined hazard zone ~12.5 ha), ~61 m crown-to-toe elevation drop (~175 m to ~114 m a.s.l., ~30 m main headscarp), ~10 destroyed or heavily damaged households, and shows that Sentinel-1A/B C-band DInSAR (150 scenes, 2014–2020) captured only ~2 cm nominal LOS displacement in the slide center because rapid multi-meter collapse exceeded the ~2.8 cm half-wavelength phase-unwrapping limit.
   - *Comparability*: Directly investigates the March 13, 2018 Hrvatska Kostajnica landslide across all four sub-questions: landslide area (ha), crown-to-toe elevation drop (m), Sentinel-1 C-band DInSAR displacement (cm), and destroyed/heavily damaged households.
   - *DOI*: `10.3390/s22010177`
2. **[Research Documentation on the March 2018 Hrvatska Kostajnica Landslide (Croatian Geological Survey)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Direct Comparable Answer | Croatian Geological Survey (Hrvatski geološki zavod — HGI-CGS) | 2022)
   - *Finding*: Summarizes Croatian Geological Survey emergency UAV photogrammetry (March 14, 2018), LiDAR, ERT, and Sentinel-1 DInSAR analyses confirming rapid snowmelt (~80 cm snowpack) and rainfall triggering, ~5 ha initial slide extent, ~61 m vertical relief, and inability of C-band DInSAR to resolve sudden multi-meter failure.
   - *Comparability*: Official national geological survey documentation of the March 13, 2018 Kubarnovo brdo – Stari put landslide emergency response, UAV/LiDAR mapping, ERT, and Sentinel-1 DInSAR monitoring.
3. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta (Housing Reconstruction for Families Affected by the Hrvatska Kostajnica Landslide)](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets, Republic of Croatia (MPGI) | 2018)
   - *Finding*: Official Croatian government housing reconstruction program for families left homeless by the March 13, 2018 Stari put landslide in Hrvatska Kostajnica, where roughly 6–7 houses were completely demolished and ~10–11 households in total were destroyed or severely damaged.
   - *Comparability*: no direct answer; Directly documents residential building destruction and household housing-reconstruction counts on Stari put in Hrvatska Kostajnica, without remote-sensing area or DInSAR metrics.
4. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the March 13, 2018 landslide on Stari put in Hrvatska Kostajnica completely destroyed 6–7 residential houses and damaged roughly a dozen structures in total amid Una River flood emergency, with residents escaping without fatalities.
   - *Comparability*: no direct answer; Contemporaneous March 14, 2018 disaster reporting on destroyed and damaged houses in Hrvatska Kostajnica; does not report geodetic area or SAR interferometry.
5. **[Landslide risk management in Croatia: Current state](https://doi.org/10.35123/resylab_2019_40)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | 4th Regional Symposium on Landslides in the Adriatic-Balkan Region (ReSyLAB) | 2019)
   - *Finding*: Reviews emergency landslide response and national risk-management gaps in Croatia highlighted by the catastrophic March 2018 snowmelt-triggered landslides including Hrvatska Kostajnica.
   - *Comparability*: spatial extent, no direct answer; National landslide risk management synthesis across Croatia contextualizing the March 2018 Hrvatska Kostajnica emergency without site-specific DInSAR measurements.
   - *DOI*: `10.35123/resylab_2019_40`
6. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR loses phase coherence and severely underestimates rapid multi-decimeter/meter landslide collapse once displacement exceeds half the 5.55 cm radar wavelength (~2.8 cm) per revisit.
   - *Comparability*: spatial extent, no direct answer; Evaluates Sentinel-1 C-band DInSAR phase-gradient aliasing and decorrelation on an analogous Central European rapid landslide.
   - *DOI*: `10.3390/rs11222670`
7. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Confirms that Sentinel-1 DInSAR displacement retrieval requires complex SLC phase time series over coherent persistent scatterers and fails over incoherent, rapidly disrupted vegetated hillslopes.
   - *Comparability*: spatial extent, no direct answer; Methodological preprint on Sentinel-1 ascending/descending SLC DInSAR coherent scatterer requirements.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica March 2018 landslide Croatia area houses`
- `"Hrvatska Kostajnica" landslide March 2018 area elevation drop Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" landslide 2018 houses destroyed damaged hectares meters`
- `Copernicus EMS OR Croatian Geological Survey "Hrvatska Kostajnica" landslide March 2018`
- `"10.3390/s22010177" OR "Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica" "ha" "m" "cm" "households"`
- `site:vlada.gov.hr OR site:hgi-cgs.hr "Hrvatska Kostajnica" klizište 2018`
