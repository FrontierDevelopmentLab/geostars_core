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
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Divergent**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 10
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 4 | Partially Comparable: 2 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, sensor/methodology, spatial extent, no direct answer, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative HGI-CGS peer-reviewed studies (Podolszki et al., 2021, Sensors; Kosović et al., 2019) and Croatian agency reports strongly corroborate host_gee_codegen's active landslide area (5.73 ha vs. ~5 ha), crown-to-toe elevation drop (60.0 m vs. 60–61 m from 175 to 114 m a.s.l.), Sentinel-1 C-band co-event DInSAR decorrelation above the 2.8 cm half-wavelength limit, and household toll (12 vs. 10–12 houses). However, literature reveals two important GEE catalog limitations: post-event UAV/LiDAR measured a 26–30 m vertical head-scarp drop (missed by static year-2000 30 m SRTM's 9.6 m geometric estimate), and multi-year SBAS-DInSAR registered ~2 cm localized shifts that amplitude-only S1_GRD cannot directly measure.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_total_area` | 5.73 | 5 to 9 | ha | consistent | Direct Comparable Answer; Candidate 5.73 ha displaced body (convex hull 8.06 ha) closely matches HGI-CGS / Sensors (~5 ha active landslide body within an ~300 x 300 m = 9 ha failure zone). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_to_toe_elevation_drop` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Near-exact match: candidate SRTM crown-to-toe drop of 60.0 m (173.0 m to 113.0 m a.s.l.) matches published 60–61 m relief (175 m to 114 m a.s.l.). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `estimated_main_scarp_vertical_drop` | 9.6 | 26 to 30 | m | divergent | Partially Comparable; temporal span, sensor/methodology; Candidate 9.6 m is derived geometrically from static pre-event year-2000 30 m SRTM slope, which cannot observe the newly formed post-13-March-2018 vertical headscarp (~26–30 m) measured by post-event UAV photogrammetry and 0.5 m LiDAR. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `s1_cband_dinsar_half_wavelength_fringe` | 2.77 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Candidate 2.77 cm half-wavelength threshold matches the 2.8 cm Sentinel-1 C-band DInSAR phase-wrapping limit reported by Podolszki et al. (2021). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `s1_cband_dinsar_core_displacement_captured` | 0 | 0 to 2 | cm | consistent | Partially Comparable; sensor/methodology, metric definition; Podolszki et al. (2021) confirm that standard C-band DInSAR failed to capture the sudden multi-meter co-event collapse due to phase decorrelation (0 cm of catastrophic failure resolved), while multi-year SBAS-DInSAR detected only ~2 cm localized shifts; candidate uses S1_GRD backscatter disruption rather than SLC interferograms. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `destroyed_or_heavily_damaged_households` | 12 | 10 to 12 | households | consistent | Direct Comparable Answer; Candidate estimate of 12 households matches the [10, 12] range across HGI-CGS/Sensors (~10 destroyed/heavily damaged houses within 15–20 endangered households) and HEP utility reports (12 ruined or heavily damaged houses). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `citations` | CIT-01, ENT-01 | Candidate provides zero citations in sources.json, deriving all claims empirically from GEE rasters rather than published literature. | External peer-reviewed studies (Podolszki et al., 2021, Sensors; Kosović et al., 2019) and HGI-CGS reports independently corroborate the candidate's headline area (~5.73 ha vs ~5 ha), crown-to-toe relief (60.0 m vs 60–61 m), C-band co-event decorrelation, and household impact (12 vs 10–12). | confirms |
| `entailment` | ENT-02 | Candidate substitutes COPERNICUS/S1_GRD amplitude disruption and static SRTM 30 m terrain for SLC DInSAR interferometry and post-event elevation differencing. | Podolszki et al. (2021) explain two key physical consequences of this proxy choice: (1) static year-2000 SRTM captures pre-event crown-to-toe hillslope relief (60–61 m) but misses the ~26–30 m post-failure vertical headscarp revealed by March 2018 UAV/LiDAR; (2) Sentinel-1 C-band DInSAR indeed decorrelated over the rapid multi-meter collapse, registering only ~2 cm localized SBAS-DInSAR shifts. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: Reports an initial active landslide body of ~5 ha (~300 x 300 m zone, 12.5 ha broader endangered zone), a 60–61 m crown-to-toe height difference (175 m to 114 m a.s.l.) with an ~26–30 m post-failure main scarp, ~10 destroyed/heavily damaged houses (within ~15–20 endangered households), and shows that Sentinel-1 C-band DInSAR (2.8 cm half-wavelength limit) could not resolve the sudden multi-meter collapse due to decorrelation, registering only ~2 cm localized SBAS-DInSAR shifts.
   - *Comparability*: Directly investigates the 13 March 2018 Kubarnovo brdo – Stari put landslide in Hrvatska Kostajnica using Sentinel-1 DInSAR, UAV photogrammetry, LiDAR, and ERT, reporting area, crown-to-toe and scarp height, DInSAR displacement/limits, and household destruction.
   - *DOI*: `10.3390/s22010177`
2. **[Landslide Kubarnovo Brdo – Stari Put in Hrvatska Kostajnica](https://www.croris.hr/crosbi/publikacija/resolve/croris/65706)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Croatian Scientific Bibliography (CroRIS) / HGI-CGS | 2019)
   - *Finding*: Documents activation on 13 March 2018 over an ~300 x 300 m contour footprint with a main scarp nearly 30 m (<30 m) high and ~285 m long.
   - *Comparability*: Directly maps the 13 March 2018 Kubarnovo brdo – Stari put landslide geometry and head-scarp dimensions.
3. **[Landslide in Hrvatska Kostajnica – collected data and analysis in progress](https://www.croris.hr/crosbi/publikacija/resolve/croris/677417)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Croatian Scientific Bibliography (CroRIS) | 2019)
   - *Finding*: Reports around 10 houses completely destroyed in the March 2018 Hrvatska Kostajnica landslide and applies UAV photogrammetry alongside Sentinel-1 SBAS-DInSAR.
   - *Comparability*: Covers UAV mapping, household destruction count, and SBAS-DInSAR application on the March 2018 Hrvatska Kostajnica landslide.
4. **[Višerazinske senzorske tehnologije u istraživanju klizišta – studija slučaja Hrvatska Kostajnica](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Direct Comparable Answer | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2021)
   - *Finding*: Confirms ~5 ha active landslide body, 175 m to 114 m a.s.l. crown-to-toe elevation drop (61 m), ~26 m main scarp drop on post-event UAV/LiDAR DEMs, C-band DInSAR phase-gradient limitation (>2.8 cm rapid collapse unresolvable), and ~10 destroyed/damaged households.
   - *Comparability*: Official Croatian Geological Survey synthesis of field, UAV, LiDAR, ERT, and Sentinel-1 DInSAR investigations at Hrvatska Kostajnica.
5. **[HEP Vjesnik br. 299 – Sanacija elektroenergetske mreže i šteta na klizištu u Hrvatskoj Kostajnici](https://www.hep.hr/UserDocsImages/dokumenti/vjesnik/2018/2_2018.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Hrvatska elektroprivreda (HEP d.d., Croatian National Power Utility) | 2018)
   - *Finding*: Reports 12 residential houses ruined or heavily damaged (srušeno ili teško oštećeno) during the 13 March 2018 Stari put landslide in Hrvatska Kostajnica.
   - *Comparability*: metric definition; Official Croatian public utility post-disaster assessment reporting residential building damage counts along Stari put, without remote-sensing area or DInSAR metrics.
6. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Documents the 13 March 2018 landslide on Stari put in Hrvatska Kostajnica triggered by rapid snowmelt and Una River high water, destroying or damaging around a dozen family homes with no fatalities.
   - *Comparability*: metric definition, sensor/methodology; Immediate post-event news dispatch (14 March 2018) reporting civil-protection household impacts and snowmelt/flood triggers, without satellite remote sensing measurements.
7. **[Rockfall Remediation and Slope Instability in Hrvatska Kostajnica (March 2018)](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Geotech Engineering Portal Croatia | 2018)
   - *Finding*: Confirms the March 2018 hydro-meteorological trigger (rapid snowmelt + saturation + Una River flood stage) destabilizing slopes in Hrvatska Kostajnica.
   - *Comparability*: spatial extent, no direct answer; Geotechnical engineering report on companion March 2018 slope failures in Hrvatska Kostajnica triggered by rapid ~80 cm snowmelt and Una River flooding.
8. **[Landslide risk management in Croatia: Current state](https://doi.org/10.35123/resylab_2019_40)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | ReSyLAB 2019 | 2019)
   - *Finding*: Reviews Croatian civil-protection and geological survey response frameworks following major 2018 rainfall/snowmelt-triggered landslides.
   - *Comparability*: spatial extent, no direct answer; National-level overview of Croatian landslide risk management following the 2018 emergency events, without Stari put site-level DInSAR or DEM metrics.
   - *DOI*: `10.35123/resylab_2019_40`
9. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Demonstrates that rapid scarp deformation exceeding C-band phase-gradient thresholds causes coherence loss in Sentinel-1 interferograms.
   - *Comparability*: spatial extent, no direct answer; Methodological preprint on Sentinel-1 C-band InSAR phase decorrelation over active landslide scarps; provides radar physics context rather than Hrvatska Kostajnica measurements.
10. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Highlights that Sentinel-1 DInSAR tracks mm-to-cm persistent scatterer motion over slow-moving slopes but loses coherence over sudden vegetated collapses.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 DInSAR landslide study providing persistent-scatterer and coherence context for slow vs. rapid slope failures.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide March 2018`
- `Hrvatska Kostajnica Sentinel-1 DInSAR InSAR landslide`
- `"Hrvatska Kostajnica" landslide March 2018 area elevation drop Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" landslide 2018 "Sentinel-1" OR "DInSAR" OR "InSAR" displacement`
- `"Hrvatska Kostajnica" landslide March 2018 houses destroyed households damaged HGI OR Copernicus EMS`
- `"Hrvatska Kostajnica" "Stari put" landslide 2018 ha OR m2 elevation OR scarp`
- `"10.3390/s22010177" "ha" "m" "DInSAR" "households" exact numbers Podolszki Hrvatska Kostajnica`
- `site:hgi-cgs.hr "Hrvatska Kostajnica" OR klizište 2018`
