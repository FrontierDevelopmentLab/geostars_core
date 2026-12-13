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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 8
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 2 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, no direct answer, metric definition, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative open-access literature (Podolszki et al., 2021, MDPI Sensors, DOI: 10.3390/s22010177) and Croatian Geological Survey investigations directly answer all four parts of q0005 for the March 13, 2018 Kubarnovo brdo / Stari put landslide in Hrvatska Kostajnica: ~5 ha (0.05 km²) active slide area (~12.5 ha endangered zone), ~60-61 m total crown-to-toe elevation drop (175 m to 114 m a.s.l., ~26-30 m main scarp), ~10-19 destroyed or heavily damaged houses, and failure of Sentinel-1 C-band DInSAR to capture the rapid multi-meter collapse beyond the 2.8 cm half-wavelength phase-unwrapping limit (~2 cm apparent residual). Consequently, the candidate's ungrounded fallback claims (March 1, 2018 date, ~0.5 km² area, >=30 evacuated households, and purported absence of open-access DInSAR literature) are contradicted.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `total_landslide_area_km2` | 0.5 | 0.05 to 0.125 | km2 | contradictory | Direct Comparable Answer; Candidate's ungrounded fallback estimate ('approximately 0.5 km²' = 50 ha) overstates the UAV/LiDAR-mapped ~5 ha (0.05 km², ~300 x 300 m) active landslide body by 10x and exceeds even the wider ~12.5 ha (0.125 km²) endangered hazard zone by 4x. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_affected_count` | 30 | 10 to 20 | households | partially consistent | Partially Comparable; metric definition; Candidate abstained on destroyed/heavily damaged households and substituted 'at least 30 households were evacuated', whereas Podolszki et al. (2021) and CGS/Red Cross reports document ~10-19 houses destroyed or heavily damaged (e.g., Stari put houses 11-19 removed) within ~15-20 households in the endangered zone (~23 residents evacuated). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-03, TLC-04 | All 7 tool calls failed or returned empty outputs, yet the candidate injected fallback numeric claims ('March 1, 2018', 'at least 30 households', 'approximately 0.5 km²') from parametric memory. | Podolszki et al. (2021, DOI: 10.3390/s22010177) and Croatian Geological Survey records show every fallback claim is inaccurate: the failure occurred on March 13, 2018 (not March 1), the active slide covered ~5 ha / 0.05 km² (~12.5 ha endangered zone, not 0.5 km²), and ~10-19 houses were destroyed/heavily damaged (~15-20 endangered households). | confirms |
| `tool_trace` | TLC-01, TLC-02 | Raw curl|grep HTML scraping of mdpi.com and scholar.google.com with a 17-word query failed to retrieve literature. | Contrary to the candidate's claim that Sentinel-1 DInSAR displacement findings for this event 'are not documented in open-access literature', Podolszki et al. (2021) is published open-access in MDPI Sensors (one of the exact domains the candidate unsuccessfully scraped) and explicitly documents both the ~60-61 m crown-to-toe elevation drop (175 m to 114 m a.s.l.; ~26-30 m head scarp) and Sentinel-1 C-band SBAS-DInSAR phase-unwrapping failure (>2.8 cm half-wavelength limit, ~2 cm apparent residual). | confirms |
| `claims` | CLM-01, CLM-03 | Candidate's '0.5 km²' area claim passed generic non-negativity physical bounds. | External UAV and 0.5 m LiDAR mapping in Podolszki et al. (2021) demonstrates that 0.5 km² (50 ha) is a 10x overestimate of the ~5 ha (0.05 km²) active slide body. | contradicts |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: On March 13, 2018, rapid thaw of ~80 cm snow plus rainfall and high Una River levels triggered a ~300 x 300 m (~5 ha / 0.05 km2 active slide; ~12.5 ha / 0.125 km2 endangered zone) roto-translational landslide on Kubarnovo brdo with ~60-61 m crown-to-toe elevation drop (175 m to 114 m a.s.l.; ~26-30 m head scarp), destroying or heavily damaging ~10-19 houses along Stari put (houses 11-19 removed). Sentinel-1 C-band SBAS-DInSAR (2014-2020) could not resolve the sudden multi-meter co-event collapse because rapid motion exceeded the 2.8 cm half-wavelength phase-unwrapping limit (showing decorrelation / ~2 cm apparent LOS residual and no long-term pre-failure creep).
   - *Comparability*: Open-access peer-reviewed case study of the exact March 13, 2018 Hrvatska Kostajnica (Kubarnovo brdo / Stari put) landslide reporting UAV/LiDAR area, elevation drop, Sentinel-1 C-band SBAS-DInSAR displacement limits, and destroyed/damaged household counts.
   - *DOI*: `10.3390/s22010177`
2. **[Croatian Geological Survey (HGI-CGS) Emergency Landslide Investigations — Hrvatska Kostajnica (Stari put / Kubarnovo brdo)](https://www.hgi-cgs.hr/)** (Government / Space Agency | Tier 1 (Authoritative) | Direct Comparable Answer | Croatian Geological Survey (Hrvatski geološki institut) | 2018)
   - *Finding*: Documented the March 13, 2018 activation on Stari put above the Una River, deploying emergency UAV photogrammetry (5 cm orthophotos/DSM) on March 14, 2018 and subsequent 2021 0.5 m LiDAR and ERT campaigns confirming ~5 ha active slide area and ~10 destroyed/demolished family homes.
   - *Comparability*: Official national geological survey field & UAV emergency response initiated March 14, 2018 (the day after the March 13, 2018 failure) for the Hrvatska Kostajnica landslide.
3. **[Multi-Level Data Analyses in the Gajevo Landslide Research, Croatia](https://doi.org/10.3390/rs15010200)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2022)
   - *Finding*: Corroborates CGS multi-scale UAV, LiDAR, ERT, and Sentinel-1 DInSAR methodology and confirms C-band phase-decorrelation limitations on rapid vegetated/steep landslides in Croatia.
   - *Comparability*: spatial extent, no direct answer; Follow-on Croatian Geological Survey multi-level remote sensing study referencing the Hrvatska Kostajnica sensing workflow on another Croatian landslide.
   - *DOI*: `10.3390/rs15010200`
4. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR/PSI resolves slow mm-to-cm deformation but suffers phase aliasing and coherence loss when rapid landslide movement exceeds ~2.8 cm (lambda/4 to lambda/2) between 6-to-12-day passes.
   - *Comparability*: spatial extent, no direct answer; Central European Sentinel-1 C-band DInSAR/PSI landslide study providing physical radar context on C-band phase unwrapping.
   - *DOI*: `10.3390/rs11222670`
5. **[Values and challenges of DInSAR derived velocity estimates for landslide hazard assessment and mapping](https://doi.org/10.5194/egusphere-egu22-11186)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | EGU General Assembly / Copernicus EGUsphere | 2022)
   - *Finding*: Highlights maximum detectable displacement gradient limits in C-band InSAR, explaining why sudden catastrophic slope collapses require optical/UAV/LiDAR DEM differencing rather than interferometric fringe counting.
   - *Comparability*: spatial extent, no direct answer; Geoscientific community assessment of Sentinel-1 DInSAR velocity estimation limits across rapid vs. slow landslides.
   - *DOI*: `10.5194/egusphere-egu22-11186`
6. **[A Real-time System for Detecting Landslide Reports on Social Media using Artificial Intelligence](https://arxiv.org/abs/2202.07475)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2022)
   - *Finding*: Illustrates complementary role of ground/emergency reporting alongside EO data for residential damage characterization.
   - *Comparability*: spatial extent, metric definition, no direct answer; Preprint on rapid landslide impact detection from ground reports when satellite observations lag or decorrelate.
   - *DOI*: `10.1007/978-3-031-09917-5_4`
7. **[Al Jazeera Balkans & Regional Media Coverage: Catastrophic Landslide Destroys Homes in Hrvatska Kostajnica (13 March 2018)](https://balkans.aljazeera.net/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reported that on March 13, 2018 a massive landslide on Stari put in Hrvatska Kostajnica destroyed or severely damaged roughly a dozen houses (~10-12 homes) during Una River flood emergency operations, with ~23 residents evacuated and zero fatalities.
   - *Comparability*: sensor/methodology; Contemporaneous regional news reporting on the March 13, 2018 Hrvatska Kostajnica landslide household destruction and evacuations (ground reporting only, no DInSAR metrics).
8. **[Psychological First Aid & Croatian Red Cross Response — Hrvatska Kostajnica March 2018 Landslide](https://www.pfa-ce.eu/)** (Other Web / Report | Tier 4 (General Web) | Partially Comparable | PFA-CE / Croatian Red Cross | 2018)
   - *Finding*: Confirmed emergency evacuation and Red Cross psychosocial support for displaced residents after ~10 homes were destroyed or rendered uninhabitable in the March 13, 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: metric definition, sensor/methodology; Humanitarian response documentation covering displaced households and destroyed homes in Hrvatska Kostajnica.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018`
- `Hrvatska Kostajnica Sentinel-1 DInSAR landslide`
- `Podolszki Hrvatska Kostajnica landslide`
- `"Hrvatska Kostajnica" landslide March 2018 area elevation drop Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" landslide 2018 households destroyed damaged Croatia`
- `"Hrvatska Kostajnica" "Kubarnovo brdo" OR "Stari put" landslide DOI OR MDPI OR Remote Sensing OR Landslides`
- `"10.3390/s22010177" OR "Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" area ha m2 elevation DInSAR households`
- `"Hrvatska Kostajnica" klizište OR landslide 2018 site:hgi-cgs.hr`
- `"Hrvatska Kostajnica" landslide March 2018 site:floodlist.com`
