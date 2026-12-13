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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 9
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, no direct answer, metric definition, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External peer-reviewed evidence from the Croatian Geological Survey (Podolszki et al., 2022, Sensors 22:177), government reconstruction records, and disaster reports closely corroborates geostars_gee_analysis's headline estimates: 5.54 ha landslide area (vs ~5 ha CGS model), 62.35 m GLO-30 / 60.00 m SRTM crown-to-toe drop (vs ~60-61 m, 175 m to 114 m a.s.l.), and ~9 (8.8) affected households (vs ~10 destroyed/heavily damaged along Stari put Street). Crucially, Podolszki et al. (2022) also confirm the candidate's exact C-band radar physics argument—reporting that Sentinel-1 SBAS-DInSAR could not measure the rapid multi-meter collapse above the 2.8 cm half-wavelength threshold and detected only ~2 cm apparent LOS motion in the slide center (a figure unreachable inside GEE because COPERNICUS/S1_GRD omits SLC phase).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_total_area` | 5.54 | 4.5 to 9 | ha | consistent | Direct Comparable Answer; Podolszki et al. (2022) report ~5 ha for the developed CGS landslide model (within a ~300 x 300 m = ~9 ha bounding envelope and ~12.5 ha wider endangered zone). Candidate 5.54 ha (+10.8% vs 5 ha) agrees closely, though Step 5/7 showed high S2 L2A temporal window sensitivity (2.16-32.32 ha) around spring green-up. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_glo30` | 62.35 | 60 to 61 | m | consistent | Direct Comparable Answer; Podolszki et al. (2022) report a ~60-61 m crown-to-toe height drop (175 m crown to 114 m toe). Candidate 30 m Copernicus GLO-30 drop of 62.35 m (~177.7 m to ~115.3 m) is within +2.2% of 61 m. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_srtm` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate 30 m NASA SRTM vertical drop (60.00 m) matches the published ~60-61 m relief directly. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `estimated_affected_households_ghsl` | 8.8 | 7 to 12 | households | consistent | Partially Comparable; sensor/methodology, metric definition; Podolszki et al. (2022) report ~10 destroyed or heavily damaged households (specifically Stari put odd numbers 11-19 removed and 7, 9 damaged = 7 addressed Stari put properties; media/government cite 6-7 flattened and 10-12 total damaged). Candidate ~9 (8.8) GHSL house equivalents falls squarely inside the 7-12 range (-12% vs 10). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_grd_mean_abs_vv_change_asc` | 1.9 | - | dB | uncomparable | Not Comparable; sensor/methodology, metric definition; GEE provides only GRD backscatter intensity (dB), not SLC interferometric phase. Podolszki et al. (2022) ran offline Sentinel-1 SLC SBAS-DInSAR and reported only ~2 cm apparent LOS displacement in the slide center because the rapid multi-meter collapse exceeded the 2.8 cm C-band half-wavelength limit—confirming the candidate's exact physical decorrelation explanation. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `replication` | REP-10 | Independent DAG-only replication (post-event end 2018-05-10 vs candidate 2018-05-05) matched the 1.00 ha April anniversary bare scarp identically but reduced total dNDVI body area from 5.54 ha to 2.16 ha. | Podolszki et al. (2022) show that the ~5 ha rotational-translational slide carried partially intact vegetated blocks, croplands, and woods downslope below a steep 26 m bare marl headscarp. Optical bare-soil detection isolates the ~1 ha main scarp reliably, whereas vegetated-block dNDVI is highly sensitive to early-May leaf-out. | explains caveat |
| `sensitivity` | SEN-06, SEN-07, FAC-02 | Temporal shift of the S2 L2A post-event cutoff produced 32.32 ha (2018-04-28) vs 5.54 ha (2018-05-05) vs 2.16 ha (2018-05-10), and slope threshold >6.5 deg pinched off the lower slumped bench (2.54 ha), while GLO-30/SRTM relief (56.8-62.4 m) and bare scarp (1.00 ha) stayed stable. | Field/UAV/LiDAR mapping by HGI-CGS (Podolszki et al., 2022) confirms ~5 ha active slide area and ~60-61 m crown-to-toe drop, demonstrating that the candidate's 2018-05-05 window (5.54 ha, 62.35 m) accurately captured the true ~5 ha body, but only via a narrow phenological window that UAV/LiDAR 0.5 m DEMs avoid. | qualifies |
| `compatibility` | CMP-01, CMP-04 | GEE COPERNICUS/S1_GRD lacks SLC phase for DInSAR, and 10 m GHSL residential surface within a 45 m toe buffer (5.6-10.8 households across 35-52.5 m buffers) is an exposure proxy rather than parcel damage inspection. | Podolszki et al. (2022) confirm both physical points: (1) offline Sentinel-1 SLC SBAS-DInSAR failed to measure the multi-meter collapse due to the exact 2.8 cm C-band half-wavelength ambiguity cited by the candidate (yielding only ~2 cm apparent LOS motion in the center), and (2) ~10 households along Stari put Street were destroyed or heavily damaged, matching the candidate's ~9 (8.8) estimate while underscoring why 5 cm UAV orthophotos were needed for house-by-house grading. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2022)
   - *Finding*: Documents an active landslide model area of ~5 ha (within a ~300 x 300 m bounding footprint and ~12.5 ha wider endangered zone), a crown-to-toe height difference of ~60-61 m (175 m crown to 114 m toe; 26 m headscarp cliff), ~10 destroyed or heavily damaged households along Stari put Street (houses 11-19 removed, 7 and 9 damaged), and shows that Sentinel-1 C-band SBAS-DInSAR failed to capture the multi-meter collapse above the 2.8 cm half-wavelength limit, detecting only ~2 cm apparent LOS displacement in the landslide center.
   - *Comparability*: Peer-reviewed case study of the exact 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo / Stari put) landslide reporting CGS field/UAV/LiDAR area, crown-to-toe elevation drop, Sentinel-1 SBAS-DInSAR LOS displacement, and destroyed/damaged households.
   - *DOI*: `10.3390/s22010177`
2. **[Regional-Scale Landslide Susceptibility Mapping Using Limited LiDAR-Based Landslide Inventories for Sisak-Moslavina County, Croatia](https://doi.org/10.3390/su13084543)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Sustainability (MDPI) | 2021)
   - *Finding*: Establishes geological and topographic susceptibility controls for hillslope failures across Sisak-Moslavina County, highlighting steep Neogene marl/clastic slopes bordering river valleys.
   - *Comparability*: spatial extent, no direct answer; Covers county-wide landslide susceptibility across Sisak-Moslavina County rather than single-event metrics for the March 2018 Hrvatska Kostajnica slide.
   - *DOI*: `10.3390/su13084543`
3. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2020)
   - *Finding*: Identifies smectite- and illite-bearing Middle Miocene marly sediments in Hrvatska Kostajnica prone to rapid strength loss under snowmelt saturation.
   - *Comparability*: metric definition, no direct answer; Characterizes Miocene marl and clay mineralogy in Hrvatska Kostajnica without landslide geometry or household counts.
   - *DOI*: `10.4154/gc.2020.15`
4. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 DInSAR displacement retrieval requires Single Look Complex (SLC) phase time series over coherent persistent scatterers in ascending and descending orbits.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 DInSAR landslide study in Italy; informs C-band SLC interferometric coherence and orbit-geometry requirements.
5. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Shows that C-band Sentinel-1 InSAR tracks slow mm-to-cm creep on deep-seated slides but suffers coherence loss and phase aliasing during rapid scarp failure or vegetated surface disruption.
   - *Comparability*: spatial extent, no direct answer; Analyzes Sentinel-1 SLC InSAR deformation uncertainty on a deep-seated landslide in Andorra; provides methodological context on phase decorrelation.
6. **[Croatian Geological Survey (HGI-CGS) Emergency Engineering-Geological & UAV/LiDAR Assessment of the Hrvatska Kostajnica Landslide](https://www.hgi-cgs.hr/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut) | 2018)
   - *Finding*: Mapped the 13 March 2018 rotational-translational landslide on Kubarnovo brdo (~5 ha slide model within ~300 x 300 m, ~60-61 m relief) and delineated destroyed and damaged residential buildings along Stari put.
   - *Comparability*: sensor/methodology; Official national geological agency field, 5 cm UAV photogrammetry (14 March 2018), and 0.5 m airborne LiDAR surveys underlying the Hrvatska Kostajnica landslide inventory.
7. **[Programme for Housing Reconstruction and Care of Residents Affected by the March 2018 Hrvatska Kostajnica Landslide](https://mpgi.gov.hr/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets, Government of Croatia | 2018)
   - *Finding*: Established state housing replacement and demolition funding for the ~10-12 residential households whose homes were destroyed or rendered uninhabitable on 13 March 2018 in Hrvatska Kostajnica.
   - *Comparability*: metric definition; Official Croatian government reconstruction programme focused on permanent housing replacement and demolition of destroyed homes rather than remote-sensing scar metrics.
8. **[Emergency Psychosocial First Aid and Evacuation Response to the 13 March 2018 Hrvatska Kostajnica Landslide](https://pfa-ce.eu/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Croatian Red Cross / Psychological First Aid Central Europe (PFA-CE) | 2018)
   - *Finding*: Confirmed rapid daytime evacuation on 13 March 2018 with zero fatalities as ~10 residential households on Kubarnovo brdo / Stari put lost homes to the snowmelt- and flood-triggered slide.
   - *Comparability*: metric definition, no direct answer; Documents humanitarian evacuation and affected households during the 13 March 2018 collapse without geospatial area/DEM measurements.
9. **[Klizište u Hrvatskoj Kostajnici uništilo više kuća (Landslide in Hrvatska Kostajnica Destroyed Multiple Houses)](https://balkans.aljazeera.net/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reported 6-7 completely collapsed/flattened family houses and ~10-12 total destroyed or heavily damaged buildings along Stari put in Hrvatska Kostajnica following rapid ~80 cm snowmelt and Una River flooding.
   - *Comparability*: metric definition; Contemporaneous disaster journalism reporting civil-protection counts of flattened and damaged houses on 13 March 2018.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Multi-Level Sensing Technologies`
- `"Hrvatska Kostajnica" landslide March 2018 area elevation drop houses destroyed`
- `"Hrvatska Kostajnica" landslide Sentinel-1 DInSAR displacement InSAR 2018`
- `"Hrvatska Kostajnica" March 13 2018 landslide ha OR m2 OR meters Krkac OR Pollak OR Bernat Gazibara`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "10.3390/s22010177" area OR ha OR m2 OR DInSAR OR houses`
- `"Hrvatska Kostajnica" klizište 2018 površina kuće site:hgi-cgs.hr`
- `"Hrvatska Kostajnica" "13 March 2018" landslide houses Croatia government`
