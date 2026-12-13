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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 9
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 5 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, spatial extent, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External verification across peer-reviewed journals (Sensors 2022; Geologia Croatica 2020; Sustainability 2021), SAR landslide preprints, Croatian Ministry of Physical Planning records (MPGI 2019), Croatian Geological Survey documentation, and contemporaneous news strongly corroborates all four quantitative answers (~5 ha active landslide body within a ~9 ha bounding box and ~12.5 ha endangered zone; 61 m [~60 m] crown-to-toe elevation drop with a ~26–30 m head scarp; ~2 cm Sentinel-1 C-band DInSAR LOS displacement; and ~10 destroyed or heavily damaged households including 7 state-rehoused families). External evidence also resolves the Step 1 PHY-03 heuristic warning by confirming that 0.02 m (~2 cm) is interferometric LOS phase displacement rather than spatial pixel size.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `active_landslide_area_ha` | 5 | 5 to 5 | ha | consistent | Direct Comparable Answer; Exact match to the ~5 ha (0.05 km2) delineated active landslide body in Podolszki et al. (2022, Section 4.6); candidate also transparently distinguishes the ~9 ha (300 x 300 m) bounding box and ~12.5 ha endangered zone. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_to_toe_elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact match to crown (175 m a.s.l.) minus toe (114 m a.s.l.) = 61 m (~60 m rounded in paper conclusions), while separately reporting the ~26–30 m exposed main head scarp height corroborated by Grizelj et al. (2020). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_displacement_cm` | 2 | 2 to 2 | cm | consistent | Direct Comparable Answer; Exact match to the ~2 cm (0.02 m) SBAS-DInSAR LOS displacement captured across 150 Sentinel-1A/B C-band scenes (Dec 2014 – Jun 2020), bounded by C-band phase aliasing (~2.8 cm half-wavelength) and decorrelation during meter-scale collapse. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | 10 | 7 to 12 | households | consistent | Direct Comparable Answer; Directly matches Podolszki et al. (2022) ('~10' completely destroyed and heavily damaged households; houses 11–19 demolished and 7–9 damaged along Stari put) and aligns with Croatian MPGI (7 permanently rehoused families) and emergency civil-protection reports (6–7 collapsed, ~10–12 damaged). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-03, PHY-04 | PHY-03 flagged '0.02 m' in the Sentinel-1 sentence as if it were a spatial pixel resolution finer than Sentinel-1's 10 m IW ground-range grid. | Podolszki et al. (2022, Section 3.1) confirms that 0.02 m (~2 cm) is the SBAS-DInSAR line-of-sight phase displacement magnitude in the landslide center, governed by C-band interferometric wavelength (lambda ~5.6 cm, lambda/2 ~2.8 cm) rather than spatial pixel size. | explains caveat |
| `formulas` | MTH-01 | Inline elevation difference (175 - 114 = 61 m) and unit conversions passed deterministic verification. | Podolszki et al. (2022) reports crown elevation 175 m a.s.l. and toe elevation 114 m a.s.l. (61 m, rounded to ~60 m in summary), while Grizelj et al. (2020) independently confirms a 26 m geological section on the main head scarp. | confirms |
| `compatibility` | CMP-01, CMP-04 | Multi-sensor workflow (Sentinel-1 SBAS-DInSAR, UAV SfM, airborne LiDAR, NGA orthophotos, ERT) and scope separation are scientifically coherent. | Peer-reviewed literature, Croatian MPGI housing records (7 permanently rehoused families), and SAR landslide preprints confirm why multi-level UAV/LiDAR/orthophoto sensing is essential when rapid meter-scale slope collapse exceeds C-band DInSAR phase-unwrapping limits. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: Delineates an active landslide body of ~5 ha (0.05 km2) within a ~300 x 300 m (~9 ha; 283 m x 225 m ERT cross-sections) footprint and ~12.5 ha endangered zone; crown-to-toe elevation drop of 61 m (~60 m, from 175 m to 114 m a.s.l.) with a ~26–30 m main head scarp; ~2 cm LOS displacement captured across 150 Sentinel-1A/B C-band SBAS-DInSAR scenes (Dec 2014 – Jun 2020) due to half-wavelength (~2.8 cm) phase-unwrapping breakdown during meter-scale collapse; and ~10 completely destroyed or heavily damaged households along Stari put Street.
   - *Comparability*: Primary multi-sensor Croatian Geological Survey case study directly quantifying all four sub-questions (area, elevation drop, Sentinel-1 C-band SBAS-DInSAR displacement, and destroyed/heavily damaged households) for the 13 March 2018 Hrvatska Kostajnica landslide.
   - *DOI*: `10.3390/s22010177`
2. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Geologia Croatica | 2020)
   - *Finding*: Documents a 26 m vertical geological column exposed on the main head scarp of the March 2018 Hrvatska Kostajnica landslide composed of Badenian–Sarmatian marls and silty marls rich in shrink-swell smectite, illite, kaolinite, and vermiculite.
   - *Comparability*: metric definition, no direct answer; Investigates the exact March 2018 Hrvatska Kostajnica main head scarp outcrop (26 m sampled geological column), corroborating scarp height and clay-rich Miocene marl lithology without reporting DInSAR or household totals.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Regional-Scale Landslide Susceptibility Mapping Using Limited LiDAR-Based Landslide Inventories for Sisak-Moslavina County, Croatia](https://doi.org/10.3390/su13084543)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Sustainability (MDPI) | 2021)
   - *Finding*: Demonstrates high landslide susceptibility in hilly Neogene marl-sandstone terrains of Sisak-Moslavina County (including Hrvatska Kostajnica) when mapped with airborne LiDAR DEMs under forest cover.
   - *Comparability*: spatial extent, no direct answer; County-scale LiDAR landslide susceptibility study across Sisak-Moslavina County providing regional geomorphological context rather than site-specific metrics for the Stari put failure.
   - *DOI*: `10.3390/su13084543`
4. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](http://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2026)
   - *Finding*: Highlights how Sentinel-1 SAR amplitude/backscatter and Sentinel-2 optical scar signatures complement each other for rapid landslide mapping under cloud cover and severe surface disruption.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Methodological preprint on fusing Sentinel-1 SAR backscatter and Sentinel-2 optical imagery for rapid landslide detection where interferometric phase coherence fails.
   - *DOI*: `10.1016/j.rsase.2026.102037`
5. **[Deep Learning for Rapid Landslide Detection using Synthetic Aperture Radar (SAR) Datacubes](http://arxiv.org/abs/2211.02869v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2022)
   - *Finding*: Shows that multi-temporal SAR datacubes support rapid all-weather landslide scar detection even when rapid ground deformation exceeds interferometric phase-unwrapping thresholds.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Methodological SAR landslide study providing context on weather-independent SAR amplitude/coherence datacubes for rapid slope failure response.
6. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of Croatia (MPGI) | 2019)
   - *Finding*: Confirms that ~10–12 residential buildings were destroyed, damaged, or rendered uninhabitable on 13 March 2018, and that 7 families whose homes were permanently lost received state-reconstructed houses/apartments (6 houses and 1 apartment) in March 2019.
   - *Comparability*: metric definition; Official Croatian government housing reconstruction release directly addressing household losses from the 13 March 2018 Hrvatska Kostajnica landslide (without EO area/DInSAR metrics).
7. **[Hrvatski geološki institut (HGI-CGS) — Inženjerskogeološka prospekcija klizišta Kubarnovo brdo – Stari put & Bibliografija (L. Podolszki)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Croatian Geological Survey (HGI-CGS) | 2025)
   - *Finding*: Documents HGI-CGS emergency field prospection, UAV photogrammetry, LiDAR, and ERT investigations of the March 2018 Kubarnovo brdo–Stari put landslide in Hrvatska Kostajnica.
   - *Comparability*: no direct answer; National geological survey institutional record documenting the emergency engineering-geological prospection of Kubarnovo brdo – Stari put (Report 19/18) and subsequent multi-sensor studies.
8. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the 13 March 2018 afternoon landslide on Stari put Street destroyed 6–7 family houses and heavily damaged/endangered roughly a dozen residential buildings in total (~10–12), triggered by rapid melting of ~80 cm of snow and Una River flooding, with zero fatalities.
   - *Comparability*: metric definition; Contemporaneous emergency journalism from 14 March 2018 directly reporting residential destruction along Stari put Street and hydro-meteorological triggers.
9. **[Klizište u Hrvatskoj Kostajnici uništilo desetak kuća, premijer obećao pomoć](https://www.radio-banovina.hr/kliziste-u-hrvatskoj-kostajnici-unistilo-desetak-kuca-premijer-obecao-pomoc/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Radio Banovina | 2018)
   - *Finding*: Civil protection headquarters briefing on 13 March 2018 reported around ten ('desetak') houses destroyed or severely damaged along Stari put in Hrvatska Kostajnica.
   - *Comparability*: metric definition; On-scene regional report from 13 March 2018 civil-protection briefing reporting 'around ten' (desetak) houses destroyed or heavily damaged.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Croatia Sentinel-1 LiDAR`
- `Sentinel-1 C-band DInSAR rapid landslide phase unwrapping decorrelation`
- `"Hrvatska Kostajnica" landslide March 2018 "Podolszki" area "175" "114" Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" kliziste "Stari put" 2018 kuce mpgi.gov.hr OR civilna zastita OR hgi-cgs`
- `"Hrvatska Kostajnica" March 2018 landslide Copernicus EMS OR ReliefWeb OR FloodList OR Reuters houses destroyed`
- `"10.3390/s22010177" "Podolszki" "5 ha" OR "12.5 ha" OR "2 cm" OR "150" OR "Stari put"`
- `site:mpgi.gov.hr OR site:vlada.gov.hr "Hrvatska Kostajnica" kliziste kuce 7 obitelji`
