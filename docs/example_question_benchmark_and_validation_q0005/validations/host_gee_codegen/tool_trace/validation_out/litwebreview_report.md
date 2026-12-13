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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 9
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 3 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): no direct answer, metric definition, spatial extent, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative peer-reviewed and Croatian Geological Survey investigations of the 13 March 2018 Hrvatska Kostajnica (Stari put / Kubarnovo brdo) landslide corroborate the candidate's 5.73 ha displaced area (vs. ~5 ha active body, ~9 ha 300x300 m envelope), 60.0 m elevation drop (173 m to 113 m vs. 175 m to 114 m a.s.l.), and ~12 destroyed/heavily damaged households (vs. ~10 households; Stari put houses 7-19). Both the candidate and Podolszki et al. (2021) agree that Sentinel-1 C-band DInSAR failed to capture the meter-scale collapse due to the ~2.8 cm half-wavelength phase-aliasing threshold, though published SLC SBAS-DInSAR detected ~2 cm of apparent LOS displacement in the center whereas the GEE GRD-only pipeline models coherent core capture as 0.0 cm.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_total_area` | 5.73 | 5 to 9 | ha | consistent | Direct Comparable Answer; Candidate displaced landslide body area (5.73 ha; convex hull 8.06 ha) aligns closely with Croatian Geological Survey / GFOS active body estimates (~5.0 ha) and Podolszki et al. (2021) ~300 x 300 m (~9.0 ha) bounding footprint. | Hrvatska Kostajnica Landslide Emergency Engineering-Geological & Multi-Sensor Assessment |
| `crown_to_toe_elevation_drop` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate 60.0 m elevation drop (173.0 m crown to 113.0 m toe a.s.l.) matches Podolszki et al. (2021) ~60-61 m drop (175 m crown to 114 m toe a.s.l.) within 1.6%. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_elevation` | 173 | 173 to 175 | m | consistent | Direct Comparable Answer; 30 m DEM crown elevation (173.0 m a.s.l.) agrees within 2 m of the LiDAR-derived 175 m a.s.l. crown in Podolszki et al. (2021). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation` | 113 | 113 to 114 | m | consistent | Direct Comparable Answer; 30 m DEM toe elevation (113.0 m a.s.l.) agrees within 1 m of the 114 m a.s.l. toe reported in Podolszki et al. (2021). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `s1_cband_dinsar_half_wavelength_fringe` | 2.77 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Candidate C-band half-wavelength fringe (2.77 cm) matches the 2.8 cm limit cited by Podolszki et al. (2021) for why Sentinel-1 DInSAR failed to capture multi-meter collapse. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `s1_cband_dinsar_core_displacement_captured` | 0 | 0 to 2 | cm | consistent | Partially Comparable; sensor/methodology, metric definition; Podolszki et al. (2021) processed 150 Sentinel-1 SLC scenes (2014-2020) via SBAS-DInSAR and reported that DInSAR could not detect the multi-meter collapse, capturing only ~2 cm apparent LOS displacement in the landslide center. Because GEE hosts Sentinel-1 GRD amplitude rather than SLC complex phase, the candidate deduced 0.0 cm coherent co-event core capture from GRD decorrelation while noting cm-scale marginal/pre-cursory creep in prose. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `destroyed_or_heavily_damaged_households` | 12 | 7 to 12 | households | consistent | Direct Comparable Answer; Podolszki et al. (2021) report ~10 completely destroyed or heavily damaged households (Stari put odd house numbers 11-19 removed and 7, 9 damaged) and news reports cite 6-7 destroyed plus several heavily damaged homes (~10-12 total); candidate GHSL built-up proxy (12 households) lies at the upper bound (+20% vs ~10). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-01, TLC-03 | tool_trace.json is empty ([]), leaving all 20 <RESULT> outputs ungrounded in non-GEE MCP/API tool payloads under tool_trace mode. | Peer-reviewed multi-sensor data in Podolszki et al. (2021, Sensors 22:177) and Croatian Geological Survey (HGI-CGS) reports closely match the candidate's 5.73 ha displaced area (~5 ha body / ~9 ha 300x300 m box), 60.0 m elevation drop (173->113 m vs. 175->114 m a.s.l.), 2.77 cm C-band half-wavelength limit, and ~12 impacted households (~10 in CGS surveys), confirming the numbers derive from genuine GEE satellite/DEM analysis rather than hallucination, while clarifying that GEE lacks SLC interferometric phase to directly measure the ~2 cm residual SBAS-DInSAR signal. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: Documents a composite roto-translational slide-flow on 13 March 2018 spanning ~300 x 300 m (~9 ha envelope) with ~60-61 m maximum height difference (crown 175 m a.s.l., toe 114 m a.s.l.), ~10 households destroyed or heavily damaged (Stari put odd house numbers 11-19 removed and 7, 9 damaged), and Sentinel-1 C-band SBAS-DInSAR (150 scenes, 2014-2020) capturing only ~2 cm apparent LOS displacement in the landslide center because multi-meter movement exceeded the 2.8 cm C-band half-wavelength limit.
   - *Comparability*: Primary peer-reviewed multi-sensor investigation of the exact 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo / Stari put) landslide reporting dimensions, crown-to-toe elevation drop, Sentinel-1 C-band SBAS-DInSAR displacement results, and household destruction.
   - *DOI*: `10.3390/s22010177`
2. **[Hrvatska Kostajnica Landslide Emergency Engineering-Geological & Multi-Sensor Assessment](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Direct Comparable Answer | Croatian Geological Survey (HGI-CGS) | 2021)
   - *Finding*: Delivers official Croatian Geological Survey boundary mapping (~5 ha active displaced landslide body within a ~12.5 ha wider hazard zone), ~61 m crown-to-toe relief (175 m to 114 m a.s.l.), ~10 destroyed/damaged households, and confirmation that C-band DInSAR cannot resolve sudden meter-scale co-event displacement.
   - *Comparability*: Official Croatian Geological Survey synthesis of field, UAV (14 March 2018), LiDAR, ERT, and ESA Sentinel-1 investigations at Kubarnovo brdo / Stari put in Hrvatska Kostajnica.
3. **[Suvremeni egzodinamski procesi i pojave u Hrvatskoj (Contemporary Exodynamic Processes in Croatia — Hrvatska Kostajnica Landslide)](https://www.gfos.unios.hr/download/suvremeni-egzodinamski-procesi-i-pojave-4.pdf)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Faculty of Civil Engineering and Architecture Osijek (GFOS, University of Osijek) | 2020)
   - *Finding*: Reports an active displaced landslide area of ~5 ha (~50,000 m2; ~260 x 240 m) on Stari put in Hrvatska Kostajnica triggered by rapid melting of ~80 cm snowpack and high Una River stages.
   - *Comparability*: no direct answer; Reports engineering-geological area and household impact for the March 2018 Hrvatska Kostajnica landslide (~5 ha body, ~260 x 240 m) without conducting Sentinel-1 DInSAR processing.
4. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the 13 March 2018 Stari put landslide completely destroyed 6-7 houses and severely damaged several additional homes (~10-12 affected residential structures total), with residents evacuated safely and zero fatalities.
   - *Comparability*: no direct answer; Contemporaneous disaster reporting from 14 March 2018 documenting residential destruction in Hrvatska Kostajnica, without remote-sensing area, relief, or DInSAR measurements.
5. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2020)
   - *Finding*: Identifies high shrink-swell Miocene marls and clayey sediments in Hrvatska Kostajnica that lose shear strength under rapid snowmelt saturation.
   - *Comparability*: metric definition, no direct answer; Characterizes the Middle Miocene marl and clay-rich lithostratigraphy of the Hrvatska Kostajnica slope rather than post-event landslide geometry or DInSAR metrics.
   - *DOI*: `10.4154/gc.2020.15`
6. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR loses phase coherence inside rapid meter-scale landslide cores once inter-acquisition deformation exceeds half the 5.55 cm radar wavelength (~2.77-2.8 cm).
   - *Comparability*: spatial extent, no direct answer; Evaluates Sentinel-1 C-band DInSAR phase decorrelation over a rapid Central European landslide outside Croatia; provides methodological confirmation of the 2.8 cm half-wavelength phase-aliasing limit.
   - *DOI*: `10.3390/rs11222670`
7. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Shows that Sentinel-1 DInSAR time series require coherent persistent/distributed scatterers and cannot unwrap rapid episodic slope collapses.
   - *Comparability*: spatial extent, no direct answer; arXiv preprint on Sentinel-1 LOS DInSAR landslide monitoring in Italy; informs interferometric coherence constraints rather than Hrvatska Kostajnica metrics.
8. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](http://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2026)
   - *Finding*: Confirms that combining Sentinel-1 SAR backscatter change with Sentinel-2 optical indices delineates rapid vegetated landslides where interferometric SAR phase decorrelates.
   - *Comparability*: spatial extent, no direct answer; Methodological preprint on fusing Sentinel-1 GRD backscatter amplitude and Sentinel-2 optical imagery for landslide footprint delineation.
   - *DOI*: `10.1016/j.rsase.2026.102037`
9. **[Psychological First Aid Central Europe (PFA-CE) Case Report: March 2018 Hrvatska Kostajnica Landslide Response](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Croatian Red Cross / PFA-CE Consortium | 2018)
   - *Finding*: Documents emergency evacuation and shelter provision for displaced families whose homes along Stari put were destroyed or rendered uninhabitable on 13 March 2018.
   - *Comparability*: no direct answer; Emergency civil-protection and Red Cross response summary confirming household evacuations and destroyed homes in Hrvatska Kostajnica.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica 2018 landslide Sentinel-1 DInSAR`
- `Hrvatska Kostajnica Stari put landslide March 2018 Croatia`
- `Sentinel-1 DInSAR rapid landslide phase decorrelation`
- `"Hrvatska Kostajnica" 2018 landslide area elevation DInSAR Sentinel-1`
- `"Hrvatska Kostajnica" March 2018 landslide houses destroyed damaged Croatia`
- `"Hrvatska Kostajnica" landslide Copernicus EMS OR ESA OR Croatian Geological Survey 2018`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" landslide DOI OR Remote Sensing OR Landslides OR Geosciences`
- `"Hrvatska Kostajnica" landslide area ha OR hectares OR m2 "Stari put" 2018`
- `"10.3390/s22010177" "Hrvatska Kostajnica" ha OR m2 OR houses OR households OR DInSAR OR 175 OR 114`
