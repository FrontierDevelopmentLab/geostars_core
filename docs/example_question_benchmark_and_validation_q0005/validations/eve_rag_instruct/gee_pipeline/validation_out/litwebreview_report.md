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
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Partially Consistent**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 10
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 6 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, spatial extent, temporal span, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Cross-checking eve_rag_instruct against full-text peer-reviewed, institutional, preprint, and news evidence (led by Podolszki et al., 2021/2022, DOI:10.3390/s22010177) shows partial consistency bounded by RAG chunk truncation. Elevation drop (~61 m from 175 m crown to 114 m toe) and the >2.8 cm C-band half-wavelength DInSAR decorrelation mechanism are accurately reported, whereas multiplying rough ~300 × 300 m bounding dimensions into ~90,000 m² (9 ha) overstates the LiDAR/ERT-modeled active landslide area (~5 ha = 50,000 m²) by 80% (confirming Step 3 CMP-04). Moreover, Sections 3.1–3.2 and 5 of the same cited paper—corroborated by Croatian civil protection and media reports—explicitly provide the two numbers omitted by the candidate: only 2 cm of LOS displacement was captured by Sentinel-1 SBAS-DInSAR in the landslide center, and ~10 households (including Stari put odd numbers 11–19 demolished/removed and 7, 9 damaged) were destroyed or heavily damaged.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area_m2` | 90000 | 50000 to 50000 | m2 | divergent | Direct Comparable Answer; Candidate multiplied rough bounding dimensions from Section 2.1 (~300 x 300 m) to infer ~90,000 m2 (9 ha), overestimating the LiDAR/ERT-modeled active landslide area reported in Section 4.6 (~5 ha = 50,000 m2; endangered zone ~12.5 ha) by +80%. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact agreement with Section 2.1 (~61 m maximum height difference from 175 m a.s.l. crown to 114 m a.s.l. toe; rounded to ~60 m in Section 5). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_elevation_m_asl` | 175 | 175 to 175 | m | consistent | Direct Comparable Answer; Exact match to published landslide crown elevation (175 m above sea level). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation_m_asl` | 114 | 114 to 114 | m | consistent | Direct Comparable Answer; Exact match to published landslide toe elevation (114 m above sea level). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_half_wavelength_threshold_cm` | 2.8 | 2.8 to 2.8 | cm | consistent | Direct Comparable Answer; Matches the Sentinel-1 C-band half-wavelength limit (2.8 cm) cited in Sections 3.1 and 4.2; however, candidate omitted the actual 2 cm LOS displacement detected in the landslide center (Section 3.1). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `integrity` | INT-01, CMP-02 | Candidate arm (eve_rag_instruct) supplied a prose RAG answer with no Mermaid DAG or runnable GEE code under gee_pipeline mode. | ESA Sentinel-1 specifications (SentiWiki) and Podolszki et al. (2021/2022) show why a pure GEE pipeline cannot reproduce all four sub-questions natively: GEE hosts Sentinel-1 GRD amplitude rather than SLC complex phase needed for SBAS-DInSAR, and the 5 ha area, 61 m drop, and ~10 destroyed households rely on local UAV/LiDAR DEMs and post-disaster orthophoto/civil-protection inventories. | explains caveat |
| `compatibility` | CMP-04 | Step 3 warned that multiplying rough planar dimensions ('300 x 300 m') to state '~90,000 m2' assumes a rectangular footprint and likely overestimates the irregular landslide scar area. | Full-text inspection of Section 4.6 of Podolszki et al. (DOI:10.3390/s22010177) directly confirms Step 3's warning: the LiDAR/ERT-modeled active landslide body is ~5 ha (~50,000 m2, with ~12.5 ha endangered zone), making the candidate's ~90,000 m2 (9 ha) square-box calculation an 80% overestimate. | confirms |
| `compatibility` | CMP-03 | Step 3 flagged that partial RAG chunk retrieval ('###Study Area') caused missing quantitative details, notably leaving destroyed/damaged households unquantified. | Sections 3.1, 3.2, and 5 of the same cited paper (DOI:10.3390/s22010177), alongside Al Jazeera Balkans and Tportal.hr reports, explicitly supply both missing numbers: 2 cm LOS displacement captured by Sentinel-1 DInSAR in the landslide center, and ~10 households completely destroyed or heavily damaged (odd house numbers 11–19 removed and 7, 9 damaged along Stari put Street). | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2021)
   - *Finding*: Reports ~300 x 300 m rough planimetric dimensions in Section 2.1 alongside a LiDAR/ERT-modeled active landslide area of ~5 ha (~50,000 m2, within a ~12.5 ha endangered zone) in Section 4.6; ~61 m (~60 m) crown-to-toe elevation drop (175 m to 114 m a.s.l.); only 2 cm LOS displacement captured in the landslide center by SBAS-DInSAR across 150 Sentinel-1A/B scenes (Dec 2014–Jun 2020) due to the 2.8 cm C-band half-wavelength limit vs. multi-meter actual collapse; and ~10 households completely destroyed or heavily damaged along Stari put Street (odd numbers 11–19 removed, 7 and 9 damaged).
   - *Comparability*: Primary peer-reviewed case study (published online Dec 2021, Vol. 22 Issue 1 Jan 2022) directly answering all four sub-questions for the 13 March 2018 Hrvatska Kostajnica landslide.
   - *DOI*: `10.3390/s22010177`
2. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Geologia Croatica | 2020)
   - *Finding*: Documents a 26 m exposed main-scarp section in Sarmatian/Badenian marls and clayey limestones rich in high shrink-swell clay minerals (smectite, illite) that facilitated rapid multi-surface sliding during March 2018 snowmelt.
   - *Comparability*: metric definition, no direct answer; Examines the 26 m vertical geological column exposed at the March 2018 Hrvatska Kostajnica main scarp, confirming lithological controls without reporting total area, DInSAR LOS displacement, or household counts.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Regional-Scale Landslide Susceptibility Mapping Using Limited LiDAR-Based Landslide Inventories for Sisak-Moslavina County, Croatia](https://doi.org/10.3390/su13084543)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Sustainability (MDPI) / Croatian Geological Survey | 2021)
   - *Finding*: Confirms elevated landslide susceptibility on Neogene marly hillslopes in Sisak-Moslavina County surrounding Hrvatska Kostajnica.
   - *Comparability*: spatial extent, no direct answer; Provides county-scale LiDAR susceptibility context across Sisak-Moslavina County rather than site-specific morphometry for the 2018 Hrvatska Kostajnica failure.
   - *DOI*: `10.3390/su13084543`
4. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR tracks coherent slow persistent-scatterer motion along LOS but loses phase continuity when rapid slope displacements exceed half-wavelength gradients.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 C-band DInSAR landslide case study in Italy; informs interferometric coherence and phase-wrapping limits rather than Hrvatska Kostajnica metrics.
5. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Shows that Sentinel-1 Single Look Complex (SLC) phase interferometry requires subsurface/geophysical integration because rapid scarp failures cause interferometric decorrelation.
   - *Comparability*: spatial extent, no direct answer; Evaluates Sentinel-1 SLC InSAR limitations over active deep-seated landslides in Andorra, providing radar physics context for Step 3 compatibility caveats.
6. **[Institutional Engineering-Geological Record: Klizište Kubarnovo brdo–Stari put, Hrvatska Kostajnica](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | Croatian Geological Survey (HGI-CGS) | 2025)
   - *Finding*: Verifies institutional provenance of the 14 March 2018 emergency UAV/geological prospection and subsequent multi-level LiDAR/ERT surveys on Kubarnovo brdo–Stari put.
   - *Comparability*: no direct answer; Official HGI-CGS bibliography documenting emergency field mapping (Internal Report 19/18), UAV photogrammetry, LiDAR, and GeoTwinn investigations at Hrvatska Kostajnica.
7. **[Copernicus Sentinel-1 Mission Overview and SAR Product Levels (GRD vs. SLC)](https://sentiwiki.copernicus.eu/web/s1-mission)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | European Space Agency (ESA) / Copernicus SentiWiki | 2024)
   - *Finding*: Sentinel-1 C-band SAR operates at 5.405 GHz (~5.55 cm wavelength); DInSAR requires Level-1 Single Look Complex (SLC) phase preservation, whereas Ground Range Detected (GRD) products discard phase.
   - *Comparability*: no direct answer, sensor/methodology; Official ESA mission documentation corroborating C-band wavelength (~5.55 cm, half-wavelength ~2.8 cm) and the distinction between SLC complex phase (required for DInSAR) and GRD detected amplitude.
8. **[Rockfall and Slope Hazard Remediation in Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Geotech d.o.o. Geotechnical Engineering | 2019)
   - *Finding*: Documents post-2018 geotechnical slope remediation works in Hrvatska Kostajnica triggered by snowmelt and extreme precipitation.
   - *Comparability*: spatial extent, metric definition, no direct answer; Geotechnical engineering documentation of slope instability in Hrvatska Kostajnica above the Una River valley following the 2018 hydro-meteorological extremes.
9. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the sudden 13 March 2018 landslide in Hrvatska Kostajnica destroyed ~6 houses outright and heavily damaged or endangered roughly ten (desetak) family households amid rapid snowmelt and Una River flooding.
   - *Comparability*: metric definition, sensor/methodology; Contemporaneous news report (14 March 2018) directly documenting residential destruction on Stari put in Hrvatska Kostajnica, without remote-sensing area or DInSAR measurements.
10. **[Pogledajte razmjere razaranja na ogromnom klizištu u Hrvatskoj Kostajnici](https://www.tportal.hr/vijesti/clanak/pogledajte-razmjere-razaranja-na-ogromnom-klizistu-u-hrvatskoj-kostajnici-20180313)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Tportal.hr / Croatian Civil Protection (DUZS) | 2018)
   - *Finding*: Confirms that between 6 and 10 houses on Stari put were destroyed or severely damaged on 13 March 2018 with 23 residents evacuated and zero fatalities.
   - *Comparability*: metric definition, sensor/methodology; Same-day disaster report (13 March 2018) quoting civil protection and Prime Minister Plenković on destroyed/damaged homes in Hrvatska Kostajnica.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica March 2018 landslide Croatia DInSAR`
- `"Hrvatska Kostajnica" March 2018 landslide area ha elevation drop DInSAR households destroyed damaged`
- `"Hrvatska Kostajnica" landslide 13 March 2018 Copernicus EMS OR IFRC OR Red Cross houses destroyed damaged`
- `"Hrvatska Kostajnica" landslide March 2018 houses destroyed Reuters OR FloodList OR AGU OR ReliefWeb OR vlada.gov.hr`
- `"10.3390/s22010177" Hrvatska Kostajnica Sensors`
- `"Hrvatska Kostajnica" klizište 13. ožujka 2018. hgi-cgs.hr OR civilna-zastita.gov.hr`
- `"Hrvatska Kostajnica" "GeoTwinn" OR "Croatian Geotechnical Society" OR "Omiš" landslide`
