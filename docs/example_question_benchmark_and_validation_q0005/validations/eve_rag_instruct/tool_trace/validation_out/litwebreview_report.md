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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 11
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 5 | Contextual Only: 5 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): sensor/methodology, metric definition, no direct answer, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative peer-reviewed, government, university, and media sources verify that the candidate answer accurately extracted the Hrvatska Kostajnica landslide's 300 × 300 m dimensions, 61 m elevation drop (175 m to 114 m a.s.l.), and Sentinel-1 C-band DInSAR rapid-displacement failure (>2.8 cm half-wavelength phase-aliasing limit) from Podolszki et al. (2021, DOI:10.3390/s22010177)—proving Step 1's TLC-03/04 flags stem from 200-char trace-log truncation rather than fabrication. However, multiplying 300 × 300 m (~90,000 m2) conflates the rectangular footprint with the ~5 ha (~50,000 m2) active landslide polygon, and incomplete RAG passage retrieval caused the answer to miss the published ~10–12 destroyed/heavily damaged households (6 destroyed, 4–6 heavily damaged).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact match: Podolszki et al. (2021) report crown at 175 m a.s.l. and toe at 114 m a.s.l., yielding a 61 m maximum height difference. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_elevation_m` | 175 | 175 to 175 | m | consistent | Direct Comparable Answer; Exact match with published LiDAR/UAV crown elevation (175 m a.s.l.). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation_m` | 114 | 114 to 114 | m | consistent | Direct Comparable Answer; Exact match with published LiDAR/UAV toe elevation near the Una River floodplain (114 m a.s.l.). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `landslide_bounding_dimension_m` | 300 | 240 to 300 | m | consistent | Direct Comparable Answer; Matches Podolszki et al. (~300 × 300 m) and GFOS Osijek (~260 × 240 m, 285 m scarp). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `landslide_area_m2` | 90000 | 50000 to 90000 | m2 | consistent | Partially Comparable; metric definition; Candidate computes ~90,000 m2 by multiplying the published 300 × 300 m bounding dimensions, whereas the irregular active landslide polygon in Podolszki et al. is ~5 ha (~50,000 m2; ~62,400 m2 in GFOS Osijek) inside a ~12.5 ha (125,000 m2) wider endangered zone. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_half_wavelength_threshold_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Exact match with Sentinel-1 C-band half-wavelength (λ/2 = 2.8 cm) cited by Podolszki et al. as the sudden-displacement threshold above which DInSAR could not resolve the rapid collapse. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-03, TLC-04 | Step 1 flagged TLC-03 (warn) and TLC-04 (fail) because `tool_trace.json` truncated `tool_result.content` at 200 characters mid-JSON, leaving all 11 prose numeric claims unmatched against the raw logged tool payload. | Podolszki et al. (2021, DOI:10.3390/s22010177) verbatim contains `300 × 300 m`, `175 m` crown, `114 m` toe, `61 m` height difference, `2.8 cm` Sentinel-1 half-wavelength limit, and `~500 m` distance to Una River deformations, proving the candidate synthesized real retrieved passages rather than hallucinating after an empty tool call, and that TLC-03/TLC-04 reflect trace-logging truncation. | explains caveat |
| `tool_trace` | TLC-01 | The candidate abstained on the exact household damage count, stating it was 'not explicitly quantified in the retrieved sources.' | External verification shows that both Podolszki et al. (2021) ('approximately ten' households) and Croatian DUZS / MPGI / HGI-CGS records (6 houses completely destroyed + ~4–6 heavily damaged = ~10–12 impacted households) DO quantify household losses; the RAG retrieval window missed the passage containing the count and did not issue a follow-up query. | qualifies |
| `claims` | CLM-02, FRM-01 | Steps 2 and 3 confirmed internal consistency of `300 × 300 m (~90,000 m2)` and `175 m - 114 m = 61 m`. | While `175 - 114 = 61 m` matches the LiDAR/UAV elevation drop in Podolszki et al. (2021) identically, multiplying `300 × 300 m` yields the 9 ha rectangular bounding box (`90,000 m2`) rather than the ~5 ha (`~50,000 m2`) irregular active landslide polygon. | qualifies |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI), Vol. 22, Issue 1, 177 | 2021)
   - *Finding*: Reports the March 13, 2018 rotational-to-composite landslide on Kubarnovo brdo with planar dimensions ~300 × 300 m (~5 ha active landslide body within a ~12.5 ha wider endangered zone), crown at 175 m a.s.l. and toe at 114 m a.s.l. (~61 m maximum height difference, ~30 m main scarp), ~10 households completely destroyed or heavily damaged, and confirms Sentinel-1 C-band SBAS-DInSAR could not resolve the sudden multi-meter failure exceeding λ/2 = 2.8 cm (detecting only minor ~2 cm / seasonal wider-area LOS shifts near the Una River ~500 m away).
   - *Comparability*: Primary peer-reviewed multi-sensor case study of the March 13, 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica covering landslide dimensions, LiDAR/UAV elevation drop, Sentinel-1 C-band SBAS-DInSAR displacement limits, and household impacts.
   - *DOI*: `10.3390/s22010177`
2. **[Klizište u Hrvatskoj Kostajnici (Emergency Geological & UAV Field Assessment)](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut — HGI-CGS) | 2018)
   - *Finding*: Documents immediate post-failure engineering-geological prospection and UAV photogrammetric mapping on Kubarnovo brdo / Stari put following rapid snowmelt (~80 cm snowpack) and high Una River stages.
   - *Comparability*: sensor/methodology; Official national geological survey rapid field and UAV reconnaissance of the March 13, 2018 Hrvatska Kostajnica landslide; does not include Sentinel-1 DInSAR processing.
3. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta u Hrvatskoj Kostajnici](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of Croatia (MPGI / MGIPU) | 2018)
   - *Finding*: Details the July 2018 Government of Croatia reconstruction and demolition program for destroyed and damaged family houses on Djed / Kubarnovo brdo hill, provisioning 6 reconstructed houses and 1 apartment for permanently displaced households.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government housing reconstruction record for the March 13, 2018 Hrvatska Kostajnica landslide; tracks state-provided permanent replacement housing units rather than remote-sensing parameters.
4. **[Suvremeni egzodinamski procesi i pojave — Klizište u Hrvatskoj Kostajnici (13. ožujka 2018.)](https://www.gfos.unios.hr/download/suvremeni-egzodinamski-procesi-i-pojave-4.pdf)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Faculty of Civil Engineering and Architecture Osijek (GFOS, University of Osijek) | 2019)
   - *Finding*: Estimates initial slide dimensions of ~260 × 240 m (~62,400 m2 footprint) with a 285 m long and ~30 m high main head scarp triggered by snowmelt infiltration and high Una River water levels, destroying roughly ten houses.
   - *Comparability*: sensor/methodology; University geotechnical synthesis of the March 13, 2018 Hrvatska Kostajnica landslide reporting initial field-reconnaissance dimensions without Sentinel-1 DInSAR analysis.
5. **[Emergency Psychosocial Support Response to the March 13, 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Croatian Red Cross / Psychological First Aid Central Europe (PFA-CE) | 2018)
   - *Finding*: Documents immediate evacuation and temporary hotel/private rehousing of displaced Hrvatska Kostajnica residents on March 13, 2018 with zero loss of life.
   - *Comparability*: no direct answer; Humanitarian response summary confirming March 13, 2018 emergency evacuations and zero fatalities without geodetic measurements.
6. **[Ovo je splet nesretnih okolnosti koji je pokrenuo strašno klizište tla u Hrvatskoj Kostajnici](https://www.tportal.hr/vijesti/clanak/ovo-je-splet-nesretnih-okolnosti-koji-je-pokrenuo-strasno-kliziste-tla-u-hrvatskoj-kostajnici-foto-20180314/print)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Tportal.hr (citing DUZS State Protection and Rescue Administration) | 2018)
   - *Finding*: Reports 6 family houses completely destroyed and 6 additional houses damaged (12 impacted structures total, often summarized as ~10–12 households) along Stari put street.
   - *Comparability*: sensor/methodology; Contemporary Croatian news report quoting DUZS civil-protection damage counts on Stari put street immediately after the March 13, 2018 failure.
7. **[Klizište u Hrvatskoj Kostajnici uništilo desetak kuća, premijer obećao pomoć](https://www.radio-banovina.hr/kliziste-u-hrvatskoj-kostajnici-unistilo-desetak-kuca-premijer-obecao-pomoc/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Radio Banovina | 2018)
   - *Finding*: Confirms roughly ten ('desetak') residential houses destroyed or severely damaged on Stari put in Hrvatska Kostajnica with no casualties.
   - *Comparability*: sensor/methodology; Regional Croatian news dispatch from the March 13, 2018 disaster scene documenting residential destruction.
8. **[How phase aliasing limits systematic space-borne DInSAR monitoring and failure forecast of alpine landslides](https://doi.org/10.1016/j.enggeo.2021.106094)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Engineering Geology | 2021)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR suffers phase aliasing and severe decorrelation whenever displacement gradients exceed λ/4 (1.4 cm) per pixel or λ/2 (2.8 cm) per fringe cycle during rapid pre-failure or catastrophic collapse.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 C-band DInSAR study explaining phase-aliasing failure on rapid slope movements; does not analyze Hrvatska Kostajnica.
   - *DOI*: `10.1016/j.enggeo.2021.106094`
9. **[Differential SAR Interferometry Using Sentinel-1 Imagery-Limitations in Monitoring Fast Moving Landslides: The Case Study of Cyprus](https://doi.org/10.3390/geosciences10060236)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geosciences | 2020)
   - *Finding*: Shows that sudden large landslide displacements triggered by heavy precipitation exceed C-band DInSAR phase-unwrapping thresholds and require coherence-loss or multi-sensor methods.
   - *Comparability*: spatial extent, no direct answer; Peer-reviewed study on Sentinel-1 C-band DInSAR decorrelation over fast-moving landslides in Cyprus; corroborates the SAR physics cited in the candidate answer.
   - *DOI*: `10.3390/geosciences10060236`
10. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Confirms Sentinel-1 DInSAR displacement time series require coherent persistent scatterers and gradual millimeter-to-centimeter evolution rather than sudden catastrophic collapse.
   - *Comparability*: spatial extent, no direct answer; arXiv preprint on Sentinel-1 LOS DInSAR time-series over slow persistent scatterers in Italy; provides methodological context on coherent vs. rapid incoherent slope motion.
11. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](http://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / Remote Sensing Applications: Society and Environment | 2026)
   - *Finding*: Illustrates amplitude/optical multi-modal landslide mapping for rapid slope failures where interferometric SAR phase unwrapping decorrelates.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; arXiv preprint on Sentinel-1 backscatter and Sentinel-2 optical fusion for rapid landslide detection where interferometric phase fails.
   - *DOI*: `10.1016/j.rsase.2026.102037`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Landslide DInSAR Sentinel-1 C-band phase aliasing rapid displacement`
- `"10.3390/s22010177" "Hrvatska Kostajnica" landslide area elevation DInSAR households`
- `"Hrvatska Kostajnica" landslide March 2018 houses OR households destroyed damaged area`
- `"Hrvatska Kostajnica" landslide 2018 Copernicus OR Red Cross OR IFRC OR geological survey`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "households" OR "houses" OR "destroyed" OR "DInSAR"`
- `"10.3390/s22010177" "Sentinel-1" "DInSAR" "wavelength" OR "2.8" OR "displacement"`
- `"Kubarnovo brdo" OR "Hrvatska Kostajnica" landslide area ha OR m2 OR meters "households" OR "houses"`
- `"mpgi.gov.hr" OR "vlada.gov.hr" "Hrvatska Kostajnica" klizište 2018 kuća OR obitelji`
- `"Multi-Level Sensing Technologies in Landslide Research" "six" OR "seven" OR "ten" OR "eleven" OR "twelve" "destroyed" OR "damaged"`
- `"hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici" OR "klizište u Hrvatskoj Kostajnici" površina OR ha OR kuća`
