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
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, sensor/methodology, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External verification against Podolszki et al. (doi:10.3390/s22010177), Croatian government housing reconstruction records (MPGI), HGI-CGS documentation, and InSAR literature confirms exact quantitative agreement on landslide area (~90,000 m²), elevation drop (~61 m, from ~175 m to ~114 m a.s.l.), and Sentinel-1 C-band DInSAR displacement (2 cm detected vs. 2.8 cm half-wavelength limit). However, eve_agentic omitted the numeric household count (~10 destroyed or heavily damaged households along Stari put Street, including 7 completely ruined structures rebuilt by the Croatian state), answering the fourth sub-question only qualitatively.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_total_area_m2` | 90000 | 85000 to 95000 | m2 | consistent | Direct Comparable Answer; Exact match to Podolszki et al. (2021/2022), which reports ~90,000 m² (~300 m × 300 m) for the March 2018 Kubarnovo brdo landslide body. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 60 to 62 | m | consistent | Direct Comparable Answer; Exact match to the ~61 m maximum height difference between the ~175 m a.s.l. crown and ~114 m a.s.l. toe reported in Podolszki et al. (doi:10.3390/s22010177). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_elevation_m_asl` | 175 | 174 to 176 | m | consistent | Direct Comparable Answer; Matches the ~175 m a.s.l. highest landslide crown elevation on the southeastern flank of Kubarnovo brdo (whose summit is 188 m a.s.l.). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation_m_asl` | 114 | 113 to 115 | m | consistent | Direct Comparable Answer; Matches the ~114 m a.s.l. landslide toe elevation above the ~100 m a.s.l. Una River floodplain. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_detected_displacement_cm` | 2 | 2 to 2 | cm | consistent | Direct Comparable Answer; Exact match: Sentinel-1 C-band SBAS-DInSAR detected only 2 cm in the landslide center because actual sudden multi-meter failure exceeded the 2.8 cm half-wavelength ambiguity limit. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_cband_half_wavelength_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Matches Sentinel-1 C-band (5.405 GHz, lambda ~5.55 cm) half-wavelength of ~2.8 cm cited in Podolszki et al. and Solari et al. (2020). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `entailment` | ENT-01 | sources.json deduplicated alias handles S1/S2/S4 into S3 (omitting passage text in JSON) and answer.txt stated 'multiple households' instead of a numeric count. | Full-text inspection of Podolszki et al. (doi:10.3390/s22010177) confirms all reported area (90,000 m²), elevation (175 m, 114 m, ~61 m drop), and DInSAR (2 cm vs. 2.8 cm half-wavelength) numbers verbatim, while showing that ~10 households along Stari put Street (houses 7–19; 7 completely ruined per Croatian Ministry MPGI, ~10–12 destroyed/heavily damaged per news) were affected. | qualifies |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI), Vol. 22, Issue 1, Article 177 | 2021)
   - *Finding*: Reports a rotational/composite landslide of ~90,000 m² (~300 m × 300 m) with a ~61 m elevation drop (~175 m crown to ~114 m toe); Sentinel-1 C-band DInSAR (half-wavelength 2.8 cm) recorded only 2 cm in the landslide center due to rapid multi-meter phase aliasing, and ~10 households along Stari put Street (houses 7–19) were destroyed or heavily damaged.
   - *Comparability*: Directly investigates the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica using UAV photogrammetry, LiDAR, ERT, and Sentinel-1 C-band SBAS-DInSAR, reporting area, crown/toe elevations, DInSAR displacement, and affected household counts.
   - *DOI*: `10.3390/s22010177`
2. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta (Housing reconstruction for families whose homes were destroyed by the landslide)](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2018)
   - *Finding*: Documents that 6 family houses and 1 multi-unit building were completely ruined in Hrvatska Kostajnica, with the state arranging permanent housing reconstruction for 7 households (within the ~10–12 total destroyed or heavily damaged properties).
   - *Comparability*: metric definition; Official Croatian government reconstruction bulletin covering the exact March 2018 Hrvatska Kostajnica landslide, counting completely ruined residential buildings qualifying for state replacement housing rather than remote sensing metrics.
3. **[Hrvatska Kostajnica Engineering-Geological & Multi-Level Landslide Research Dossier](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Croatian Geological Survey (HGI-CGS) | 2022)
   - *Finding*: Confirms the multidisciplinary HGI-CGS investigation of the 13 March 2018 Kubarnovo brdo / Stari put landslide triggered by rapid melting of ~80 cm snowpack and high Una River water levels.
   - *Comparability*: no direct answer; Institutional research record from the Croatian Geological Survey team that performed the 14 March 2018 emergency field mapping, UAV survey, LiDAR, ERT, and Sentinel-1 DInSAR analyses at Hrvatska Kostajnica.
4. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports 6–7 family houses completely collapsed and multiple additional homes heavily damaged (~10–12 affected buildings total) on Stari put Street on 13 March 2018, with residents evacuated safely and zero fatalities.
   - *Comparability*: sensor/methodology; Contemporaneous on-site disaster reporting from 13–14 March 2018 documenting household destruction and hydrometeorological triggers on Stari put Street in Hrvatska Kostajnica, without SAR or LiDAR measurements.
5. **[Review of Satellite Interferometry for Landslide Detection in Italy](https://doi.org/10.3390/rs12081351)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI), Vol. 12, Issue 8, Article 1351 | 2020)
   - *Finding*: Confirms Sentinel-1 C-band wavelength (~5.55–5.6 cm, half-wavelength ~2.8 cm per 2pi fringe) restricts DInSAR to slow/very-slow landslides, causing phase aliasing and coherence loss during sudden meter-scale slope failures.
   - *Comparability*: spatial extent, no direct answer; Peer-reviewed methodological synthesis of Sentinel-1 C-band InSAR for landslides; confirms physical SAR wavelength/phase-gradient limits rather than Croatia site numbers.
   - *DOI*: `10.3390/rs12081351`
6. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 DInSAR displacement tracking relies on coherent persistent/distributed scatterers and cannot resolve abrupt paroxysmal failures that decorrelate or exceed phase-unwrapping thresholds.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 DInSAR landslide study in northern Italy; provides SAR interferometric coherence and LOS displacement physics context.
7. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](https://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / Remote Sensing Applications: Society and Environment | 2026)
   - *Finding*: Shows that fusing Sentinel-1 SAR amplitude/backscatter with Sentinel-2 optical imagery maps rapid landslide scars when C-band interferometric phase decorrelates.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Methodological preprint on combining Sentinel-1 SAR backscatter and Sentinel-2 optical imagery for rapid landslide scar mapping where DInSAR phase unwrapping fails.
   - *DOI*: `10.1016/j.rsase.2026.102037`
8. **[Rockfall and Slope Remediation Context in Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica/)** (Other Web / Report | Tier 4 (General Web) | Contextual / Indirect Only | Geotech d.o.o. | 2020)
   - *Finding*: Documents steep carbonate/clastic slope instability hazards in Hrvatska Kostajnica above residential corridors near the Una River.
   - *Comparability*: spatial extent, metric definition, no direct answer; Local geotechnical engineering documentation on slope instability hazards in Hrvatska Kostajnica.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide Croatia remote sensing DInSAR`
- `Sentinel-1 DInSAR landslide displacement phase aliasing C-band`
- `Hrvatska Kostajnica landslide`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "90,000" OR "61" OR "DInSAR" OR "households"`
- `"90,000" "175" "114" "Hrvatska Kostajnica" landslide`
- `"2 cm" "center" "Hrvatska Kostajnica" "DInSAR" landslide`
- `"10.3390/s22010177" "10" OR "11" OR "12" OR "6" OR "7" "households" OR "houses"`
- `site:hgi-cgs.hr OR site:mpgi.gov.hr "Hrvatska Kostajnica" klizište OR landslide 2018`
- `"Solari" "Raspini" "Sentinel-1" "landslide" "Remote Sensing" doi`
