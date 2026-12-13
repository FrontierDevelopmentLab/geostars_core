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
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Broadly Consistent**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 8
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 4 | Contextual Only: 2 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): no direct answer, metric definition, sensor/methodology, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and agency/news records confirm that `answer.txt` reproduces verbatim excerpts from the authoritative Hrvatska Kostajnica case study (Podolszki et al., 2022, Sensors, DOI 10.3390/s22010177). Its reported ~60 m elevation drop (61 m from 175 m crown to 114 m toe), ~10 destroyed/heavily damaged households, ~300 x 300 m footprint, and Sentinel-1 C-band 2.8 cm DInSAR phase-aliasing failure are all corroborated, though passage-only retrieval omits the full paper's ~5 ha active-polygon figure and ~2 cm nominal LOS displacement reading.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `elevation_drop_m` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate Conclusions passage states '~60 m height difference', matching the full paper's 61 m drop from crown (~175 m a.s.l.) to toe (~114 m a.s.l.), while separately noting ~26-30 m main head-scarp height. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_damaged` | 10 | 10 to 12 | households | consistent | Direct Comparable Answer; Candidate passage reports 'multiple households (~10)' completely destroyed and heavily damaged, consistent with Podolszki et al. (2019, 2022), Croatian Red Cross, and Al Jazeera Balkans (~10-12 total affected houses, including 6 completely flattened). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_half_wavelength_limit_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Candidate accurately states Sentinel-1 C-band's 2.8 cm half-wavelength phase-unwrapping limit prevented capturing the sudden co-event collapse, though it omits the unretrieved ~2 cm nominal LOS displacement value recorded in the slide center. | Landslide in Hrvatska Kostajnica – collected data and analysis in progress |
| `landslide_bounding_area_ha` | 9 | 5 to 9 | ha | consistent | Partially Comparable; metric definition; Candidate gives approximate planar dimensions '~300 x 300 m' (9.0 ha bounding box) from Section 5 Conclusions, whereas the delineated active landslide polygon in the full study covers ~5 ha inside that 300 x 300 m footprint. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `compatibility` | CMP-02 | Candidate consists of raw concatenated retrieval passages from a single paper rather than a synthesized answer organized by sub-question. | Cross-checking against the full text of Podolszki et al. (2022, DOI 10.3390/s22010177) confirms `answer.txt` is verbatim passage retrieval from Sections 1, 2, 4, and 5 of that article, explaining why sections appear out of order and why metrics from unretrieved paragraphs/tables (~5 ha active polygon, 175 m to 114 m = 61 m elevation profile, ~2 cm apparent LOS displacement) are absent. | explains caveat |
| `compatibility` | CMP-04 | Sentinel-1 C-band DInSAR phase decorrelation above 2.8 cm prevented capturing rapid failure, and no numeric mm/cm LOS displacement value was stated inline in `answer.txt`. | Podolszki, Parwata, Shimizu et al. (2019) and Podolszki et al. (2022) confirm that multi-meter collapse on 13 March 2018 caused C-band interferometric phase aliasing (>2.8 cm half-wavelength), so SBAS-DInSAR only registered ~2 cm of apparent LOS shift in the active center plus rhythmic seasonal signals near the Una River. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://www.mdpi.com/1424-8220/22/1/177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: Reports the 13 March 2018 Kubarnovo brdo landslide spanned ~300 x 300 m (~5 ha active slide body within a ~500 x 500 m study area), dropped ~61 m from crown (~175 m a.s.l.) to toe (~114 m a.s.l.) (~60 m max height difference; ~26-30 m main scarp), destroyed or heavily damaged ~10 households, and exceeded Sentinel-1 C-band DInSAR's 2.8 cm half-wavelength phase-unwrapping limit during rapid collapse (registering only ~2 cm nominal LOS shift in the active zone alongside rhythmic seasonal variations).
   - *Comparability*: Primary peer-reviewed multi-sensor study of the 13 March 2018 Hrvatska Kostajnica landslide covering geometry, elevation drop, Sentinel-1 SBAS-DInSAR, and household damage.
   - *DOI*: `10.3390/s22010177`
2. **[Landslide in Hrvatska Kostajnica – collected data and analysis in progress](https://www.croris.hr/crosbi/publikacija/resolve/croris/677417)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Croatian Scientific Bibliography (CroRIS) / ISRM Proceedings | 2019)
   - *Finding*: Documents around ten houses destroyed/heavily damaged in March 2018 and demonstrates via Sentinel-1 SBAS-DInSAR that rapid multi-meter collapse exceeded the 2.8 cm half-wavelength threshold, leaving only ~2 cm of apparent LOS displacement in the landslide center and seasonal rhythmic signals near the Una River.
   - *Comparability*: Directly analyzes Sentinel-1 A/B SBAS-DInSAR displacement and drone mapping for the March 2018 Hrvatska Kostajnica landslide.
3. **[Landslide Kubarnovo Brdo – Stari Put in Hrvatska Kostajnica](https://www.croris.hr/crosbi/publikacija/resolve/croris/65706)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Croatian Scientific Bibliography (CroRIS) / 4th ReSyLAB | 2019)
   - *Finding*: Confirms activation on 13 March 2018 over an area of approximately 300 x 300 m, with a clearly visible main scarp ~285 m long and up to ~30 m high.
   - *Comparability*: no direct answer; Covers the exact 13 March 2018 Kubarnovo brdo – Stari put landslide geometry and scarp dimensions, without Sentinel-1 DInSAR metrics.
4. **[Hrvatski geološki institut (HGI-CGS) — Izvješća i istraživanja klizišta Hrvatska Kostajnica (Podolszki)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (HGI-CGS) | 2022)
   - *Finding*: Documents HGI-CGS rapid response and multi-year investigation of the Kubarnovo brdo – Stari put landslide (~300 x 300 m, ~60 m height difference, ~10 affected houses) under the EU Interreg IPA RESPONSa framework.
   - *Comparability*: no direct answer; Official national geological survey record of HGI-CGS emergency field/UAV surveys (14 March 2018), Interreg RESPONSa LiDAR acquisition (2021), and Hrvatska Kostajnica landslide publications.
5. **[PFA-CE / Croatian Red Cross — Emergency Response to the March 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | EU Civil Protection PFA-CE Consortium / Croatian Red Cross | 2018)
   - *Finding*: Confirms rapid evacuation and destruction/severe damage of roughly 10 residential households on 13 March 2018 during simultaneous snowmelt and Una River flooding.
   - *Comparability*: metric definition, no direct answer; Humanitarian and civil-protection consortium report verifying household destruction and evacuations during the 13 March 2018 landslide, without remote-sensing measurements.
6. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the 13 March 2018 landslide in Hrvatska Kostajnica destroyed or heavily damaged around ten houses with zero fatalities thanks to timely evacuation amid high Una River water levels.
   - *Comparability*: sensor/methodology, no direct answer; Contemporaneous news report from 14 March 2018 corroborating event date, Stari put location, triggering snowmelt/flooding, and number of destroyed/damaged houses.
7. **[Deep Learning for Rapid Landslide Detection using Synthetic Aperture Radar (SAR) Datacubes](https://arxiv.org/abs/2211.02869)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2022)
   - *Finding*: Highlights that Sentinel-1 C-band SAR interferometric coherence breaks down over rapid, large-displacement slope failures, motivating amplitude/coherence datacube approaches when DInSAR phase unwrapping aliases.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Methodological preprint on Sentinel-1 C-band SAR behavior over rapid landslides; contextualizes phase decorrelation in sudden slope failures.
8. **[Regional-Scale Landslide Susceptibility Mapping Using Limited LiDAR-Based Landslide Inventories for Sisak-Moslavina County, Croatia](https://doi.org/10.3390/su13084543)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Sustainability (MDPI) | 2021)
   - *Finding*: Demonstrates high landslide susceptibility in Miocene/deluvial hillslopes across Sisak-Moslavina County, Croatia, using LiDAR-derived inventories.
   - *Comparability*: spatial extent, metric definition, no direct answer; Regional Sisak-Moslavina County landslide susceptibility study providing geological and LiDAR inventory context around Hrvatska Kostajnica.
   - *DOI*: `10.3390/su13084543`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018`
- `Sentinel-1 DInSAR rapid landslide phase aliasing wavelength`
- `"Hrvatska Kostajnica" landslide March 2018 area elevation DInSAR Sentinel-1`
- `"10.3390/s22010177" Hrvatska Kostajnica landslide area houses DInSAR`
- `"Hrvatska Kostajnica" landslide March 2018 Croatian Geological Survey OR HGI-CGS OR Copernicus OR IFRC OR ReliefWeb houses destroyed`
- `"Hrvatska Kostajnica" landslide March 2018 Petley OR "Landslide Blog" OR news houses destroyed`
- `"Parwata" "Hrvatska Kostajnica" DInSAR displacement cm OR mm`
- `"Hrvatska Kostajnica" klizište OR landslide 2018 site:hgi-cgs.hr`
