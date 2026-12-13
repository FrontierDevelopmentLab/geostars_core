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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 10
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 6 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, sensor/methodology, spatial extent, no direct answer, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and web evidence strongly corroborate all four quantitative claims made by eve_llm_jsc_large for the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica: ~5 ha active landslide area (~300 x 300 m dimensions; ~12.5 ha endangered zone), ~61 m crown-to-toe elevation drop (175 m to 114 m a.s.l.; ~30 m main scarp), only ~2 cm LOS displacement captured across 150 Sentinel-1A/B C-band SBAS-DInSAR scenes (Dec 2014–Jun 2020) due to the 2.8 cm half-wavelength phase-unwrapping limit during sudden multi-meter failure, and ~10 destroyed or heavily damaged households on Stari put Street. While the arm fails INT-01 under gee_pipeline mode because it supplies no Mermaid DAG or runnable GEE script—and commits a minor author-name slip citing DOI 10.3390/s22010177 as 'Kovačević et al.' rather than Podolszki et al. (2021/2022)—external evidence also confirms that SLC DInSAR interferometry and municipal household damage inventories cannot be computed solely from GEE's public COPERNICUS/S1_GRD archive.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area_ha` | 5 | 5 to 9 | ha | consistent | Direct Comparable Answer; Candidate reports '~300 x 300 m, i.e. about ~5 ha (the wider endangered zone was ~12.5 ha)', matching Podolszki et al. (2022) verbatim: ~5 ha LiDAR-modeled active landslide area (Section 4.6) within ~300 x 300 m (~9 ha; 283 m x 225 m cross-sections) planimetric dimensions (Section 2.1) and a ~12.5 ha endangered zone. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate reports maximum '~61 m' (crown at 175 m a.s.l. vs. toe at 114 m a.s.l., plus main scarp 'almost 30 m'), matching Podolszki et al. (2022, Section 2.1: 61 m from 175 m to 114 m a.s.l.; Section 5: ~60 m; Fig. 3f: main scarp almost 30 m; Grizelj et al., 2020: 26 m sampled head-scarp column). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_displacement_cm` | 2 | 2 to 2 | cm | consistent | Direct Comparable Answer; Candidate reports '~2 cm of LOS displacement' across 150 Sentinel-1A/B scenes (1 Dec 2014 – 13 Jun 2020) vs. multi-meter real slip due to the 2.8 cm C-band half-wavelength limit, matching Podolszki et al. (2022, Sections 3.1 & 4.2) exactly. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | 10 | 7 to 10 | households | consistent | Direct Comparable Answer; Candidate reports '~10 households' completely destroyed and heavily damaged (Stari put odd house numbers 11–19 removed, 7 and 9 damaged, 1, 3, and 5 endangered), matching Podolszki et al. (2022, Sections 3.2 & 5), contemporaneous news (6–10 homes), and MPGI state rehousing of 7 permanently displaced families. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `integrity` | INT-01 | Candidate arm eve_llm_jsc_large failed INT-01 under gee_pipeline mode because it returned a non-code literature synthesis with no Mermaid DAG or runnable GEE script (causing replication, factuality, and sensitivity to be skipped). | Podolszki et al. (2022) and MPGI (2019) demonstrate that the ground-truth values for q0005 derive from offline 150-scene Sentinel-1 SLC SBAS-DInSAR interferometry, 0.5 m airborne LiDAR/UAV DEMs, and municipal Stari put parcel inspections—none of which can be computed purely from public GEE catalogs. | explains caveat |
| `compatibility` | CMP-03 | Candidate prose omits SBAS-DInSAR orbit/coherence/unwrapping preprocessing details, and Step 2 (SAN-05) confirmed 898 COPERNICUS/S1_GRD scenes in GEE which contain backscatter amplitude only rather than SLC interferometric phase. | Podolszki et al. (2022, Section 3.1), Buono et al. (2025, arXiv:2504.12306), and Lau et al. (2023, arXiv:2311.01564) confirm that SBAS-DInSAR requires repeat-pass Single Look Complex (SLC) interferometric pairs with small spatial/temporal baselines and DEM topographic phase removal rather than GEE GRD amplitude imagery. | explains caveat |
| `compatibility` | CMP-04 | Candidate accurately diagnoses the 2.8 cm Sentinel-1 C-band half-wavelength aliasing limit (~2 cm detected LOS vs. multi-meter slide), while phrasing '~300 x 300 m, i.e. about ~5 ha' conflates a 9 ha bounding box with the irregular ~5 ha active polygon. | Full-text inspection of Podolszki et al. (2022) confirms that both figures come directly from the primary case study: Section 2.1 cites ~300 x 300 m planimetric dimensions (283 m x 225 m ERT cross-sections in Figs. 10–11), whereas Section 4.6 reports the irregular LiDAR-modeled active landslide area of ~5 ha inside a ~12.5 ha endangered zone. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI), Vol. 22(1), 177 / Croatian Geological Survey | 2022)
   - *Finding*: Documents an active landslide model area of ~5 ha within ~300 x 300 m planimetric dimensions (~12.5 ha endangered zone), maximum ~61 m crown-to-toe elevation drop (175 m to 114 m a.s.l.; ~30 m max main scarp), only ~2 cm LOS displacement detected by 150-scene Sentinel-1 C-band SBAS-DInSAR due to the 2.8 cm half-wavelength limit vs. multi-meter actual slip, and ~10 households completely destroyed or heavily damaged on Stari put Street (houses 11–19 removed, 7 & 9 damaged, 1–5 endangered).
   - *Comparability*: Directly answers all four parts of q0005 for the exact 13 March 2018 Kubarnovo brdo–Stari put landslide in Hrvatska Kostajnica using UAV, airborne LiDAR, ERT, NGA orthophotos, and 150-scene Sentinel-1A/B SBAS-DInSAR.
   - *DOI*: `10.3390/s22010177`
2. **[Palaeoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Geologia Croatica | 2020)
   - *Finding*: Establishes a 26 m geological column at the Hrvatska Kostajnica main scarp composed of weathered Badenian–Sarmatian marls interlayered with clayey limestones containing high shrink-swell smectite/illite clays.
   - *Comparability*: metric definition, sensor/methodology; Examines the exact 13 March 2018 Hrvatska Kostajnica landslide head scarp (26 m sampled geological column) and shrink-swell marl lithology, without reporting DInSAR displacement or household counts.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Regional-scale landslide susceptibility mapping using limited LiDAR-based landslide inventories for Sisak-Moslavina County, Croatia](https://doi.org/10.3390/su13084543)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Sustainability (MDPI) | 2021)
   - *Finding*: Confirms high regional landslide susceptibility in Neogene marly-clayey hillslopes across Sisak-Moslavina County surrounding Hrvatska Kostajnica.
   - *Comparability*: spatial extent, metric definition, no direct answer; Provides county-scale LiDAR landslide susceptibility context across Sisak-Moslavina County rather than site-specific metrics for the March 2018 Kubarnovo brdo slide.
   - *DOI*: `10.3390/su13084543`
4. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Demonstrates how Sentinel-1 C-band InSAR suffers phase aliasing and coherence loss across rapidly deforming landslide scarps while remaining sensitive to slow millimeter-to-centimeter pre-failure motion.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 InSAR deep-seated landslide study in Andorra providing radar physics context for scarp decorrelation and phase-unwrapping ambiguity.
5. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Shows that 1D LOS DInSAR time series require coherent persistent/distributed scatterers and separate ascending/descending SLC orbit processing to resolve slope displacement vectors.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 DInSAR landslide paper illustrating why orbit geometry (ascending/descending) and SLC interferometric coherence filtering are essential preprocessing requirements.
6. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: Confirms catastrophic destruction and severe structural damage to residential homes on Stari put in Hrvatska Kostajnica on 13 March 2018 and permanent state rehousing of displaced households.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government housing reconstruction bulletin for the 13 March 2018 Hrvatska Kostajnica landslide; documents residential destruction and state rehousing rather than SAR or morphometric metrics.
7. **[Institutional Bibliography and Engineering-Geological Prospection Record (Klizište Kubarnovo brdo–Stari put, Internal Report 19/18)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | Croatian Geological Survey (HGI-CGS) | 2025)
   - *Finding*: Verifies HGI-CGS authorship (Podolszki, Kosović, Novosel, Kurečić) and field/UAV/LiDAR/ERT investigation campaigns at the Kubarnovo brdo–Stari put landslide.
   - *Comparability*: no direct answer; Official HGI-CGS institutional record cataloging Internal Report 19/18 (2018 emergency prospection of Kubarnovo brdo–Stari put) and subsequent multi-level sensing publications authored by Podolszki et al.
8. **[Psychological First Aid and Psychosocial Support in Complex Emergencies (PFA-CE) — Hrvatska Kostajnica Landslide Response](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | PFA-CE Civil Protection Consortium / Croatian Red Cross | 2018)
   - *Finding*: Documents immediate evacuation, temporary hotel/private rehousing, and psychosocial support for families whose homes were destroyed or endangered on 13 March 2018.
   - *Comparability*: metric definition, no direct answer; Civil-protection and Croatian Red Cross emergency deployment summary for the March 2018 Hrvatska Kostajnica landslide and Una River flood.
9. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports 6 to 10 residential houses destroyed or heavily damaged in Hrvatska Kostajnica on 13 March 2018 following rapid snowmelt (~80 cm) and Una River flooding, with no fatalities.
   - *Comparability*: metric definition, sensor/methodology; Contemporaneous regional news report (14 March 2018) corroborating the household destruction count and hydro-meteorological triggers on Stari put in Hrvatska Kostajnica.
10. **[Pogledajte razmjere razaranja na ogromnom klizištu u Hrvatskoj Kostajnici](https://www.tportal.hr/vijesti/clanak/pogledajte-razmjere-razaranja-na-ogromnom-klizistu-u-hrvatskoj-kostajnici-20180313)** (News & Journalism | Tier 3 (News / Media) | Contextual / Indirect Only | tportal.hr | 2018)
   - *Finding*: Confirms sudden afternoon slope collapse on 13 March 2018 destroying multiple homes and Stari put road infrastructure while emergency officials were on site for Una River flood defense.
   - *Comparability*: metric definition, no direct answer; Same-day Croatian crisis journalism (13 March 2018) documenting the sudden afternoon slope collapse during the Civil Protection meeting in Hrvatska Kostajnica.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide Grizelj Podolszki`
- `"Hrvatska Kostajnica" March 2018 landslide houses destroyed damaged Croatia Red Cross IFRC OR government`
- `"Hrvatska Kostajnica" landslide 13 March 2018 Sentinel-1 DInSAR Krkac OR Mihalic OR Kovacevic`
- `"Hrvatska Kostajnica" landslide March 13 2018 houses Reuters OR BBC OR "Total Croatia News" OR HINA`
- `"Hrvatska Kostajnica" klizište 2018 Hrvatski geološki institut OR HGI-CGS OR Grizelj 2021`
- `"Hrvatska Kostajnica" landslide March 2018 "houses" site:croatiaweek.com OR site:N1info.hr OR site:hrt.hr OR site:vlada.gov.hr`
