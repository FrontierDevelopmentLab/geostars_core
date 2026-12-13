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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 2 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, sensor/methodology, spatial extent, no direct answer
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and official Croatian records strongly corroborate every quantitative and physical claim in the geostars_litwebreview synthesis: ~5 ha active landslide area (within ~9 ha nominal box / ~12.5 ha endangered zone), ~61 m crown-to-toe elevation drop (175 m to 114 m a.s.l., ~26-30 m main scarp), ~2 cm Sentinel-1 C-band SBAS-DInSAR displacement (limited by ~2.8 cm half-wavelength aliasing), and ~10 destroyed or heavily damaged households (with 7 permanently state-rehoused families). External evidence also explains why GEE pipeline checks (INT-01, SAN-02, CMP-03) fail/warn on this prose-only arm: DInSAR SLC phase, post-event 0.5 m airborne LiDAR/UAV DEMs, and parcel damage inventories are not computable from standard public GEE catalogs alone.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `total_landslide_area_ha` | 5 | 5 to 5 | ha | consistent | Direct Comparable Answer; Exact match to the delineated active landslide body area (~5 ha / 50,000 m2 / 0.05 km2) in Podolszki et al. (2022); candidate also accurately distinguishes the ~9 ha nominal 300x300 m bounding box and ~12.5 ha broader endangered zone. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_to_toe_elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact match to the crown-to-toe height difference (175 m a.s.l. crown minus 114 m a.s.l. toe = 61 m, also summarized as ~60 m in Podolszki et al., 2022), while properly distinguishing the ~26-30 m main head scarp height confirmed by Grizelj et al. (2020). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_displacement_cm` | 2 | 2 to 2 | cm | consistent | Direct Comparable Answer; Exact match to the ~2 cm (0.02 m) LOS displacement captured by SBAS-DInSAR across 150 Sentinel-1A/B scenes (Dec 2014 - Jun 2020), accurately explained by C-band half-wavelength phase-aliasing (~2.8 cm) and catastrophic collapse decorrelation. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | 10 | 7 to 12 | households | consistent | Direct Comparable Answer; Directly matches '~10' destroyed and heavily damaged households in Podolszki et al. (2022) and 'desetak' (~10-12) in civil protection/media reports, while reconciling the 7 permanently state-rehoused families in MPGI (2019) and parcel-level NGA orthophoto counts along Stari put (5 demolished [11-19] + 2 structurally damaged [7,9]). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `integrity` | INT-01, SAN-02 | Steps 1 and 2 failed under gee_pipeline mode because geostars_litwebreview is a prose-only synthesis with an empty Mermaid DAG and no GEE dataset IDs. | External literature (Podolszki et al., 2022; MPGI, 2019) confirms that all four target quantities require non-GEE datasets: Sentinel-1 SLC interferometric phase (absent from GEE's GRD amplitude catalog), local post-event 5 cm UAV / 0.5 m airborne LiDAR DEMs, and parcel-level orthophoto/civil-protection records. | explains caveat |
| `compatibility` | CMP-03, CMP-04 | Step 3 warned on missing executable GEE pipeline steps (CMP-03) while passing domain physics coherence (CMP-04) for C-band DInSAR phase-aliasing and geometric scope disambiguation. | Podolszki et al. (2022), Kyriou & Nikolakopoulos (2018), and Buono et al. (2025) corroborate that C-band SAR (lambda ~5.6 cm) cannot unwrap rapid multi-meter collapse exceeding ~2.8 cm per pass, validating the candidate's physical explanation and explainability of why GEE GRD amplitude scripts cannot directly compute the ~2 cm SBAS-DInSAR figure. | confirms |
| `formulas` | MTH-01 | Step 4 verified the inline arithmetic expression 175 - 114 = 61 m. | Podolszki et al. (2022) reports the landslide crown at 175 m a.s.l. and toe at 114 m a.s.l. from the 0.5 m LiDAR DEM, confirming both endpoints and the 61 m (~60 m rounded) total elevation drop, distinct from the 26 m head scarp column in Grizelj et al. (2020). | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2022)
   - *Finding*: Establishes an active landslide body area of ~5 ha (within ~300x300 m bounding dimensions and ~12.5 ha endangered zone), a crown-to-toe elevation drop of ~61 m (~60 m rounded, 175 m to 114 m a.s.l.; main scarp ~26-30 m), ~2 cm LOS displacement captured by 150-scene Sentinel-1 C-band SBAS-DInSAR (2014-2020) due to ~2.8 cm half-wavelength phase aliasing during multi-meter collapse, and ~10 households destroyed or heavily damaged along Stari put Street.
   - *Comparability*: Primary peer-reviewed multi-sensor case study of the exact 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo / Stari put) landslide reporting UAV/LiDAR area, DEM crown-to-toe elevation drop, 150-scene Sentinel-1 SBAS-DInSAR displacement, and NGA orthophoto household destruction.
   - *DOI*: `10.3390/s22010177`
2. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Geologia Croatica | 2020)
   - *Finding*: Documents a 26 m geological column sampled directly on the exposed main head scarp of the March 2018 Hrvatska Kostajnica landslide, identifying Middle Miocene marls and clayey limestones rich in swelling smectite/illite/vermiculite clays saturated by rapid snowmelt.
   - *Comparability*: metric definition, sensor/methodology; Investigates the exposed main head scarp of the exact 13 March 2018 Hrvatska Kostajnica landslide using stratigraphic logging and mineralogy rather than full-body planimetric mapping or DInSAR.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Assessing the suitability of Sentinel-1 data for landslide mapping](https://doi.org/10.1080/22797254.2018.1444944)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | European Journal of Remote Sensing | 2018)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR (wavelength ~5.6 cm) suffers severe temporal/geometrical decorrelation and phase-unwrapping ambiguity when landslide displacement gradients exceed half a wavelength (~2.8 cm) per revisit.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 SAR interferometry study over rapid landslides in Greece; provides radar physics context for C-band DInSAR phase decorrelation rather than Hrvatska Kostajnica site metrics.
   - *DOI*: `10.1080/22797254.2018.1444944`
4. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Shows that Sentinel-1 DInSAR LOS time series reliably track slow millimeter-to-centimeter coherent deformation on persistent scatterers but lose phase continuity across rapid, incoherent slope collapses.
   - *Comparability*: spatial extent, no direct answer; arXiv preprint examining Sentinel-1 LOS DInSAR time-series constraints over an Alpine landslide; contextualizes persistent-scatterer coherence requirements.
5. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta (Hrvatska Kostajnica)](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: Confirms that the Government of Croatia permanently provided state-reconstructed housing (6 houses and 1 apartment) for 7 families from Hrvatska Kostajnica whose homes were destroyed in the March 2018 landslide, consistent with ~10 total destroyed and heavily damaged households.
   - *Comparability*: metric definition; Official Croatian Government reconstruction program counting permanently rehoused families (completely lost/uninhabitable primary residences) rather than total destroyed plus damaged structures.
6. **[Hrvatski geološki institut (HGI-CGS) — Inženjerskogeološka prospekcija klizišta Kubarnovo brdo – Stari put, Hrvatska Kostajnica (Izvješće 19/18 & Bibliografija)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2025)
   - *Finding*: Confirms immediate post-failure HGI-CGS field prospection and UAV photogrammetric mapping of the Kubarnovo brdo – Stari put landslide on 14 March 2018 followed by multi-year LiDAR, DInSAR, and ERT monitoring.
   - *Comparability*: no direct answer; National geological research institute dossier documenting emergency field prospection, UAV/LiDAR campaigns, and institutional reports on the March 2018 Hrvatska Kostajnica landslide.
7. **[Katastrofalan odron u Hrvatskoj: Klizište u Hrvatskoj Kostajnici uništilo desetak kuća](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans / Civil Protection Crisis Headquarters Coverage | 2018)
   - *Finding*: Reports that the 13 March 2018 afternoon landslide on Stari put Street in Hrvatska Kostajnica—triggered by rapid melting of ~80 cm of winter snow and high Una River flood levels—destroyed or heavily damaged around ten ('desetak', ~10-12) family houses with zero fatalities thanks to timely evacuation.
   - *Comparability*: sensor/methodology; Contemporaneous on-site emergency reporting from 13-14 March 2018 providing ground-truth civil protection damage counts and hydro-meteorological triggers rather than geodetic DEM/InSAR measurements.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1`
- `Hrvatska Kostajnica landslide Croatia`
- `Sentinel-1 DInSAR rapid landslide displacement phase unwrapping decorrelation`
- `"Podolszki" "Hrvatska Kostajnica" "175" "114" "5 ha" "2 cm" "Sentinel-1"`
- `"Hrvatska Kostajnica" landslide March 2018 houses destroyed Copernicus OR ReliefWeb OR NASA OR EGU`
- `"Hrvatska Kostajnica" klizište 2018 "Stari put" mpgi.gov.hr OR hgi-cgs.hr OR vlada.gov.hr`
- `"PMC8749565" OR "10.3390/s22010177" "150" "2 cm" "Stari put" "10"`
- `"mpgi.gov.hr" "Hrvatska Kostajnica" "7 obitelji" OR "obitelji čije su kuće stradale zbog klizišta"`
- `site:hgi-cgs.hr "Hrvatska Kostajnica" OR "Podolszki"`
- `"Hrvatska Kostajnica" landslide 2018 site:geotech.hr OR site:mdpi.com/1424-8220/22/1/177`
