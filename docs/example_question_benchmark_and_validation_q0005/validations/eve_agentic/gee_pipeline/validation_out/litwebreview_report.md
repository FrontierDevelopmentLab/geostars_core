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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 8
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, sensor/methodology, no direct answer, temporal span, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Cross-checking eve_agentic against peer-reviewed literature (Podolszki et al., 2021), Croatian government records (MPGI, HGI-CGS), InSAR preprints, and contemporaneous news confirms exact concordance on elevation drop (~61 m: 175 m crown to 114 m toe) and Sentinel-1 C-band DInSAR displacement (2 cm apparent LOS displacement, limited by the 2.8 cm half-wavelength threshold during multi-meter failure). However, partial retrieval from Podolszki et al. (2021) led eve_agentic to multiply the rough '~300 x 300 m' study dimensions into 90,000 m2 rather than reporting the ~5 ha (50,000 m2) LiDAR-mapped active landslide body, and to omit the explicit count of ~10 destroyed or heavily damaged households (6 destroyed and 6 damaged in initial police tallies; 7 families permanently rehoused by the state).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact match: Podolszki et al. (2021) report ~61 m maximum height difference (crown at 175 m a.s.l. to toe at 114 m a.s.l. in Section 2.1; ~60 m rounded in Section 5). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_elevation_m_asl` | 175 | 175 to 175 | m | consistent | Direct Comparable Answer; Exact match with highest part of landslide (crown) at 175 m a.s.l. in Podolszki et al. (2021). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation_m_asl` | 114 | 114 to 114 | m | consistent | Direct Comparable Answer; Exact match with lowest part of landslide (toe) at 114 m a.s.l. in Podolszki et al. (2021). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_captured_displacement_cm` | 2 | 2 to 2 | cm | consistent | Direct Comparable Answer; Exact match: Sentinel-1A/B C-band SBAS-DInSAR recorded only 2 cm apparent LOS displacement in the landslide center because actual multi-meter failure exceeded the 2.8 cm half-wavelength limit. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `landslide_active_area_m2` | 90000 | 50000 to 50000 | m2 | divergent | Direct Comparable Answer; Candidate multiplied the rough planar dimensions '~300 x 300 m' in Section 2.1 to claim 90,000 m2 (9 ha), overstating the LiDAR-delineated active landslide body area of ~5 ha (50,000 m2) reported in Section 4.6 of the same paper by +80% (while the broader endangered zone is ~12.5 ha / 125,000 m2). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `integrity` | INT-01 | Graph has no nodes because eve_agentic returned a non-code RAG prose summary with no Mermaid DAG or runnable GEE script. | Podolszki et al. (2021) and HGI-CGS (2021) show that characterizing the 2018 Hrvatska Kostajnica landslide required Sentinel-1 SLC SBAS-DInSAR interferograms, 5 cm emergency UAV orthophotos, 0.5 m airborne LiDAR DEMs, and municipal house damage surveys—datasets absent from GEE's amplitude-only COPERNICUS/S1_GRD archive. | explains caveat |
| `compatibility` | CMP-03 | Candidate omitted the numeric count of destroyed or heavily damaged households ('multiple households') and omitted DEM/orthophoto provenance. | External literature and official records provide the exact missing household figures: Podolszki et al. (2021) report ~10 households completely destroyed or heavily damaged (houses 11-19 removed and 7, 9 damaged along Stari put on 2020 NGA orthophotos), Sisak-Moslavina police reported 6 houses destroyed and 6 damaged on 14 March 2018 (Al Jazeera Balkans), and MPGI (2019) documented permanent state rehousing for 7 displaced families. | confirms |
| `compatibility` | CMP-04 | Step 3 flagged that '90,000 m2 (300 m x 300 m)' appeared to be a rectangular bounding-box approximation rather than a delineated landslide scar polygon, and noted phase-gradient/decorrelation nuances in the 2.8 cm C-band DInSAR limit. | Section 4.6 of Podolszki et al. (2021) directly confirms the Step 3 bounding-box suspicion: LiDAR-based landslide mapping yields an active landslide area of ~5 ha (~50,000 m2), proving 90,000 m2 came from multiplying the rough '~300 x 300 m' bounding dimensions in Section 2.1. Both Podolszki et al. (2021) and arXiv InSAR studies (2504.12306v1, 2311.01564v2) corroborate why C-band phase aliasing (>2.8 cm half-wavelength) and scarp decorrelation limited DInSAR to 2 cm apparent LOS displacement. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: The 13 March 2018 rotational-composite landslide on Kubarnovo brdo spanned ~300 x 300 m in rough planar extent with a LiDAR-delineated active landslide body of ~5 ha (~50,000 m2) and ~12.5 ha endangered zone, dropped ~61 m from 175 m to 114 m a.s.l. (26 m main scarp), recorded only 2 cm apparent LOS displacement in Sentinel-1 C-band DInSAR due to >2.8 cm half-wavelength aliasing/decorrelation during multi-meter failure, and completely destroyed or heavily damaged ~10 households.
   - *Comparability*: Primary peer-reviewed multi-sensor study of the 13 March 2018 Hrvatska Kostajnica landslide reporting planar dimensions (~300 x 300 m) and LiDAR-modeled active landslide area (~5 ha = 50,000 m2; endangered zone ~12.5 ha), elevation drop (~61 m from 175 m crown to 114 m toe), Sentinel-1 C-band SBAS-DInSAR displacement (2 cm apparent in center vs. 2.8 cm half-wavelength limit), and household impact (~10 destroyed or heavily damaged; houses 11-19 removed and 7, 9 damaged on Stari put).
   - *DOI*: `10.3390/s22010177`
2. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta (Housing provision for families whose houses were destroyed by the Hrvatska Kostajnica landslide)](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: One year after the 13 March 2018 Hrvatska Kostajnica landslide, the Croatian Ministry of Construction and Physical Planning documented permanent state rehousing for 7 families whose homes were destroyed, alongside 10 million HRK in municipal landslide remediation funding.
   - *Comparability*: metric definition; Official Croatian government reconstruction update on the 13 March 2018 Hrvatska Kostajnica landslide; directly corroborates permanent household loss (7 displaced families permanently rehoused by the state) without reporting remote-sensing geometry or DInSAR metrics.
3. **[Klizište u Hrvatskoj Kostajnici (Emergency Engineering-Geological and UAV Investigation)](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2021)
   - *Finding*: Following activation of the Hrvatska Kostajnica landslide on 13 March 2018 above Stara cesta, HGI-CGS specialists deployed with the State Protection and Rescue Administration (DUZS) for emergency engineering-geological mapping and UAV aerial surveying to map the failure scar and ongoing hazard.
   - *Comparability*: sensor/methodology, no direct answer; Institutional emergency response summary from the national geological research institute that conducted the 14 March 2018 field reconnaissance and UAV photogrammetry on Kubarnovo brdo / Stara cesta.
4. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Sisak-Moslavina Police Administration reported on 14 March 2018 that the 13 March afternoon landslide above Stari put in Hrvatska Kostajnica completely destroyed 6 family houses and damaged 6 additional houses (12 affected in total), with zero casualties thanks to timely evacuation amid Una River flood emergency measures.
   - *Comparability*: temporal span, sensor/methodology; Immediate post-event journalism (14 March 2018) quoting Sisak-Moslavina Police Administration damage counts for households on Stari put, prior to post-event UAV/LiDAR and Sentinel-1 DInSAR analyses.
5. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2020)
   - *Finding*: Samples from the 26 m main scarp of the Hrvatska Kostajnica landslide show Badenian-Sarmatian marls interlayered with weathered clayey limestones rich in high shrink-swell smectite clays, explaining multi-level slip surface formation under rapid snowmelt saturation.
   - *Comparability*: metric definition, no direct answer; Analyzes mineralogy, geochemistry, and stratigraphy of the 26 m head-scarp geological column at the March 2018 Hrvatska Kostajnica landslide rather than planar area, DInSAR LOS displacement, or household counts.
   - *DOI*: `10.4154/gc.2020.15`
6. **[Regional-Scale Landslide Susceptibility Mapping Using Limited LiDAR-Based Landslide Inventories for Sisak-Moslavina County, Croatia](https://doi.org/10.3390/su13084543)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Sustainability (MDPI) | 2021)
   - *Finding*: LiDAR-based inventories confirm high landslide susceptibility in Neogene marly and diluvial slope units of Sisak-Moslavina County including Hrvatska Kostajnica.
   - *Comparability*: spatial extent, no direct answer; County-scale LiDAR landslide susceptibility study across Sisak-Moslavina County providing regional geomorphological context rather than single-event metrics for 13 March 2018.
   - *DOI*: `10.3390/su13084543`
7. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Sentinel-1 C-band DInSAR reliably tracks slow coherent millimeter-to-centimeter slope creep over persistent scatterers, whereas rapid large-gradient displacements induce phase aliasing and loss of interferometric coherence.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 C-band DInSAR landslide study in Italy illustrating persistent-scatterer LOS deformation limits and phase coherence constraints.
8. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](http://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Sentinel-1 InSAR requires Single Look Complex (SLC) phase pairs and suffers decorrelation over rapidly deforming scarps, necessitating complementary high-resolution DEM or in-situ sensors.
   - *Comparability*: spatial extent, no direct answer; Evaluates Sentinel-1 SLC InSAR uncertainty and scarp decorrelation on deep-seated landslides (El Forn, Andorra), informing Step 3 DInSAR domain caveats.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica March 2018 landslide Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" March 2018 landslide area elevation drop DInSAR Sentinel-1 "10.3390/s22010177"`
- `"Hrvatska Kostajnica" landslide 13 March 2018 houses destroyed damaged Croatia government Copernicus EMS`
- `"Hrvatska Kostajnica" landslide 2018 Krkač OR Pollak OR Bernat Gazibara area hectares m2 houses`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "area" "175" "114" "houses" OR "households"`
- `"Hrvatska Kostajnica" klizište 2018 "Hrvatski geološki institut" OR "hgi-cgs.hr" OR "Ravnateljstvo civilne zaštite"`
- `"Hrvatska Kostajnica" landslide March 2018 site:hrt.hr OR site:vecernji.hr OR site:jutarnji.hr OR site:euronews.com OR site:abcnews.go.com`
