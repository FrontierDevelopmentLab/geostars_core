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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 8
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): no direct answer, metric definition, spatial extent, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative Croatian Geological Survey research (Podolszki et al., 2021/2022, Sensors) directly validates the candidate GEE analysis: the active March 2018 Hrvatska Kostajnica landslide covered ~5 ha (vs 5.54 ha candidate), dropped ~60-61 m from ~175 m crown to ~114 m toe (vs 62.35 m GLO-30 and 60.00 m SRTM), and destroyed/heavily damaged ~10 households (vs 8.8 / ~9 GHSL equivalents). Published SBAS-DInSAR over 150 Sentinel-1 SLC scenes captured only ~2 cm of apparent displacement in the slide center due to C-band 2.8 cm half-wavelength aliasing over multi-meter movement—confirming the candidate's physical reasoning while reflecting GEE's lack of SLC phase data.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_total_area` | 5.54 | 4.5 to 6 | ha | consistent | Direct Comparable Answer; Candidate 10 m Sentinel-2 disturbed body area (5.54 ha) closely matches the ~5 ha (~300 x 300 m) active landslide body mapped via UAV/LiDAR by Podolszki et al. (2021/2022). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_glo30` | 62.35 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate crown-to-toe drop on 30 m Copernicus DEM (62.35 m, from ~177.7 m to ~115.3 m) agrees within ~2.2% of the published ~60-61 m crown-to-toe height difference (~175 m asl crown to ~114 m asl toe). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_srtm` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate SRTM crown-to-toe elevation drop (60.00 m) matches the published ~60-61 m height difference exactly. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `estimated_affected_households_ghsl` | 8.8 | 6 to 11 | households | consistent | Partially Comparable; metric definition, sensor/methodology; Candidate GHSL residential footprint estimate (~9 households / 8.8 house equivalents) aligns closely with the ~10 destroyed or heavily damaged households along Stari put Street documented in field and UAV surveys (6-11 across emergency and academic reports). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-04 | Candidate states GEE lacks Sentinel-1 SLC complex phase for C-band DInSAR and explains that multi-meter collapse exceeds the ~2.8 cm/fringe C-band unambiguous gradient and decorrelates. | Podolszki et al. (2021/2022, DOI: 10.3390/s22010177) processed 150 Sentinel-1A/B SLC scenes with SBAS-DInSAR and confirmed that only ~2 cm of apparent LOS displacement was captured in the landslide center despite multi-meter actual movement, specifically citing the 2.8 cm C-band half-wavelength limit and decorrelation. | confirms |
| `compatibility` | CMP-01, CMP-04 | Static 30 m DEMs measure crown-to-toe hillslope relief rather than post-event vertical subsidence (DoD), and GHSL 10 m rasters estimate exposed residential equivalents rather than field-inspected damage. | Podolszki et al. (2021/2022) explicitly define the landslide's maximum height difference from crown (~175 m asl) to toe (~114 m asl) as ~60-61 m (distinct from the ~26 m main scarp cliff), and report ~10 destroyed/heavily damaged houses along Stari put Street, confirming that the candidate's 60.0-62.35 m drop and ~8.8 household proxy match the published benchmarks remarkably well despite GEE's sensor constraints. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2021)
   - *Finding*: Reports an active rotational/composite landslide body of ~5 ha (~300 x 300 m within a ~12.5 ha endangered zone), crown-to-toe elevation drop of ~60-61 m (~175 m asl crown to ~114 m asl toe, with ~26 m main headscarp), ~10 households destroyed or heavily damaged along Stari put Street, and only ~2 cm of displacement captured by Sentinel-1 C-band DInSAR in the slide center despite multi-meter ground movement due to the 2.8 cm half-wavelength phase-gradient limit and decorrelation.
   - *Comparability*: Directly investigates the 13 March 2018 Kubarnovo brdo (Stari put) landslide in Hrvatska Kostajnica using UAV photogrammetry, LiDAR, ERT, and 150 Sentinel-1 C-band SBAS-DInSAR scenes, reporting all four target metrics.
   - *DOI*: `10.3390/s22010177`
2. **[Croatian Geological Survey Institutional Dossier: Dr. sc. László Podolszki — Landslide Investigations at Kubarnovo Brdo – Stara Cesta, Hrvatska Kostajnica](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2025)
   - *Finding*: Documents HGI-CGS emergency response and multi-year geotechnical/remote-sensing campaigns on the 13 March 2018 Kubarnovo Brdo – Stara Cesta landslide in Hrvatska Kostajnica.
   - *Comparability*: no direct answer; Official national geological survey dossier documenting emergency field mapping, UAV surveying, LiDAR, and DInSAR projects on the March 2018 Hrvatska Kostajnica landslide without tabulating all four numeric values inline.
3. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the 13 March 2018 afternoon landslide in Hrvatska Kostajnica, triggered by rapid snowmelt and high Una River water levels, destroyed or severely damaged roughly a dozen/ten residential houses and outbuildings with residents escaping prior to collapse.
   - *Comparability*: no direct answer; Immediate post-event news report (14 March 2018) covering residential destruction and hydrometeorological triggers in Hrvatska Kostajnica, without satellite DInSAR or geodetic area measurements.
4. **[Croatian Red Cross Emergency Psychosocial Support Deployment for the March 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | EU Civil Protection PFA-CE Consortium & Croatian Red Cross | 2018)
   - *Finding*: Confirms rapid evacuation and emergency sheltering of displaced households on 13 March 2018 following catastrophic house destruction on the slope above Hrvatska Kostajnica.
   - *Comparability*: metric definition, no direct answer; Documents affected families and emergency evacuation in Hrvatska Kostajnica on 13 March 2018 rather than remote-sensing area or DInSAR metrics.
5. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR loses interferometric coherence and underestimates rapid meter-scale landslide collapse once displacement exceeds the 2.8 cm half-wavelength gradient.
   - *Comparability*: spatial extent, no direct answer; Analyzes Sentinel-1 C-band DInSAR/PSI performance over a rapid Central European landslide in the Czech Republic; corroborates C-band phase aliasing and vegetated decorrelation limits.
   - *DOI*: `10.3390/rs11222670`
6. **[Sentinel-1 and Deep Learning for rapid landslide mapping](https://doi.org/10.5194/egusphere-egu23-16249)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | EGU General Assembly / Copernicus | 2023)
   - *Finding*: Supports using Sentinel-1 C-band GRD amplitude/backscatter changes over steep terrain to detect rapid landslide surface disruption where DInSAR coherence is lost.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Methodological conference study validating the use of Sentinel-1 GRD backscatter intensity change for rapid landslide scar detection when SLC phase decorrelates.
   - *DOI*: `10.5194/egusphere-egu23-16249`
7. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Highlights Sentinel-1 C-band InSAR sensitivity to slow mm-to-cm LOS motion alongside geometric and coherence constraints on vegetated mountain scarps.
   - *Comparability*: spatial extent, no direct answer; Examines Sentinel-1 InSAR scarp displacement fidelity on the El Forn landslide (Andorra); provides methodological context on InSAR LOS uncertainty.
8. **[WILD-SAM: Phase-Aware Expert Adaptation of SAM for Landslide Detection in Wrapped InSAR Interferograms](https://arxiv.org/abs/2604.14540v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2026)
   - *Finding*: Documents severe phase ambiguity and coherence loss when rapid landslide strain exceeds C-band wrapped interferometric fringe capacity.
   - *Comparability*: spatial extent, no direct answer; Addresses wrapped-phase ambiguity and coherence noise in InSAR landslide detection; contextual support for Step 1 physics findings.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Croatia`
- `Sentinel-1 C-band DInSAR landslide rapid displacement phase decorrelation`
- `Multi-level sensing Hrvatska Kostajnica landslide Croatia`
- `InSAR landslide`
- `"Hrvatska Kostajnica" landslide March 2018 area "Sentinel-1" OR "DInSAR" OR "InSAR"`
- `"Hrvatska Kostajnica" landslide 2018 area hectares OR m2 elevation drop houses destroyed`
- `"Hrvatska Kostajnica" landslide 2018 Copernicus EMS OR IFRC OR ReliefWeb OR Croatian Geological Survey`
- `"10.3390/s22010177" OR "Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica" exact numbers area elevation DInSAR households`
- `site:hgi-cgs.hr "Hrvatska Kostajnica" klizište OR landslide 2018`
