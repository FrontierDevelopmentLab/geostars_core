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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, sensor/methodology, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and web evidence across peer-reviewed journals (Podolszki et al., 2022; Grizelj et al., 2020), Croatian government reconstruction records (MPGI, 2019), humanitarian/news reports, and arXiv InSAR studies strongly corroborate all four quantitative answers (~5 ha modeled active landslide body within a ~300 x 300 m footprint and ~12.5 ha endangered zone; ~61 m crown-to-toe elevation drop from 175 m to 114 m a.s.l.; ~2 cm Sentinel-1 SBAS-DInSAR displacement captured across 150 scenes due to the 2.8 cm C-band half-wavelength limit; and ~10 destroyed or heavily damaged households including 7 state-rehoused families). This external verification resolves the Step 1 trace-logging warning (TLC-03), confirming that the candidate answer is grounded in published evidence despite query-only tool_trace.json serialization.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `active_landslide_area_ha` | 5 | 5 to 9 | ha | consistent | Direct Comparable Answer; Podolszki et al. (2022) report ~5 ha for the delineated multi-sensor active landslide body (~300 x 300 m = ~9 ha nominal planimetric bounding box, within a ~12.5 ha broader endangered zone); candidate answer explicitly reports ~5 ha primary active body alongside both scope variants. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Podolszki et al. (2022) report crown elevation 175 m a.s.l. to toe elevation 114 m a.s.l. (61 m difference, rounded to ~60 m in summary), distinct from the ~26-30 m main head scarp corroborated by Grizelj et al. (2020). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_captured_displacement_cm` | 2 | 2 to 2.8 | cm | consistent | Direct Comparable Answer; Podolszki et al. (2022) explicitly report that SBAS-DInSAR across 150 Sentinel-1A/B scenes (Dec 2014–Jun 2020) captured only ~2 cm LOS displacement in the landslide center because rapid multi-meter collapse exceeded the 2.8 cm C-band half-wavelength phase-unwrapping limit. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `destroyed_or_heavily_damaged_households` | 10 | 7 to 11 | households | consistent | Direct Comparable Answer; Podolszki et al. (2022) and contemporaneous Civil Protection / media reports cite ~10 (desetak) households completely destroyed or heavily damaged, while MPGI (2019) documents 7 permanently rehoused families whose homes were completely lost—both figures are accurately reconciled in the candidate answer. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-03 | tool_trace.json recorded only search query strings without raw tool output payloads, yielding 0 direct trace-payload numeric matches. | Independent scholarly and live web verification confirms that all headline figures in answer.txt (~5 ha active body / ~12.5 ha endangered zone, 61 m crown-to-toe drop, 2 cm Sentinel-1 SBAS-DInSAR displacement across 150 scenes vs. 2.8 cm half-wavelength limit, and ~10 destroyed/heavily damaged households with 7 state-rehoused families) match Podolszki et al. (2022), Grizelj et al. (2020), and MPGI (2019) without fabrication. | explains caveat |
| `formulas` | MTH-01 | Inline elevation-drop arithmetic (175 - 114 = 61 m) and unit conversions (5 ha = 50,000 m2 = 0.05 km2; 2 cm = 0.02 m = 20 mm) verified. | External SAR physics literature and Podolszki et al. (2022) also confirm the Sentinel-1 C-band half-wavelength threshold (lambda/2 ≈ 2.8 cm for lambda ≈ 5.55–5.6 cm). | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey (HGI-CGS) | 2022)
   - *Finding*: Establishes an active landslide model area of ~5 ha (~300 x 300 m planimetric footprint within a ~12.5 ha endangered zone and 500 x 500 m study window), a ~61 m (~60 m) crown-to-toe elevation drop (175 m to 114 m a.s.l., ~26–30 m head scarp), only ~2 cm LOS displacement captured in the slide center across 150 Sentinel-1A/B scenes (Dec 2014–Jun 2020) due to the 2.8 cm C-band half-wavelength phase-aliasing limit during rapid multi-meter collapse, and ~10 destroyed or heavily damaged households along Stari put Street.
   - *Comparability*: Primary peer-reviewed multi-sensor case study of the exact 13 March 2018 Kubarnovo brdo–Stari put landslide in Hrvatska Kostajnica, directly reporting UAV/LiDAR active landslide area (~5 ha; ~300 x 300 m planimetric dimensions; ~12.5 ha endangered zone), crown-to-toe elevation drop (~61 m / ~60 m from 175 m to 114 m a.s.l.), Sentinel-1A/B SBAS-DInSAR captured displacement (~2 cm across 150 scenes, limited by the 2.8 cm C-band half-wavelength), and ~10 destroyed or heavily damaged households.
   - *DOI*: `10.3390/s22010177`
2. **[Palaeoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Geologia Croatica | 2020)
   - *Finding*: Documents a 26 m exposed stratigraphic section on the March 2018 Hrvatska Kostajnica landslide main scarp composed of Middle Miocene marls and clayey limestones rich in high shrink-swell clay minerals (smectite, illite, kaolinite, vermiculite).
   - *Comparability*: metric definition, no direct answer; Samples the exposed main scarp of the exact March 2018 Hrvatska Kostajnica landslide (confirming the 26 m vertical geological column on the head scarp and smectite-rich marl lithology), without reporting total landslide area, DInSAR displacement, or damaged house counts.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: Confirms that the Croatian Government and Central State Office for Reconstruction permanently rehoused families from Hrvatska Kostajnica whose homes were wiped out in the 13 March 2018 landslide and established a 10 million HRK municipal landslide remediation fund.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government housing reconstruction release for the March 2018 Hrvatska Kostajnica landslide; tracks families permanently rehoused in state-provided homes (7 families whose homes were permanently lost) rather than combined destroyed + heavily damaged households (~10), and contains no geospatial/DInSAR metrics.
4. **[Klizište u Hrvatskoj Kostajnici uništilo desetak kuća, premijer obećao pomoć](https://www.radio-banovina.hr/kliziste-u-hrvatskoj-kostajnici-unistilo-desetak-kuca-premijer-obecao-pomoc/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Radio Banovina | 2018)
   - *Finding*: Reports from the Civil Protection crisis session attended by Prime Minister Andrej Plenković that the 13 March 2018 Stari put landslide destroyed or heavily damaged around ten (desetak) residential houses, tore apart the road, and buried utility vehicles with zero fatalities.
   - *Comparability*: sensor/methodology, metric definition; Same-day crisis headquarters journalism (13 March 2018) in Hrvatska Kostajnica; directly corroborates the ~10 (desetak) destroyed or heavily damaged houses and hydro-meteorological trigger, without remote-sensing morphometry or DInSAR figures.
5. **[Psychological First Aid and Psychosocial Support in Complex Emergencies (PFA-CE) — Croatian Red Cross Hrvatska Kostajnica Response](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | PFA-CE Consortium / Croatian Red Cross | 2018)
   - *Finding*: Confirms immediate evacuation and humanitarian shelter support for displaced Stari put households during the March 2018 snowmelt/flood-triggered landslide in Hrvatska Kostajnica.
   - *Comparability*: metric definition, no direct answer; Documents Croatian Red Cross emergency deployment and evacuee shelter/psychosocial care during the 13 March 2018 Hrvatska Kostajnica landslide and Una River flood without quantitative morphometry or DInSAR metrics.
6. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](http://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Demonstrates Sentinel-1 InSAR phase-unwrapping and decorrelation limits over rapid or high-gradient landslide scarps, supporting the need for multi-level subsurface and high-resolution topographic sensing.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 InSAR landslide study in Andorra; provides physical context on C-band InSAR phase decorrelation and scarp displacement ambiguity rather than Croatia-specific values.
7. **[InSAR Phase Denoising: A Review of Current Technologies and Future Directions](http://arxiv.org/abs/2001.00769v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / IEEE Geoscience and Remote Sensing Magazine | 2020)
   - *Finding*: Explains why severe spatial decorrelation and phase gradients exceeding half a radar wavelength per pixel/revisit break standard DInSAR phase unwrapping.
   - *Comparability*: spatial extent, no direct answer; Methodological review of InSAR interferometric phase noise, decorrelation, and phase-unwrapping limits; corroborates the radar physics explanation in answer.txt without event-specific metrics.
   - *DOI*: `10.1109/mgrs.2019.2955120`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR Podolszki`
- `InSAR Sentinel-1 landslide displacement phase decorrelation`
- `"10.3390/s22010177" "Hrvatska Kostajnica" "175" "114" "DInSAR" "5 ha" OR "12.5 ha"`
- `"Podolszki" "Hrvatska Kostajnica" "2 cm" OR "2.8 cm" "150" "Sentinel-1"`
- `"Hrvatska Kostajnica" landslide March 2018 government OR "mpgi.gov.hr" OR "vlada.gov.hr" OR Red Cross OR Copernicus houses households`
- `"Podolszki" "5 ha" "12.5 ha" "Hrvatska Kostajnica"`
