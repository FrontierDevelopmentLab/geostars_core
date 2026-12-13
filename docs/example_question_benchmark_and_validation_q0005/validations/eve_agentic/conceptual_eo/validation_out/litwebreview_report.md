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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 2 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): sensor/methodology, metric definition, spatial extent, no direct answer
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External peer-reviewed, geological survey, and news evidence strongly corroborates all reported numerical metrics (~90,000 m2 area, ~61 m drop from 175 m to 114 m asl, and ~2 cm Sentinel-1 C-band DInSAR central displacement), tracing them directly to Podolszki et al. (2021, Sensors). However, triangulation confirms the Step 1 and Step 3 caveats: the candidate omits the published household damage count (~10-12 homes, 6-7 completely demolished) by repeating only the abstract's 'multiple households' phrasing, and inherits a simplified '< lambda/2 (2.8 cm)' explanation of DInSAR phase-aliasing and decorrelation limits.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area_m2` | 90000 | 85000 to 95000 | m2 | consistent | Direct Comparable Answer; Exact match to the ~300 m x 300 m (~90,000 m2) active landslide body reported by Podolszki et al. (2021/2022). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Matches the ~60-61 m relief difference between crown (~175 m asl) and toe (~114 m asl) reported by Podolszki et al. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_elevation_m_asl` | 175 | 174 to 176 | m | consistent | Direct Comparable Answer; Exact match to the ~175 m asl crown elevation on southeastern Kubarnovo brdo. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation_m_asl` | 114 | 113 to 115 | m | consistent | Direct Comparable Answer; Exact match to the ~114 m asl landslide toe elevation (~14 m above the 100 m asl Una River). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_displacement_cm` | 2 | 1.8 to 2.2 | cm | consistent | Direct Comparable Answer; Exact match to the ~2 cm central displacement recorded by Sentinel-1 C-band SBAS-DInSAR in Podolszki et al. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_cband_half_wavelength_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Matches the 2.8 cm C-band half-wavelength figure cited in Podolszki et al. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-04 | Candidate oversimplifies DInSAR physics by stating DInSAR can never measure >lambda/2 (2.8 cm) in a single analysis rather than citing pixel-to-pixel unwrapping gradients (lambda/4 ~ 1.39 cm) and surface decorrelation. | Podolszki et al. (2021, Sensors) itself uses the simplified '< half wavelength (2.8 cm)' phrasing that the candidate reproduced, whereas SAR landslide studies (Fárová et al. 2019; Buono et al. 2025) confirm that spatial phase-gradient aliasing and coherence loss are the rigorous physical limits. | explains caveat |
| `compatibility` | CMP-03 | Candidate omits a specific numeric count of destroyed or heavily damaged households, stating only 'multiple households'. | While the abstract of Podolszki et al. (2021) says 'completely destroyed multiple households', the full text, Croatian Geological Survey (HGI-CGS 2018), and contemporary reports (Al Jazeera Balkans 2018) document ~10-12 destroyed or heavily damaged residential houses (6-7 demolished, ~5-6 rendered uninhabitable). | qualifies |
| `compatibility` | CMP-04 | Candidate omits the elevation dataset source and SAR orbit/coherence details needed over a compact 300 m x 300 m rapid landslide. | Podolszki et al. (2021) demonstrates that high-resolution LiDAR DEMs and UAV photogrammetry supplied the 175 m / 114 m terrain elevations because 150-scene Sentinel-1 SBAS-DInSAR alone could not resolve the rapid multi-meter failure. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: The March 13, 2018 rotational/composite landslide on Kubarnovo brdo spanned ~300 m x 300 m (~90,000 m2) from ~175 m asl crown to ~114 m asl toe (~61 m drop); Sentinel-1 C-band SBAS-DInSAR (half-wavelength 2.8 cm) recorded only ~2 cm in the landslide center due to rapid multi-meter slip, while ~10 households were destroyed or heavily damaged.
   - *Comparability*: Directly investigates the March 13, 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica, reporting exact area, crown/toe elevations, Sentinel-1 C-band DInSAR displacement, and household impacts.
   - *DOI*: `10.3390/s22010177`
2. **[Klizište u Hrvatskoj Kostajnici (Landslide in Hrvatska Kostajnica — Field Reconnaissance Report)](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2018)
   - *Finding*: Rapid snowmelt (~80 cm snowpack) and heavy rain triggered the catastrophic March 13, 2018 slope failure along Stari put in Hrvatska Kostajnica, destroying or severely damaging roughly 10-12 residential houses and infrastructure.
   - *Comparability*: sensor/methodology; Official national geological survey engineering-geological and UAV reconnaissance of the exact March 13, 2018 Hrvatska Kostajnica landslide, but does not report Sentinel-1 DInSAR displacement.
3. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: The March 13, 2018 Stari put landslide in Hrvatska Kostajnica completely demolished 6-7 houses and severely damaged several others (~10-12 households total), forcing emergency evacuations with zero fatalities.
   - *Comparability*: sensor/methodology, metric definition; Contemporary on-site news report of the March 13, 2018 Hrvatska Kostajnica landslide documenting building damage and evacuations without satellite DInSAR or geodetic DEM measurements.
4. **[Landslide risk management in Croatia: Current state](https://doi.org/10.35123/resylab_2019_40)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | 4th Regional Symposium on Landslides in the Adriatic-Balkan Region (ReSyLAB) | 2019)
   - *Finding*: Reviews institutional landslide risk management in Croatia highlighted by the March 2018 snowmelt-triggered Hrvatska Kostajnica disaster.
   - *Comparability*: spatial extent, no direct answer; National-scale landslide consortium review contextualizing the 2018 Croatian emergency response rather than reporting Hrvatska Kostajnica DInSAR or elevation metrics.
   - *DOI*: `10.35123/resylab_2019_40`
5. **[Regional-Scale Landslide Susceptibility Mapping Using Limited LiDAR-Based Landslide Inventories for Sisak-Moslavina County, Croatia](https://doi.org/10.3390/su13084543)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Sustainability (MDPI) | 2021)
   - *Finding*: Demonstrates high landslide susceptibility in Miocene marl/clastic hillslopes of Sisak-Moslavina County surrounding Hrvatska Kostajnica using LiDAR inventories.
   - *Comparability*: spatial extent, no direct answer; Covers county-wide landslide susceptibility across Sisak-Moslavina County (including Hrvatska Kostajnica) without single-event metrics for March 2018.
   - *DOI*: `10.3390/su13084543`
6. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Highlights how Sentinel-1 DInSAR displacement retrieval over landslides depends on coherent scatterers and ascending/descending LOS geometry relative to slope aspect.
   - *Comparability*: spatial extent, no direct answer; Methodological preprint on Sentinel-1 ascending/descending DInSAR landslide monitoring; informs LOS geometry and coherence caveats rather than Hrvatska Kostajnica metrics.
7. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Shows that C-band Sentinel-1 DInSAR underestimates rapid landslide movements due to phase-unwrapping aliasing (>lambda/4 per pixel) and vegetation/surface decorrelation.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 C-band DInSAR landslide study in Central Europe; explains phase-gradient aliasing and coherence loss on rapid slope failures.
   - *DOI*: `10.3390/rs11222670`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica March 2018 landslide Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide 2018 Croatia`
- `"Hrvatska Kostajnica" landslide March 2018 Sentinel-1 DInSAR area elevation`
- `"Hrvatska Kostajnica" March 2018 landslide houses destroyed damaged Croatia`
- `"Hrvatska Kostajnica" landslide 2018 Copernicus EMS OR "Croatian Geological Survey" OR ReliefWeb OR IFRC`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" DInSAR DOI OR MDPI OR Springer OR "Remote Sensing"`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" households OR houses "2 cm" OR "300"`
- `"Hrvatska Kostajnica" klizište 2018 "kuća" OR "objekata" "Hrvatski geološki institut" OR site:hgi-cgs.hr`
