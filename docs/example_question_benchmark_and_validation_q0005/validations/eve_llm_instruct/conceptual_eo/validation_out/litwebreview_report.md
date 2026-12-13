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
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Inconclusive**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 7
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 2 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, no direct answer, metric definition, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative open-access literature (Podolszki et al., Sensors 2021/2022) and Croatian geological/civil-protection records directly establish all four requested metrics for the March 13, 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica: ~5 ha active area (within a 12.5 ha endangered zone), ~61 m elevation drop (175 m to 114 m a.s.l.), failure of Sentinel-1 C-band SBAS-DInSAR to capture sudden multi-meter slip beyond ~2 cm nominal LOS motion due to the 2.8 cm half-wavelength phase limit, and ~10–12 destroyed or heavily damaged households (6 destroyed, 6 severely damaged). Because `eve_llm_instruct` completely abstained, no candidate numbers are corroborated or falsified, but external evidence confirms Steps 1 and 3 caveats on Sentinel-1 SLC processing and C-band rapid-landslide decorrelation.

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-04 | C-band DInSAR (~2.8 cm/fringe) suffers phase aliasing and decorrelation over rapid meter-scale landslide mass movement, and Sentinel Hub / legacy SciHub do not serve ready-made DInSAR displacement maps. | Podolszki et al. (Sensors 2021/2022, DOI: 10.3390/s22010177) explicitly processed Sentinel-1A/B SLC scenes via SBAS-DInSAR and confirmed that sudden March 13, 2018 failure exceeded the 2.8 cm C-band half-wavelength limit, causing phase decorrelation so only ~2 cm nominal displacement was recorded in the core zone. | confirms |
| `compatibility` | CMP-01, CMP-03, CMP-04 | Candidate fallback conflates Sentinel Hub GRD / retired SciHub portals with ready-made DInSAR products and omits DEM/UAV/LiDAR datasets needed for area and elevation drop. | Published HGI-CGS investigations required multi-level fusion of UAV photogrammetry (5 cm orthophotos), high-resolution LiDAR DEMs (0.5 m grid), ERT profiles, and custom SBAS-DInSAR SLC processing because single-sensor C-band DInSAR alone could not resolve the ~61 m elevation drop or rapid co-failure slip. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: Documents an active landslide area of ~5 ha (~300 x 300 m within a 12.5 ha endangered zone), a ~61 m elevation drop from crown (175 m a.s.l.) to toe (114 m a.s.l.), ~10–12 destroyed or heavily damaged households along Stari put Street, and shows that Sentinel-1 C-band SBAS-DInSAR failed to capture sudden multi-meter failure due to the ~2.8 cm half-wavelength phase limit (recording only ~2 cm nominal LOS displacement).
   - *Comparability*: Directly investigates the March 13, 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica across all four target metrics (landslide area, elevation drop, Sentinel-1 C-band SBAS-DInSAR displacement, and affected households).
   - *DOI*: `10.3390/s22010177`
2. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovicky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR loses coherence and underestimates rapid landslide motion exceeding ~2.8 cm per revisit interval.
   - *Comparability*: spatial extent, no direct answer; Central European landslide case study demonstrating Sentinel-1 C-band DInSAR phase aliasing and temporal decorrelation during rapid slope failure rather than Hrvatska Kostajnica metrics.
   - *DOI*: `10.3390/rs11222670`
3. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Evaluates Sentinel-1 InSAR time-series fidelity against in-situ landslide monitoring and highlights SLC interferometric processing and phase noise constraints.
   - *Comparability*: spatial extent, no direct answer; Preprint evaluating Sentinel-1 SLC InSAR displacement fidelity and uncertainty on active deep-seated landslides; provides methodological context on SLC processing and scarp decorrelation.
4. **[Croatian Geological Survey (HGI-CGS) Engineering Geological Research Record — Kubarnovo Brdo Landslide, Hrvatska Kostajnica](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geoloski institut) | 2022)
   - *Finding*: Confirms official Croatian Geological Survey (HGI-CGS) engineering-geological mapping and multi-sensor investigation of the March 2018 Kubarnovo brdo–Stari put landslide.
   - *Comparability*: no direct answer; Official national geological survey bibliography and project record documenting HGI-CGS post-disaster field prospection, UAV/LiDAR, and multi-level monitoring at Kubarnovo brdo, Hrvatska Kostajnica.
5. **[Rockfall and Slope Hazard Remediation in Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Geotech Geotechnical Engineering Practice | 2019)
   - *Finding*: Documents steep carbonate/clastic slope instability, snowmelt/hydrological triggers, and civil engineering stabilization works in Hrvatska Kostajnica.
   - *Comparability*: metric definition, sensor/methodology; Geotechnical engineering report covering slope instability and remediation in Hrvatska Kostajnica along the Una River valley without Sentinel-1 DInSAR time-series.
6. **[Katastrofalan odron u Hrvatskoj, klizista aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the March 13, 2018 landslide on Stari put in Hrvatska Kostajnica destroyed or severely damaged roughly a dozen family houses following rapid melting of ~80 cm snowpack and Una River high water.
   - *Comparability*: sensor/methodology; Contemporaneous news report from March 14, 2018 directly corroborating event timing, ~80 cm snowmelt + Una River flood triggers, and destroyed/heavily damaged houses, without satellite DInSAR measurements.
7. **[Ovo je splet nesretnih okolnosti koji je pokrenuo strasno kliziste tla u Hrvatskoj Kostajnici](https://www.tportal.hr/vijesti/clanak/ovo-je-splet-nesretnih-okolnosti-koji-je-pokrenuo-strasno-kliziste-tla-u-hrvatskoj-kostajnici-foto-20180314/print)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Tportal.hr | 2018)
   - *Finding*: Confirms 6 houses completely destroyed and 6 severely damaged (12 total affected residential structures) during the March 13, 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: sensor/methodology; Contemporaneous Croatian civil-protection media report detailing household destruction (6 destroyed, 6 heavily damaged) in Hrvatska Kostajnica on March 13, 2018.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide March 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica 2018 landslide Croatia area displacement`
- `Sentinel-1 InSAR landslide decorrelation`
- `"Hrvatska Kostajnica" landslide March 2018 "Sentinel-1" DInSAR area displacement households`
- `"Hrvatska Kostajnica" landslide 2018 elevation drop area ha m2 houses destroyed damaged`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" landslide area elevation Sentinel-1 DInSAR households`
- `"10.3390/s22010177" "Hrvatska Kostajnica" area elevation DInSAR households`
- `Copernicus EMS OR "Croatian Geological Survey" OR "HGI" "Hrvatska Kostajnica" landslide March 2018`
- `site:vlada.gov.hr OR site:civilna-zastita.gov.hr OR site:copernicus.eu "Hrvatska Kostajnica" 2018`
