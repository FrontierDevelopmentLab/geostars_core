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

- **Validation Status** [(?)](# "Validation Status: Overall Step 8 status aggregated from LIT-01..07 checks (PASS, WARN, FAIL, or SKIP)."): `FAIL`
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Contradicted**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 6
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 2 | Contextual Only: 2 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): no direct answer, spatial extent, metric definition
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative peer-reviewed and Croatian government sources (Podolszki et al., 2022; MPGI, 2019; HGI-CGS, 2018) establish that the 13 March 2018 Hrvatska Kostajnica landslide on Kubarnovo brdo covered ~5 ha (~12.5 ha endangered zone), dropped 61 m from crown (175 m a.s.l.) to toe (114 m a.s.l.) with a ~26-30 m head scarp, destroyed or heavily damaged ~6-12 houses (7 state-rehoused households), and exceeded Sentinel-1 C-band DInSAR's 2.8 cm half-wavelength threshold (~2 cm localized SBAS displacement, multi-meter failure decorrelated). In contrast, eve_gee_codegen_instruct emitted zero citations and zero executed results, crashing on a fabricated 'OSM/building_footprints' GEE asset while hardcoding a misplaced ~349 ha box, static 2000 SRTM minus 100 m, and a zeroed-out S1_GRD placeholder.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area_ha (hardcoded script polygon vs. published area)` | 349 | 5 to 12.5 | ha | contradictory | Direct Comparable Answer; Candidate script crashed before emitting <RESULT>, and its hardcoded placeholder polygon ([16.52-16.54 E, 45.20-45.22 N]) spans ~349 ha south of the Una River in Bosnia and Herzegovina—roughly 70x larger than the actual ~5 ha landslide body (12.5 ha endangered zone) on Kubarnovo brdo. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_displacement_cm (zeroed GRD placeholder vs. Sentinel-1 SBAS-DInSAR)` | 0 | 1.5 to 2.8 | cm | divergent | Direct Comparable Answer; Candidate multiplies Sentinel-1 GRD VV backscatter by 0.0 (which lacks interferometric phase). Published Sentinel-1 C-band SBAS-DInSAR captured ~2 cm localized displacement and demonstrated that the sudden multi-meter collapse exceeded the 2.8 cm C-band half-wavelength limit due to phase decorrelation. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `citations` | CIT-01 | Zero DOIs, arXiv IDs, URLs, or author-year citations were provided in answer.txt or sources.json. | Authoritative post-event remote sensing and government records (Podolszki et al., 2022, DOI: 10.3390/s22010177; MPGI 2019; HGI-CGS 2018) are publicly available and required to answer household damage, UAV/LiDAR elevation drop (61 m), and C-band DInSAR decorrelation. | confirms |
| `entailment` | ENT-01, ENT-02, ENT-03 | Candidate emitted an unexecuted/failing GEE script with hallucinated asset 'OSM/building_footprints', an arbitrary ~349 ha bounding box, static 2000 SRTM minus 100 m, and S1_GRD multiplied by 0.0. | Podolszki et al. (2022) and Xu et al. (arXiv:2001.00769) confirm that GEE S1_GRD contains only ground-range amplitude (no SLC interferometric phase), that even true SLC C-band DInSAR decorrelates above the 2.8 cm half-wavelength limit during rapid failure, and that pre-2018 static SRTM cannot measure a March 2018 elevation drop. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: The 13 March 2018 landslide on Kubarnovo brdo covered ~5 ha (~300 x 300 m, within a ~12.5 ha endangered zone), spanned a 61 m total elevation drop from 175 m a.s.l. (crown) to 114 m a.s.l. (toe) with up to ~26-30 m scarp drop, and destroyed/heavily damaged ~6-12 houses. Sentinel-1 C-band DInSAR could not capture the sudden multi-meter collapse because rapid movements exceeded the 2.8 cm half-wavelength threshold (causing decorrelation), recording only ~2 cm localized displacement in time-series analysis.
   - *Comparability*: Directly investigates the 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo) landslide using UAV photogrammetry, 2021 LiDAR, ERT, and 150 Sentinel-1 C-band DInSAR scenes (Dec 2014 - Jun 2020), reporting area, elevation drop, DInSAR displacement limits, and household destruction.
   - *DOI*: `10.3390/s22010177`
2. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta (Housing provision for families whose houses were destroyed by the landslide)](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Direct Comparable Answer | Ministry of Physical Planning, Construction and State Assets, Republic of Croatia (MPGI) | 2019)
   - *Finding*: Seven households in Hrvatska Kostajnica (renovating 6 state houses and 1 apartment) were permanently rehoused by the Government of Croatia following the destruction and severe damage of residential houses on 13 March 2018.
   - *Comparability*: Official Croatian government bulletin documenting permanent state rehousing of households whose homes were destroyed or heavily damaged in the 13 March 2018 Hrvatska Kostajnica landslide.
3. **[Klizište u Hrvatskoj Kostajnici (Landslide in Hrvatska Kostajnica)](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut - HGI-CGS) | 2018)
   - *Finding*: Following activation of the Hrvatska Kostajnica landslide on 13 March 2018, HGI-CGS and the National Protection and Rescue Directorate (DUZS) conducted immediate field reconnaissance and UAV aerial mapping.
   - *Comparability*: no direct answer; Official rapid field reconnaissance and aerial survey bulletin for the 13 March 2018 Hrvatska Kostajnica landslide; confirms event timing, location, and emergency UAV/geological survey deployment.
4. **[InSAR Phase Denoising: A Review of Current Technologies and Future Directions](http://arxiv.org/abs/2001.00769v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / IEEE Geoscience and Remote Sensing Magazine | 2020)
   - *Finding*: DInSAR deformation retrieval depends on complex interferometric phase denoising and unwrapping; severe surface disruption or rapid displacement gradients exceeding the Nyquist phase rate induce coherence loss and unwrapping failure.
   - *Comparability*: spatial extent, no direct answer; Methodological review of InSAR interferometric phase processing; explains why DInSAR requires complex SLC phase data rather than GRD backscatter and breaks down under steep phase gradients and decorrelation.
   - *DOI*: `10.1109/mgrs.2019.2955120`
5. **[Rockfall Remediation Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Geotech d.o.o. Geotechnical Engineering Assessment | 2019)
   - *Finding*: Documents slope instability and geotechnical remediation works in Hrvatska Kostajnica following the March 2018 hydro-meteorological slope failures.
   - *Comparability*: metric definition, no direct answer; Geotechnical engineering documentation of slope instability and rockfall hazards along the Djed / Hrvatska Kostajnica escarpment activated in March 2018.
6. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH (Catastrophic landslide in Croatia, landslides also activated in BiH)](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the 13 March 2018 landslide on Stari put in Hrvatska Kostajnica destroyed or heavily damaged roughly 6 to 12 residential structures following rapid melt of ~80 cm of snow and Una River flooding, with zero human fatalities.
   - *Comparability*: metric definition; Contemporaneous news report from 14 March 2018 directly reporting residential house destruction and evacuations on Stari put street in Hrvatska Kostajnica, without remote-sensing area or DInSAR metrics.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica March 2018 landslide Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide 2018 Croatia`
- `Kubarnovo brdo Hrvatska Kostajnica landslide`
- `Sentinel-1 InSAR landslide monitoring rapid deformation`
- `"Hrvatska Kostajnica" March 2018 landslide "Sentinel-1" DInSAR area elevation drop`
- `"Hrvatska Kostajnica" landslide 2018 area hectares OR m2 elevation displacement households destroyed`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" landslide DOI OR mdpi OR Remote Sensing OR Landslides`
- `"vlada.gov.hr" "Hrvatska Kostajnica" klizište 2018 OR kuće`
