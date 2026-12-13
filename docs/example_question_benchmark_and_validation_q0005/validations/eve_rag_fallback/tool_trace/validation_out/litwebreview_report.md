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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 2 | Contextual Only: 2 | Not Comparable: 1
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, temporal span, no direct answer, metric definition
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative peer-reviewed evidence (Podolszki et al., 2021, Sensors) and Croatian Geological Survey mapping confirm the candidate's ~2 cm Sentinel-1 C-band DInSAR displacement finding, but contradict its 3.94 km² area claim by ~79x: the March 2018 Hrvatska Kostajnica landslide covered ~5 ha (0.05 km², endangered zone 0.125 km²), whereas 3.94 km² was cross-contaminated during RAG synthesis from an unrelated 2020 Mila, Algeria landslide study. Furthermore, total crown-to-toe elevation drop was ~61 m (175 m to 114 m a.s.l., with 26 m representing the head-scarp geological column), and ~7–12 houses along Stari put were destroyed or heavily damaged rather than an unquantified 'multiple households'.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `total_landslide_area_km2` | 3.94 | 0.05 to 0.125 | km2 | contradictory | Direct Comparable Answer; Critical contradiction (~79x overestimate): the Hrvatska Kostajnica landslide covers ~5 ha (0.05 km², ~300x300 m; wider endangered zone 12.5 ha = 0.125 km²). The 3.94 km² value was cross-contaminated from an unrelated retrieved paper on the August 2020 Grarem City (Mila, Algeria) earthquake landslide. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 26 | 61 to 61 | m | divergent | Partially Comparable; metric definition; Metric-definition conflation: Podolszki et al. (2021) report a 61 m total crown-to-toe elevation drop (175 m to 114 m a.s.l.), whereas 26 m is the height of the measured head-scarp geological column (main scarp height up to ~26–30 m). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_displacement_cm` | 2 | 1.8 to 2.2 | cm | consistent | Direct Comparable Answer; Directly corroborated: Podolszki et al. (2021) report ~2 cm of Sentinel-1 C-band DInSAR displacement in the landslide center vs. multi-meter actual slip, although the candidate misstates 2.8 cm as Sentinel-1's full wavelength rather than its half-wavelength (~5.55 cm / 2). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-03, TLC-04 | Logged `eve_retrieval_retrieve` payload was truncated mid-JSON (starting with the Podolszki et al. 2021 'Remote Sensing Data and Methods Used' heading), leaving `[1][2]` unverified and household counts vague ('multiple households'). | External literature confirms `[2]` is Podolszki et al. (2021, Sensors, 10.3390/s22010177), whose abstract says 'completely destroyed multiple households' (explaining the vague household answer when later chunks listing ~7–10 houses were missed), while `[1]` was an unrelated Mila, Algeria DInSAR paper from which '3.94 km²' was erroneously spliced. | confirms |
| `claims` | CLM-01, CLM-03 | Extracted claims (`3.94 km²`, `26 m`, `2 cm`, `2.8 cm`) passed standalone physical bounds without external reference. | External verification shows that while `3.94 km²` is physically plausible for a large regional landslide in general, it is ~79x larger than the actual ~0.05 km² (5 ha) Hrvatska Kostajnica landslide, and `2.8 cm` is Sentinel-1's half-wavelength (`λ/2`), not full wavelength (`λ ≈ 5.55 cm`). | qualifies |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: The March 13, 2018 Hrvatska Kostajnica landslide spanned ~5 ha (0.05 km², ~300 x 300 m; broader endangered zone 12.5 ha = 0.125 km²) with a crown-to-toe elevation drop of ~61 m (175 m to 114 m a.s.l.) and a ~26 m head-scarp geological column (scarp up to ~30 m). Sentinel-1 C-band DInSAR captured only ~2 cm of displacement in the slide center vs. multi-meter actual movement due to the 2.8 cm half-wavelength ambiguity. Along Stari put, ~7–10 households were destroyed/removed (houses 11–19) or heavily damaged (houses 7, 9), with ~15 households endangered.
   - *Comparability*: Primary peer-reviewed case study of the March 13, 2018 Kubarnovo brdo (Stari put) landslide in Hrvatska Kostajnica, Croatia, directly reporting area, elevation profile, Sentinel-1 C-band DInSAR displacement, and household impacts.
   - *DOI*: `10.3390/s22010177`
2. **[Coseismic and Post-Seismic Landslide Mapping in Mila, Northeast Algeria, Using Sentinel-1 DInSAR and Coherence Change Detection](https://doi.org/10.48084/etasr.19872)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Not Comparable | Engineering, Technology & Applied Science Research | 2026)
   - *Finding*: Reports a 3.94 km² affected deformation area in Grarem City (Mila, Algeria) estimated from Sentinel-1 DInSAR coherence change detection and field mapping—proving that the candidate's '3.94 km² (estimated from coherence maps and field mapping)' figure was misattributed from Mila, Algeria.
   - *Comparability*: spatial extent, temporal span; Covers the August 2020 Mw 5.0 earthquake-induced landslides in Mila (Grarem City and Kherba), Algeria rather than March 2018 Hrvatska Kostajnica, Croatia; included because it exposes the exact source of the candidate's 3.94 km² cross-event RAG contamination.
   - *DOI*: `10.48084/etasr.19872`
3. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Confirms that Sentinel-1 C-band radar operates at ~5.55 cm wavelength (half-wavelength ~2.8 cm per 2π fringe), causing decorrelation and severe underestimation during rapid multi-meter slope collapses.
   - *Comparability*: spatial extent, no direct answer; Methodological preprint on Sentinel-1 C-band DInSAR landslide monitoring; provides SAR physics context on C-band wavelength (~5.55 cm) and half-wavelength (~2.8 cm) phase-unwrapping limits.
4. **[Hrvatski geološki institut (HGI-CGS) — Kubarnovo brdo (Hrvatska Kostajnica) Landslide Research Summary](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2022)
   - *Finding*: Croatian Geological Survey field, UAV, LiDAR, and ERT surveys map the rotational/complex landslide on Kubarnovo brdo across ~300 x 300 m (~5 ha) with ~61 m crown-to-toe drop (175 m to 114 m a.s.l.) and ~10 destroyed or heavily damaged family houses along Stari put.
   - *Comparability*: no direct answer; Official national geological survey synthesis of the March 13, 2018 Kubarnovo brdo landslide investigations in Hrvatska Kostajnica; confirms geomorphological footprint (~300 x 300 m, 61 m elevation difference) and household destruction.
5. **[Landslide risk management in Croatia: Current state](https://doi.org/10.35123/resylab_2019_40)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Regional Symposium on Landslides in the Adriatic-Balkan Region (ReSyLAB) | 2019)
   - *Finding*: Documents extreme spring 2018 snowmelt and precipitation-induced landslide emergencies in Croatia and institutional civil-protection response.
   - *Comparability*: spatial extent, no direct answer; Regional scientific consortium review of Croatian snowmelt/rainfall-triggered landslides including the March 2018 emergency events; provides national hazard context rather than site-level DInSAR metrics.
   - *DOI*: `10.35123/resylab_2019_40`
6. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: On March 13, 2018, rapid snowmelt (~80 cm snowpack) and Una River flooding (>450 cm stage) triggered a massive landslide on Stari put in Hrvatska Kostajnica that completely destroyed 6–7 houses and heavily damaged several additional houses (~10–12 total affected structures), with zero fatalities.
   - *Comparability*: metric definition; Contemporaneous March 14, 2018 news report from Hrvatska Kostajnica directly reporting destroyed and heavily damaged residential houses on Stari put, without satellite DInSAR measurements.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide March 2018 Croatia`
- `Multi-Level Sensing Technologies in Landslide Research Hrvatska Kostajnica Podolszki`
- `SAR landslide DInSAR coherence phase unwrapping preprint`
- `"Hrvatska Kostajnica" landslide March 2018 Sentinel-1 DInSAR area households`
- `"3.94 km" landslide DInSAR "2 cm" OR "26 m"`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "ha" OR "m2" OR "households" OR "elevation" OR "cm"`
- `"175 m" "114 m" "Hrvatska Kostajnica" OR "Podolszki" landslide`
- `"Podolszki" "Hrvatska Kostajnica" "households" "10" OR "11" OR "12" OR "7" OR "6"`
- `Hrvatska Kostajnica klizište kuće ožujak 2018 site:balkans.aljazeera.net`
- `Hrvatska Kostajnica klizište Kubarnovo brdo 2018 site:hgi-cgs.hr`
