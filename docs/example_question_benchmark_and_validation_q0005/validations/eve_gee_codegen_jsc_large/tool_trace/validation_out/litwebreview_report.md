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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 2 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): sensor/methodology, metric definition, no direct answer, spatial extent, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and Croatian government/scientific records strongly corroborate all four numeric values reported by the candidate (`5.0 ha` active landslide area, `60.0 m` crown-to-toe elevation drop, `2.0 cm` Sentinel-1 C-band DInSAR detected center displacement limited by 2.8 cm half-wavelength aliasing, and `~10` destroyed or heavily damaged households). At the same time, verbatim correspondence with Podolszki et al. (2022, DOI: 10.3390/s22010177) confirms the Step 1 tool-trace audit: the candidate scraped published literature via shell `curl` commands and hardcoded the constants inside a non-computing `gee_main()` script.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area` | 5 | 3 to 5 | ha | consistent | Direct Comparable Answer; Exact match to Podolszki et al. (2022), who report ~5 ha (~300 × 300 m) for the active landslide body (distinct from the ~12.5 ha wider endangered hazard zone). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Matches Podolszki et al. (2022) total landslide relief drop (~60–61 m from ~175 m a.s.l. crown on Kubarnovo brdo to ~114 m a.s.l. toe; main head scarp alone is ~26–30 m). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_displacement` | 2 | 1.5 to 2.8 | cm | consistent | Direct Comparable Answer; Matches Podolszki et al. (2022) verbatim ('Only 2 cm displacement was detected in the center of landslide area, although the real landslide displacement is more than a few meters'), bounded by Sentinel-1 C-band half-wavelength (2.8 cm). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed` | 10 | 7 to 11 | households | consistent | Direct Comparable Answer; Matches Podolszki et al. (2022) ('multiple households (~10)'), Croatian Geological Survey reports, and contemporaneous news ('desetak kuća', ~10 houses destroyed or heavily damaged along Stari put). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-01, TLC-03, TLC-04 | Step 1 flagged that all 12 tool invocations were shell `curl`/Python scraping commands with 200-char truncated result logs and zero Earth Engine computations despite the `### GEE Container Execution Output` section. | Podolszki et al. (2022, Sensors 22(1):177, DOI 10.3390/s22010177) contains the exact four figures (`~5 ha`, `~60 m`, `Only 2 cm`, `~10` households) quoted in the candidate's Python comments, confirming the numbers were faithfully extracted from `/tmp/mdpi.html` during the shell session rather than computed via GEE. | explains caveat |
| `claims` | CLM-01, CLM-04 | Step 2 verified internal consistency and physical plausibility across all 20 numeric claims, including the C-band half-wavelength (~2.8 cm) note. | Both Podolszki et al. (2022) and Sentinel-1 DInSAR literature (arXiv:2504.12306v1) confirm that C-band DInSAR suffers phase aliasing/decorrelation when sudden rotational slip exceeds 2.8 cm per interferogram, explaining why DInSAR captured only ~2 cm while actual ground slip exceeded several meters. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: Reports active landslide area ~5 ha (~300 × 300 m; wider endangered zone ~12.5 ha), elevation difference ~60–61 m (crown ~175 m a.s.l. to toe ~114 m a.s.l.; main scarp height ~26–30 m), only ~2 cm Sentinel-1 C-band DInSAR displacement detected in the slide center due to C-band half-wavelength (2.8 cm) phase aliasing on a sudden multi-meter failure, and ~10 households completely destroyed or heavily damaged.
   - *Comparability*: Directly investigates the 13 March 2018 Kubarnovo brdo (Stari put) landslide in Hrvatska Kostajnica across UAV, LiDAR, ERT, and Sentinel-1 C-band DInSAR (150 scenes, 2014–2020) and reports all four requested quantities.
   - *DOI*: `10.3390/s22010177`
2. **[Klizište u Hrvatskoj Kostajnici (Field Investigation & Emergency Geological Report)](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2018)
   - *Finding*: Documents emergency geological prospection and UAV photogrammetric mapping starting 14 March 2018 on Kubarnovo brdo following rapid snowmelt (~80 cm snowpack) and Una River flooding, confirming ~10 destroyed/damaged residential structures on Stari put Street.
   - *Comparability*: sensor/methodology; Official national geological survey post-disaster field and UAV investigation of the 13 March 2018 Hrvatska Kostajnica landslide; predates the multi-year Sentinel-1 DInSAR time-series synthesis.
3. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2018)
   - *Finding*: Details state housing care and reconstruction measures for families displaced by the March 2018 Hrvatska Kostajnica landslide whose homes were destroyed or rendered uninhabitable.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government housing reconstruction bulletin covering damaged/destroyed households in Hrvatska Kostajnica rather than geospatial area or SAR interferometry.
4. **[Virtualna izložba: Pogledaj klizište (Hrvatska Kostajnica 13. ožujka 2018.)](https://pri-mjer.hr/virtualna-izlozba-pogledaj-kliziste/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | PRI-MJER Applied Landslide Research Project (Croatian Scientific Consortium / HGI-CGS) | 2022)
   - *Finding*: Corroborates activation on 13 March 2018 on Kubarnovo brdo (Stari put), rotational-composite slide mechanics, ~10 destroyed/heavily damaged houses without fatalities due to timely evacuation, and multi-sensor geohazard delineation.
   - *Comparability*: no direct answer; Scientific consortium synthesis of the 13 March 2018 Hrvatska Kostajnica landslide summarizing trigger mechanisms, multi-sensor monitoring (UAV, LiDAR, ERT, Sentinel-1), and residential impact.
5. **[Klizište u Hrvatskoj Kostajnici uništilo desetak kuća, premijer obećao pomoć](https://www.radio-banovina.hr/kliziste-u-hrvatskoj-kostajnici-unistilo-desetak-kuca-premijer-obecao-pomoc/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Radio Banovina | 2018)
   - *Finding*: Reports on-scene destruction and heavy damage of roughly ten residential houses ('desetak kuća') along Stari put in Hrvatska Kostajnica during concurrent Una River flood emergency.
   - *Comparability*: metric definition, sensor/methodology; Contemporaneous regional news dispatch from 13 March 2018 reporting immediate household destruction ('desetak kuća' = ~10 houses) and emergency response; does not report remote-sensing metrics.
6. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR reliably tracks slow millimeter-to-centimeter persistent scatterer creep but loses interferometric phase continuity under rapid, large-displacement slope failures.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 DInSAR landslide study in Italy; informs C-band LOS interferometric coherence and phase-unwrapping limitations rather than Hrvatska Kostajnica metrics.
7. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2020)
   - *Finding*: Establishes clay-rich marly Miocene lithology in the Hrvatska Kostajnica area that predisposes steep Una valley slopes to rotational sliding under snowmelt saturation.
   - *Comparability*: temporal span, metric definition, no direct answer; Characterizes Miocene marl and clay-rich lithostratigraphy in Hrvatska Kostajnica without measuring the March 2018 landslide geometry.
   - *DOI*: `10.4154/gc.2020.15`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Croatia Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide March 2018`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" area elevation displacement households`
- `"Hrvatska Kostajnica" landslide "March 2018" OR "13 March 2018" houses destroyed area hectares elevation drop`
- `"Hrvatska Kostajnica" landslide "DInSAR" OR "Sentinel-1" displacement cm`
- `"Hrvatska Kostajnica" landslide 2018 Croatian Geological Survey OR IFRC OR ReliefWeb OR Copernicus OR Petley`
- `"Hrvatska Kostajnica" landslide March 2018 Reuters OR BBC OR "Total Croatia News" OR AP houses destroyed`
- `"Hrvatska Kostajnica" landslide 2018 site:reliefweb.int OR site:agu.org OR site:hgi-cgs.hr OR site:gov.hr`
- `"Hrvatska Kostajnica" landslide Krkač OR Bernat Gazibara OR Mihalić Arbanas OR Podolszki area hectares m2`
- `"10.3390/s22010177" "Only 2 cm" OR "2 cm displacement" OR "60 m" OR "61 m" OR "5 ha"`
- `"Hrvatska Kostajnica" landslide March 2018 site:vlada.gov.hr OR site:hgi-cgs.hr OR site:total-croatia-news.com OR site:hrt.hr`
