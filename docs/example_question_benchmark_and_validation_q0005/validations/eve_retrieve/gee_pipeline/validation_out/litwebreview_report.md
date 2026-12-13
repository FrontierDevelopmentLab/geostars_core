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
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Strongly Supported**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 7
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, sensor/methodology, temporal span, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External verification against the full text of Podolszki et al. (2022, Sensors, 10.3390/s22010177), Croatian Geological Survey (HGI-CGS) records, EU Interreg RESPONSa documentation, and contemporaneous news confirms the ~60-61 m elevation drop, ~10 destroyed/heavily damaged households, and Sentinel-1 C-band DInSAR phase-aliasing failure (>2.8 cm half-wavelength limit). However, because eve_retrieve outputs five raw, unedited retrieval chunks with no GEE pipeline or synthesis, it omits key figures from unretrieved sections of the same paper—specifically the ~5 ha modeled landslide polygon area (leaving only '~300 x 300 m' dimensions) and the 2 cm residual LOS displacement measured at the landslide center.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `elevation_drop_m` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Retrieved Section 5 excerpt states '~60 m height difference', matching Section 2.1's exact ~61 m drop from crown (175 m a.s.l.) to toe (114 m a.s.l.). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_damaged` | 10 | 6 to 10 | households | consistent | Direct Comparable Answer; Retrieved Section 5 excerpt states '~10' destroyed/heavily damaged households, consistent with Stari put Street orthophoto inventory (houses 11-19 removed, 7 & 9 damaged) and contemporaneous media counts (6-10 homes). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `landslide_footprint_area_ha` | 9 | 5 to 9 | ha | consistent | Partially Comparable; metric definition; Candidate retrieves only '~300 x 300 m' (9 ha planar bounding box) from Section 5 Conclusions, omitting unretrieved Section 4.6 which specifies '~5 ha' for the modeled irregular landslide body (~12.5 ha endangered zone). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_threshold_vs_detected_cm` | 2.8 | 2 to 2.8 | cm | consistent | Partially Comparable; metric definition; Candidate retrieves Section 4.2 stating sudden collapse exceeding Sentinel-1's 2.8 cm half-wavelength limit could not be detected, but misses unretrieved Section 3.1 reporting that only 2 cm LOS displacement was detected at the landslide center across 150 Sentinel-1 scenes (vs. >several m real slip). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `integrity` | INT-01 | Graph has no nodes because eve_retrieve returns raw retrieved literature passages with no Mermaid DAG or GEE code. | Podolszki et al. (2022, Sensors, 10.3390/s22010177) confirms the underlying data come from offline SBAS-DInSAR (150 Sentinel-1 SLC scenes), 2018 UAV photogrammetry, 2021 airborne LiDAR, and ground ERT rather than a GEE script. | confirms |
| `compatibility` | CMP-02, CMP-03 | Out-of-order 5-chunk concatenation omits explicit area unit synthesis and referenced sections/tables. | Full-text inspection of PMC8749565 (10.3390/s22010177) confirms that top-5 chunk retrieval omitted Section 2.1 (175 m crown to 114 m toe = ~61 m drop), Section 3.1 (only 2 cm DInSAR LOS displacement detected at landslide center across 150 scenes), and Section 4.6 (~5 ha modeled landslide body area within the ~300 x 300 m footprint). | confirms |
| `compatibility` | CMP-01, CMP-04 | Retrieved passage accurately explains Sentinel-1 C-band 2.8 cm half-wavelength phase-aliasing limits and seasonal Una River moisture signals. | Both Podolszki et al. (2022) and independent Sentinel-1 DInSAR landslide studies (Fárová et al., 2019; arXiv:2504.12306v1) confirm C-band phase decorrelation on rapid multi-meter failures and note that interferometry requires SLC phase data unavailable in GEE's COPERNICUS/S1_GRD backscatter archive. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: Reports ~300 x 300 m planar footprint and ~5 ha modeled landslide body area (~12.5 ha endangered zone), ~60-61 m elevation drop (crown 175 m to toe 114 m a.s.l.; ~26-30 m main scarp), only 2 cm LOS displacement detected by Sentinel-1A/B SBAS-DInSAR at the landslide center due to the 2.8 cm C-band half-wavelength aliasing limit (actual movement >several meters), and ~10 households completely destroyed or heavily damaged along Stari put Street.
   - *Comparability*: Primary peer-reviewed multi-sensor study of the 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo) landslide directly reporting all four requested quantities.
   - *DOI*: `10.3390/s22010177`
2. **[Klizište u Hrvatskoj Kostajnici (13.03.2018 Field Reconnaissance & Aerial Survey Bulletin)](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2018)
   - *Finding*: Documents activation of the Hrvatska Kostajnica landslide on 13 March 2018 and immediate emergency engineering-geological field mapping and UAV photogrammetric survey on 14 March 2018.
   - *Comparability*: metric definition, no direct answer; Official national geological survey rapid response dispatch for the 13 March 2018 Hrvatska Kostajnica landslide; confirms activation date, Una River flood coincidence, and 14 March 2018 emergency UAV/field deployment with DUZS without tabulating final DInSAR time-series numbers.
3. **[Virtualna izložba: Pogledaj klizište – Hrvatska Kostajnica (RESPONSa Interreg IPA Project)](https://pri-mjer.hr/virtualna-izlozba-pogledaj-kliziste/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | RESPONSa Interreg IPA Cross-Border Cooperation Consortium / HGI-CGS | 2021)
   - *Finding*: Summarizes rapid snowmelt (~80 cm snowpack) and Una River high-water triggering on 13 March 2018, destruction of ~10 residential structures on Kubarnovo brdo without fatalities, and 2021 high-resolution airborne LiDAR terrain modeling.
   - *Comparability*: sensor/methodology, no direct answer; Scientific outreach and LiDAR/UAV monitoring synthesis from the EU Interreg RESPONSa project covering the March 2018 Hrvatska Kostajnica landslide, omitting Sentinel-1 DInSAR phase metrics.
4. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports catastrophic afternoon slope collapse on Stari put in Hrvatska Kostajnica on 13 March 2018 amid rapid snowmelt and Una River flood emergency, destroying or severely damaging 6 to 10 houses with residents evacuated safely.
   - *Comparability*: temporal span, sensor/methodology; Contemporaneous 14 March 2018 disaster reporting on the Hrvatska Kostajnica landslide; provides immediate ground damage counts (6-10 destroyed/heavily damaged houses) prior to post-event geodetic and DInSAR surveys.
5. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR loses phase coherence and underestimates rapid co-failure landslide displacements exceeding half the 5.55 cm radar wavelength (~2.8 cm per revisit).
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological C-band Sentinel-1 DInSAR/PSI landslide study in Central Europe; confirms radar phase decorrelation and half-wavelength (~2.8 cm) aliasing limits during rapid meter-scale slope failures.
   - *DOI*: `10.3390/rs11222670`
6. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Highlights 1D line-of-sight geometric sensitivity and seasonal/vegetative phase noise in Sentinel-1 DInSAR time series over active landslides.
   - *Comparability*: spatial extent, temporal span, no direct answer; Preprint analyzing Sentinel-1 ascending/descending LOS DInSAR landslide monitoring in an Alpine setting; provides physical context on 1D LOS sensitivity and phase unwrapping limits.
7. **[Regional-Scale Landslide Susceptibility Mapping Using Limited LiDAR-Based Landslide Inventories for Sisak-Moslavina County, Croatia](https://doi.org/10.3390/su13084543)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Sustainability (MDPI) | 2021)
   - *Finding*: Confirms high landslide susceptibility in Neogene marly-clayey hillslopes across Sisak-Moslavina County.
   - *Comparability*: spatial extent, metric definition, no direct answer; County-scale landslide susceptibility study covering Sisak-Moslavina County (which includes Hrvatska Kostajnica) without site-specific metrics for the March 2018 collapse.
   - *DOI*: `10.3390/su13084543`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide March 2018 Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" landslide March 2018 area households destroyed DInSAR Sentinel-1`
- `"Hrvatska Kostajnica" landslide 13 March 2018 Croatian Geological Survey HGI-CGS area hectares m2 houses`
- `"10.3390/s22010177" "Hrvatska Kostajnica" area elevation displacement households`
- `site:hgi-cgs.hr "Hrvatska Kostajnica" OR "klizište" 2018`
- `"Hrvatska Kostajnica" klizište "13. ožujka 2018" kuća site:hrt.hr OR site:aljazeera.net OR site:vecernji.hr OR site:jutarnji.hr`
