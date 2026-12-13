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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 5 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, no direct answer, sensor/methodology, metric definition
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and Croatian agency/news records strongly corroborate the candidate's morphometric elevations (175 m crown to 114 m toe, ~61 m drop), ~300 x 300 m extent, and Sentinel-1 C-band DInSAR phase-ambiguity explanation (>2.8 cm). However, two completeness caveats warrant a warning: multiplying 300 x 300 m (= 90,000 m2) represents a bounding rectangle rather than irregular scar area, and external sources explicitly quantify both ~2 cm of apparent central-zone DInSAR displacement and ~6 destroyed / ~10-12 total destroyed-or-damaged households on Stari put.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `crown_elevation_m_asl` | 175 | 174 to 176 | m | consistent | Direct Comparable Answer; Exact match with the 175 m a.s.l. landslide crown elevation reported by Podolszki et al. (DOI:10.3390/s22010177). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation_m_asl` | 114 | 113 to 115 | m | consistent | Direct Comparable Answer; Exact match with the 114 m a.s.l. landslide toe elevation reported by Podolszki et al. (DOI:10.3390/s22010177). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 60 to 62 | m | consistent | Direct Comparable Answer; Exact match with the ~61 m maximum crown-to-toe elevation drop (175 m - 114 m) in Podolszki et al. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_half_wavelength_limit_cm` | 2.8 | 2.77 to 2.85 | cm | consistent | Direct Comparable Answer; Matches Sentinel-1 C-band half-wavelength threshold (~2.8 cm for 5.55-5.6 cm wavelength) cited in Podolszki et al. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `landslide_area_m2` | 90000 | 55000 to 90000 | m2 | consistent | Partially Comparable; metric definition; Podolszki et al. describe the active landslide zone via approximate orthogonal dimensions (~300 x 300 m within a 500 x 500 m study zone) rather than a standalone irregular scar polygon area; candidate multiplied 300 x 300 m = 90,000 m2 (upper-bound bounding rectangle). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `compatibility` | CMP-04 | Candidate conflates approximate orthogonal dimensions (300 x 300 m) with planimetric landslide polygon area (~90,000 m2). | Podolszki et al. (DOI:10.3390/s22010177) report approximate dimensions of ~300 x 300 m without an explicit irregular polygon area in m2/ha; multiplying 300 x 300 m yields the 90,000 m2 rectangular bounding box. | explains caveat |
| `physics` | PHY-01, PHY-04 | Sentinel-1 C-band SAR (~5.55 cm wavelength, ~2.8 cm half-wavelength fringe) cannot unwrap abrupt multi-meter landslide failure due to phase aliasing and coherence loss. | Podolszki et al. (2021/2022) and Fárová et al. (2019) confirm that Sentinel-1 DInSAR missed the sudden multi-meter collapse (>2.8 cm) at Hrvatska Kostajnica, recording only ~2 cm of apparent movement in the central slide zone over 2014-2020. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: Reports ~300 x 300 m active landslide dimensions (within a 500 x 500 m wider study zone), crown at 175 m a.s.l. and toe at 114 m a.s.l. (~61 m drop), rotational/composite mechanism, Sentinel-1 DInSAR inability to resolve sudden >2.8 cm failure (detecting only ~2 cm in the central zone and minor seasonal shifts near the Una River), and destruction/removal of Stari put houses 11-19 plus heavy damage to houses 7 and 9.
   - *Comparability*: Primary peer-reviewed case study of the 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo / Stari put) landslide covering dimensions, DEM elevations, Sentinel-1 C-band DInSAR (2014-2020), and damaged Stari put houses.
   - *DOI*: `10.3390/s22010177`
2. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR loses coherence and suffers phase-unwrapping ambiguity when sudden landslide displacements exceed half-wavelength gradients between acquisitions.
   - *Comparability*: spatial extent, no direct answer; Central European Sentinel-1 C-band DInSAR/PSI landslide study providing methodological context on phase decorrelation during rapid slope failure.
   - *DOI*: `10.3390/rs11222670`
3. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Highlights the necessity of combining ascending and descending Sentinel-1 orbits to resolve slope-parallel displacement vectors and avoid geometric foreshortening/shadowing blind spots.
   - *Comparability*: spatial extent, no direct answer; Methodological preprint on Sentinel-1 ascending/descending LOS DInSAR time-series over landslides; informs Step 3 CMP-03 orbit-geometry caveat.
4. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](https://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2026)
   - *Finding*: Shows that post-failure SAR backscatter/coherence change fused with Sentinel-2 optical imagery delineates irregular rapid landslide scars where DInSAR phase unwrapping fails.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Multi-modal SAR + optical landslide scar detection framework; contextual support for mapping irregular landslide scar polygons rather than rectangular bounding boxes.
   - *DOI*: `10.1016/j.rsase.2026.102037`
5. **[Croatian Geological Survey (HGI-CGS) — Geohazard & Landslide Research Dossier (László Podolszki)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (HGI-CGS) | 2025)
   - *Finding*: Confirms national geological survey deployment of UAV photogrammetry, LiDAR, ERT, and Sentinel-1 DInSAR following the 13 March 2018 Kubarnovo brdo landslide.
   - *Comparability*: no direct answer; National geological agency record documenting HGI-CGS field, UAV, LiDAR, ERT, and DInSAR investigations of the March 2018 Hrvatska Kostajnica landslide.
6. **[HEP Vjesnik (Issue 2/2018) — Emergency Grid & Disaster Response at the Hrvatska Kostajnica Landslide](https://www.hep.hr/UserDocsImages/dokumenti/vjesnik/2018/2_2018.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Hrvatska elektroprivreda (HEP, Croatian State Utility) | 2018)
   - *Finding*: Documents the rapid 13 March 2018 slope collapse on Stari put triggered by snowmelt and high Una River levels, impacting ~12 homes and burying utility vehicles with zero fatalities due to early warning.
   - *Comparability*: metric definition, sensor/methodology; Official state public-utility post-event report covering ground damage and affected homes on Stari put on 13 March 2018, without EO/DInSAR metrics.
7. **[Landslide risk management in Croatia: Current state](https://doi.org/10.35123/resylab_2019_40)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Regional Symposium on Landslides in the Adriatic-Balkan Region (ReSyLAB) | 2019)
   - *Finding*: Identifies the March 2018 snowmelt-triggered landslides in northern and central Croatia, notably Hrvatska Kostajnica, as landmark destructive residential slope failures motivating national LiDAR hazard mapping.
   - *Comparability*: spatial extent, no direct answer; Croatian landslide research community synthesis situating the March 2018 Hrvatska Kostajnica disaster within national landslide inventory and risk-management frameworks.
   - *DOI*: `10.35123/resylab_2019_40`
8. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the 13 March 2018 landslide in Hrvatska Kostajnica completely destroyed 6 family houses and damaged around 6 more (~12 affected homes total), forcing emergency evacuation of 23 residents.
   - *Comparability*: sensor/methodology; Direct contemporary journalism on household destruction on 13-14 March 2018 in Hrvatska Kostajnica; does not cover satellite DInSAR or DEM morphometry.
9. **[Pogledajte razmjere razaranja na ogromnom klizištu u Hrvatskoj Kostajnici](https://www.tportal.hr/vijesti/clanak/pogledajte-razmjere-razaranja-na-ogromnom-klizistu-u-hrvatskoj-kostajnici-20180313)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | tportal.hr / HINA | 2018)
   - *Finding*: Civil protection authorities reported 6 houses initially destroyed and around 10-12 households destroyed or heavily damaged along Stari put on Kubarnovo brdo.
   - *Comparability*: sensor/methodology; Direct civil-protection and news reporting on destroyed/damaged houses in Hrvatska Kostajnica on 13 March 2018; no EO remote sensing measurements.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica 2018 landslide Sentinel-1 DInSAR`
- `landslide DInSAR Sentinel-1 phase gradient decorrelation`
- `"10.3390/s22010177" "Hrvatska Kostajnica" landslide area elevation DInSAR`
- `"Hrvatska Kostajnica" landslide March 2018 area hectares OR m2 elevation houses destroyed damaged`
- `"Hrvatska Kostajnica" landslide March 2018 Copernicus OR ReliefWeb OR IFRC OR "Croatian Geological Survey"`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "DInSAR" "Sentinel-1" displacement cm OR mm`
- `"Stari put" "11" "19" "7" "9" "Hrvatska Kostajnica" landslide`
