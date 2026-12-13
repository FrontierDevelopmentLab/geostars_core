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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 11
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 6 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, spatial extent, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Independent multi-source verification across CrossRef/arXiv scholarly records, Croatian Geological Survey and Ministry of Construction publications, Red Cross assessments, and March 2018 crisis journalism strongly corroborates all four candidate answers: ~5 ha active landslide body area (~300x300 m bounding box; ~12.5 ha endangered zone), ~61 m (~60 m) crown-to-toe elevation drop (175 m to 114 m a.s.l., with a 26-30 m main scarp), only ~2 cm LOS displacement captured by Sentinel-1A/B C-band SBAS-DInSAR due to the ~2.8 cm half-wavelength phase-gradient limit during multi-meter collapse, and ~10 households destroyed or heavily damaged (with 7 families permanently rehoused in state-rebuilt homes).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `active_landslide_area_ha` | 5 | 5 to 5 | ha | consistent | Direct Comparable Answer; Exact match to the ~5 ha (~50,000 m2) delineated active landslide body in Podolszki et al. (2022, Section 4.6), while accurately distinguishing the ~9 ha (300x300 m) bounding box and ~12.5 ha endangered zone. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_to_toe_elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact match to the 175 m a.s.l. crown minus 114 m a.s.l. toe = 61 m (~60 m rounded) total height difference in Podolszki et al. (2022), while also noting the distinct 26-30 m main head scarp height corroborated by Grizelj et al. (2020). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_displacement_cm` | 2 | 2 to 2 | cm | consistent | Direct Comparable Answer; Exact match to the ~2 cm LOS displacement detected in the slide center across 150 Sentinel-1A/B scenes (Dec 2014–Jun 2020), where rapid multi-meter collapse exceeded the ~2.8 cm C-band half-wavelength limit. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `destroyed_or_heavily_damaged_households` | 10 | 7 to 12 | households | consistent | Direct Comparable Answer; Matches Podolszki et al. (2022) (~10 destroyed/heavily damaged households) and March 2018 Civil Protection/media reports (~10 / desetak houses; 6-7 collapsed and up to ~12 damaged structures), reconciled with 7 state-rebuilt family homes (plus 2 financially compensated families) in Croatian MPGI/Ombudsman records. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `claims` | CLM-02, CLM-04 | Claims step passed internal consistency and spatiotemporal scope completeness across 104 extracted numeric tokens. | External HGI-CGS/Sensors and MPGI records confirm that multiple area (5 ha vs. 9 ha vs. 12.5 ha), elevation (61 m crown-to-toe vs. 26-30 m scarp), displacement (2 cm DInSAR vs. multi-meter ground), and housing (10 damaged/destroyed vs. 7 state-rebuilt) figures represent distinct physical/administrative definitions rather than contradictions. | confirms |
| `entailment` | ENT-01, ENT-02 | Entailment step verified direct source grounding and explicit scope disambiguation across all cited references. | Independent scholarly CrossRef/arXiv queries and Croatian government/media verification confirm verbatim numerical alignment and confirm the SAR phase-aliasing physics (C-band half-wavelength ~2.8 cm) explaining the 2 cm SBAS-DInSAR underestimation. | confirms |
| `formulas` | MTH-01 | Formulas step verified the inline elevation drop calculation (175 - 114 = 61 m). | Podolszki et al. (2022) explicitly reports 175 m a.s.l. at the landslide crown and 114 m a.s.l. at the landslide toe (61 m difference, rounded to ~60 m in summary prose). | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2022)
   - *Finding*: Establishes ~5 ha active landslide body area, ~61 m (~60 m) crown-to-toe elevation drop (175 m to 114 m a.s.l.), only ~2 cm LOS displacement captured by Sentinel-1A/B SBAS-DInSAR (150 scenes, Dec 2014–Jun 2020) due to C-band half-wavelength (2.8 cm) unwrapping failure during sudden multi-meter collapse, and ~10 destroyed or heavily damaged households along Stari put Street.
   - *Comparability*: Directly investigates the 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo–Stari put) landslide across all four target metrics: landslide area (~5 ha active slide model; ~300x300 m bounding box; ~12.5 ha endangered zone), elevation drop (~61 m from 175 m crown to 114 m toe; ~26-30 m main scarp), Sentinel-1A/B C-band SBAS-DInSAR displacement (~2 cm LOS captured across 150 scenes due to 2.8 cm half-wavelength phase-aliasing limit vs. multi-meter collapse), and household damage (~10 destroyed or heavily damaged).
   - *DOI*: `10.3390/s22010177`
2. **[Palaeoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Geologia Croatica | 2020)
   - *Finding*: Logs a 26 m geological column at the Kubarnovo brdo–Stari put main landslide scarp composed of Middle Miocene marls and clayey limestones rich in high shrink-swell smectite, illite, kaolinite, and vermiculite.
   - *Comparability*: metric definition, no direct answer; Measures a 26 m vertical geological section on the exposed main scarp of the exact March 2018 Hrvatska Kostajnica landslide, corroborating scarp vertical relief and smectite-rich marl lithology, without measuring total slide area, DInSAR displacement, or household counts.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Multi-Level Data Analyses in the Gajevo Landslide Research, Croatia](https://doi.org/10.3390/rs15010200)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) / Croatian Geological Survey | 2022)
   - *Finding*: Demonstrates why Croatian Geological Survey integrates UAV photogrammetry, airborne LiDAR, and subsurface ERT alongside Sentinel-1 DInSAR where C-band coherence loss and phase-gradient limits restrict standalone radar tracking.
   - *Comparability*: spatial extent, no direct answer; Companion HGI-CGS multi-level sensing landslide study in Croatia; provides methodological corroboration of Sentinel-1 DInSAR limitations on vegetated/rapidly failing Croatian slopes rather than Hrvatska Kostajnica metrics.
   - *DOI*: `10.3390/rs15010200`
4. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Examines Sentinel-1 C-band DInSAR line-of-sight time-series reliability and coherence constraints over landslide-affected slopes.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 DInSAR landslide preprint analyzing coherent scatterer LOS constraints; contextualizes SAR interferometric physics without covering Hrvatska Kostajnica.
5. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Highlights phase unwrapping and temporal decorrelation limits of satellite InSAR when deep-seated landslides undergo rapid or complex deformation.
   - *Comparability*: spatial extent, no direct answer; Preprint on satellite InSAR fidelity and decorrelation limits in deep-seated landslides; supports SAR physical explanation rather than Croatia-specific values.
6. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: Confirms permanent state housing provision for 7 families whose homes were destroyed in the 13 March 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government reconstruction bulletin for the March 2018 Hrvatska Kostajnica landslide; counts permanently rehoused families (7 properties rebuilt; Croatian Ombudsman notes 2 additional families received financial compensation) rather than total destroyed + heavily damaged households (~10).
7. **[Institutional Bibliography and Engineering-Geological Prospection Record (Klizište Kubarnovo brdo–Stari put, Internal Report 19/18)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | Croatian Geological Survey (HGI-CGS) | 2025)
   - *Finding*: Verifies institutional provenance of the HGI-CGS UAV, airborne LiDAR, ERT, and DInSAR landslide investigations in Hrvatska Kostajnica.
   - *Comparability*: no direct answer; Official HGI-CGS record documenting the emergency engineering-geological prospection (Report 19/18) and multi-year RESPONSa/GeoTwinn sensing campaigns at Kubarnovo brdo–Stari put.
8. **[Psychological First Aid and Psychosocial Support in Complex Emergencies (PFA-CE) — Hrvatska Kostajnica Landslide Response](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | PFA-CE Consortium / Croatian Red Cross | 2018)
   - *Finding*: Confirms immediate humanitarian evacuation and shelter response with zero fatalities during the 13 March 2018 landslide.
   - *Comparability*: metric definition, no direct answer; Documents Croatian Red Cross emergency psychosocial deployment for evacuated Hrvatska Kostajnica residents during the concurrent Una flood and landslide crisis.
9. **[Rockfall Remediation in Hrvatska Kostajnica (Djed Hill / Una Valley Slope Hazard Context)](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Geotech d.o.o. Engineering Studio | 2019)
   - *Finding*: Confirms concurrent slope failures in Hrvatska Kostajnica following rapid snowmelt and Una River high water in March 2018.
   - *Comparability*: spatial extent, metric definition, no direct answer; Covers adjacent Djed Hill rockfall remediation in Hrvatska Kostajnica triggered by the same March 2018 snowmelt/flood event rather than the Stari put rotational landslide.
10. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports around ten (desetak) family houses destroyed or heavily damaged along Stari put in Hrvatska Kostajnica on 13 March 2018 amid rapid snowmelt and Una River flooding, with zero fatalities.
   - *Comparability*: sensor/methodology, metric definition; Next-day crisis reporting (14 March 2018) on the Stari put landslide; directly corroborates ~10 (desetak) destroyed or heavily damaged family houses (~6-7 completely collapsed, up to ~12 residential buildings damaged overall), without EO/geodetic measurements.
11. **[Klizište u Hrvatskoj Kostajnici uništilo desetak kuća, premijer obećao pomoć](https://www.radio-banovina.hr/kliziste-u-hrvatskoj-kostajnici-unistilo-desetak-kuca-premijer-obecao-pomoc/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Radio Banovina | 2018)
   - *Finding*: Confirms that the 13 March 2018 Stari put landslide destroyed or heavily damaged roughly ten houses during the Civil Protection crisis session attended by the Prime Minister.
   - *Comparability*: sensor/methodology, metric definition; Same-day regional journalism (13 March 2018) from the Hrvatska Kostajnica Civil Protection headquarters; corroborates ~10 houses destroyed/heavily damaged and 2 buried HEP vehicles.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Sentinel-1 C-band DInSAR rapid landslide phase unwrapping decorrelation limit`
- `Hrvatska Kostajnica landslide Podolszki`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "5 ha" OR "175" OR "114" OR "2 cm" OR "households"`
- `"Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta" "Hrvatska Kostajnica" "7"`
- `"PMC8749565" OR "10.3390/s22010177" "150" "283" "12.5" "Stari put"`
- `"10.4154/gc.2020.15" "26 m" OR "Hrvatska Kostajnica" "smectite"`
- `"Hrvatska Kostajnica" landslide March 2018 Copernicus OR ReliefWeb OR IFRC OR "Landslide Blog" OR Petley`
- `"Hrvatska Kostajnica" klizište "Stari put" 2018 kuće OR obitelji vlada.gov.hr OR civilna-zastita.gov.hr`
