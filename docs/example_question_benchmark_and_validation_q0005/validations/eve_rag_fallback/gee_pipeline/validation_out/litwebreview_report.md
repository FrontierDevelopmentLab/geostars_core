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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 8
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 3 | Not Comparable: 1
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, temporal span, no direct answer, metric definition, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External verification against the Croatian Geological Survey case study (Podolszki et al., 2022, Sensors, DOI: 10.3390/s22010177), Croatian Ministry of Construction records (MPGI, 2019), and ESA Sentinel-1 specifications refutes two headline numbers in eve_rag_fallback and exposes severe RAG chunk contamination. Only the Sentinel-1 DInSAR displacement claim (2 cm LOS captured in the center vs. multi-meter real movement) agrees with published evidence, though its physical explanation erroneously labels 2.8 cm (lambda/2) as Sentinel-1's full C-band wavelength (~5.55 cm). Meanwhile, the claimed 3.94 km2 landslide area is a 44x-79x overestimation spliced from Smail et al. (2022) on the 2020 Mila, Algeria earthquake landslide (true Hrvatska Kostajnica area: ~5 ha / 0.05 km2 within a ~300 x 300 m / 0.09 km2 box), the reported 26 m elevation drop is only the main scarp column height rather than the ~60-61 m crown-to-toe drop (175 m to 114 m a.s.l.), and the requested household toll (~10 destroyed or heavily damaged; 7 families rehoused) is left unquantified as 'Multiple households'.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `total_landslide_area_km2` | 3.94 | 0.05 to 0.09 | km2 | contradictory | Direct Comparable Answer; CRITICAL CONTRADICTION (44x-79x overestimation): Podolszki et al. (2022) report a modeled landslide area of ~5 ha (0.05 km2) within ~300 x 300 m (~0.09 km2) bounding dimensions (and 0.125 km2 endangered zone). Candidate's 3.94 km2 figure was cross-contaminated from Smail et al. (2022, DOI: 10.5194/nhess-22-1609-2022) covering the August 2020 Mila, Algeria earthquake landslide. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 26 | 60 to 61 | m | divergent | Direct Comparable Answer; CONTRADICTION (-57% underestimation): Podolszki et al. (2022, Sections 2.1 & 5) report a maximum crown-to-toe elevation drop of ~60-61 m (175 m a.s.l. crown to 114 m a.s.l. toe). Candidate conflated the 26 m exposed main head-scarp geological column height with the total landslide elevation drop. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_displacement_cm` | 2 | 2 to 2 | cm | consistent | Direct Comparable Answer; EXACT MATCH: Podolszki et al. (2022, Section 3.1) confirm Sentinel-1A/B C-band SBAS-DInSAR detected only 2 cm LOS displacement in the landslide center, severely underestimating the multi-meter actual slip due to phase aliasing beyond the 2.8 cm C-band half-wavelength limit. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_cband_wavelength_cm` | 2.8 | 5.54 to 5.56 | cm | partially consistent | Direct Comparable Answer; no direct answer; RADAR PHYSICS ERROR (-50%): Candidate states Sentinel-1 C-band wavelength is 2.8 cm and therefore cannot measure more than half its wavelength (1.4 cm); in fact, Sentinel-1 C-band wavelength is ~5.55 cm (5.405 GHz) and 2.8 cm is already half the wavelength (lambda/2). | Sentinel-1 SAR Instrument Technical Specifications (C-Band 5.405 GHz) |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `compatibility` | CMP-04 | Step 3 flagged two critical domain errors: misstating Sentinel-1 C-band wavelength as 2.8 cm instead of ~5.55 cm (conflating lambda/2 with lambda), and reporting an implausibly large 3.94 km2 landslide area. | External literature confirms both Step 3 flags: Podolszki et al. (2022, Section 3.1) wrote 'over a half wave length of the SAR signal (2.8 cm in the case of C-band)', which eve_rag_fallback misparaphrased as full wavelength; and Smail et al. (2022) proves 3.94 km2 came from an unrelated 2020 earthquake-induced landslide in Mila, Algeria rather than the ~0.05-0.09 km2 Hrvatska Kostajnica slide. | confirms |
| `compatibility` | CMP-01, CMP-03 | Step 3 noted that GEE COPERNICUS/S1_GRD lacks complex SLC phase required for DInSAR, no interferometric processing steps are specified, and household damage is left unquantified ('Multiple households'). | Podolszki et al. (2022), MPGI (2019), and Al Jazeera Balkans (2018) confirm that resolving all four sub-questions required external SBAS-DInSAR on 150 Sentinel-1A/B SLC scenes plus post-event UAV/LiDAR DEMs and orthophoto/field inventories establishing ~10 destroyed or heavily damaged households (7 families permanently rehoused by the state). | confirms |
| `integrity` | INT-01 | Step 1 failed non-empty graph check (INT-01) and Steps 5-7 were skipped because eve_rag_fallback emitted prose RAG text with no Mermaid DAG or runnable GEE script. | External review shows that in addition to lacking a GEE workflow under gee_pipeline mode, eve_rag_fallback suffered severe RAG chunk-level errors—splicing an Algerian landslide area (3.94 km2), substituting scarp height (26 m) for total elevation drop (61 m), omitting the ~10 household count, and attaching an unrelated East Antarctica glacier DOI (10.1029/2026JF009247) in sources.json. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2022)
   - *Finding*: The 13 March 2018 rotational/composite landslide on Kubarnovo brdo (Stari put Street) covered a modeled landslide area of ~5 ha (0.05 km2) within ~300 x 300 m (~0.09 km2) planimetric dimensions (and a ~12.5 ha endangered zone), with a maximum crown-to-toe elevation drop of ~61 m (~60 m, from 175 m to 114 m a.s.l.) and a 26 m exposed main head scarp. SBAS-DInSAR across 150 Sentinel-1A/B scenes (Dec 2014-Jun 2020) detected only 2 cm LOS displacement in the center (underestimating multi-meter slip exceeding the 2.8 cm C-band half-wavelength), and ~10 households were completely destroyed or heavily damaged.
   - *Comparability*: Authoritative Croatian Geological Survey (HGI-CGS) multi-sensor study of the exact 13 March 2018 Hrvatska Kostajnica landslide, directly answering all four sub-questions: area (~5 ha / 0.05 km2 active landslide model within ~300 x 300 m / 0.09 km2 bounding dimensions), crown-to-toe elevation drop (~60-61 m from 175 m to 114 m a.s.l., vs. 26 m head scarp height), Sentinel-1A/B C-band SBAS-DInSAR detected displacement (2 cm LOS in slide center due to 2.8 cm half-wavelength limit), and affected households (~10 destroyed or heavily damaged).
   - *DOI*: `10.3390/s22010177`
2. **[Earthquake-induced landslide monitoring and survey by means of InSAR](https://doi.org/10.5194/nhess-22-1609-2022)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Not Comparable | Natural Hazards and Earth System Sciences (Copernicus) | 2022)
   - *Finding*: Co-event Sentinel-1 coherence maps and DInSAR/CCD analysis of the August 2020 Mila, Algeria earthquake delineated a 3.94 km2 ground deformation / landslide zone in Grarem City—explaining where eve_rag_fallback erroneously extracted '3.94 km2 (estimated from coherence maps)'.
   - *Comparability*: spatial extent, temporal span, no direct answer; Investigates the August 7, 2020 Mw 5.0 earthquake-induced landslide in Grarem City (Mila region, Algeria), NOT the March 2018 Hrvatska Kostajnica landslide in Croatia; included because it exposes the exact source of eve_rag_fallback's cross-contaminated 3.94 km2 area figure.
   - *DOI*: `10.5194/nhess-22-1609-2022`
3. **[Palaeoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Geologia Croatica | 2020)
   - *Finding*: Documents the 26 m exposed main-scarp geological column composed of Upper Badenian to Lower Sarmatian marls with shrink-swell clays (smectite, illite, vermiculite) interlayered with clayey limestones.
   - *Comparability*: metric definition, no direct answer; Examines the 26 m vertical geological section sampled at the March 2018 Hrvatska Kostajnica landslide main scarp, clarifying that 26 m is only the exposed head-scarp height rather than the full crown-to-toe landslide elevation drop (~60-61 m).
   - *DOI*: `10.4154/gc.2020.15`
4. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: Reports state provision of permanent replacement housing for 7 families whose homes were destroyed by the 13 March 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government reconstruction announcement covering permanently rehoused Hrvatska Kostajnica households (7 families) out of the ~10 destroyed or heavily damaged properties.
5. **[Sentinel-1 SAR Instrument Technical Specifications (C-Band 5.405 GHz)](https://sentiwiki.copernicus.eu/web/s1-mission)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | European Space Agency (ESA) / Copernicus SentiWiki | 2024)
   - *Finding*: Sentinel-1 C-SAR operates at 5.405 GHz center frequency, corresponding to a radar wavelength lambda = 5.546 cm (~5.55 cm) and an interferometric half-wavelength phase-aliasing limit of lambda/2 = 2.77 cm (~2.8 cm).
   - *Comparability*: no direct answer; Official ESA sensor specification verifying Sentinel-1 C-band wavelength (~5.546 cm) and two-way interferometric half-wavelength fringe spacing (~2.77 cm).
6. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Demonstrates Sentinel-1 C-band InSAR phase-unwrapping and coherence limitations during rapid scarp deformation and highlights combining radar interferometry with subsurface monitoring.
   - *Comparability*: spatial extent, no direct answer; Methodological preprint on Sentinel-1 InSAR phase decorrelation and subsurface monitoring for deep-seated landslides; provides physical context rather than Hrvatska Kostajnica measurements.
7. **[Psychological First Aid and Psychosocial Support in Complex Emergencies (PFA-CE) — Hrvatska Kostajnica Landslide Response](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | PFA-CE Consortium / Croatian Red Cross | 2018)
   - *Finding*: Confirms emergency evacuation and Red Cross psychosocial support for displaced households during the 13 March 2018 Hrvatska Kostajnica landslide disaster.
   - *Comparability*: metric definition, no direct answer; Documents Croatian Red Cross emergency relief for residents displaced by the March 2018 Hrvatska Kostajnica landslide and Una River flooding without remote-sensing metrics.
8. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the sudden 13 March 2018 landslide above Stari put in Hrvatska Kostajnica destroyed or heavily damaged around ten (desetak) family houses amid rapid snowmelt and high Una River levels.
   - *Comparability*: sensor/methodology, metric definition; Contemporaneous 14 March 2018 disaster reporting from Hrvatska Kostajnica corroborating ~10 destroyed or heavily damaged houses on Stari put Street.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `March 2018 landslide Hrvatska Kostajnica Croatia Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" March 2018 landslide area elevation drop Sentinel-1 DInSAR households destroyed`
- `Copernicus EMS "Hrvatska Kostajnica" OR Croatia March 2018 landslide houses destroyed`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" DOI Sensors 2021 OR 2022`
- `"Hrvatska Kostajnica" March 13 2018 landslide Reuters OR BBC OR Total Croatia News OR Croatian Geological Survey houses destroyed`
- `"3.94 km2" OR "3.94 km²" landslide coherence maps DInSAR`
- `"Earthquake-induced landslide monitoring and survey by means of InSAR" Smail NHESS DOI`
- `"Hrvatska Kostajnica" landslide March 2018 site:reliefweb.int OR site:reuters.com OR site:total-croatia-news.com OR site:hgi-cgs.hr`
- `Sentinel-1 SAR instrument C-band 5.405 GHz wavelength 5.546 cm`
- `Hrvatska Kostajnica klizište OR landslide 2018 site:hgi-cgs.hr`
