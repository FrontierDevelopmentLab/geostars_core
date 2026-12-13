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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 8
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 1 | Contextual Only: 5 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, spatial extent, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External evidence from Podolszki et al. (2022, DOI: 10.3390/s22010177), Croatian MPGI reconstruction bulletins, Croatian Geological Survey documentation, and contemporaneous news reports corroborates the candidate's four headline figures (~5 ha active landslide area, ~60-61 m crown-to-toe elevation drop, ~2 cm apparent Sentinel-1 C-band DInSAR displacement limited by the ~2.8 cm half-wavelength threshold, and ~10 destroyed or heavily damaged households). At the same time, triangulation confirms the Step 2–3 warnings: the candidate omitted the source DOI/URL/authors, flattened approximate ranges and metric definitions into exact scalars, and embedded literature constants inside a non-computing GEE wrapper.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area_ha` | 5 | 4.5 to 5.5 | ha | consistent | Direct Comparable Answer; Matches Podolszki et al. (2022) estimate of ~5 ha (~300 x 300 m) for the active 13 March 2018 landslide body (within a ~12.5 ha broader multi-level hazard zone). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | 60 | 60 to 61 | m | consistent | Direct Comparable Answer; Matches the ~60-61 m total slope elevation difference from crown (175 m a.s.l.) to toe (114 m a.s.l.) reported by Podolszki et al. (2022), whereas the vertical main scarp height itself was ~26-30 m. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_displacement_cm` | 2 | 2 to 2.8 | cm | consistent | Direct Comparable Answer; Matches the ~2 cm apparent Sentinel-1 C-band DInSAR displacement detected in the center of the landslide, bounded by the ~2.8 cm C-band half-wavelength phase-aliasing threshold that prevented DInSAR from capturing the multi-meter collapse. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed` | 10 | 10 to 12 | households | consistent | Direct Comparable Answer; Matches Podolszki et al. (~10 completely destroyed and heavily damaged households) and Mayor Dalibor Bišćan's breakdown (6 completely destroyed + 4 partially/heavily damaged = 10, plus 2 with cracked walls = 12 affected; MPGI rehoused 7 families whose homes were completely lost). | Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `citations` | CIT-01 | No DOIs, arXiv IDs, URLs, or author-year citations were supplied in answer.txt or sources.json. | Scholarly search locates the exact unnamed 'MDPI Sensors paper' referenced in the candidate's code comments as Podolszki et al. (2022, Sensors 22(1):177, DOI: 10.3390/s22010177), confirming that formal bibliographic metadata existed and was omitted. | confirms |
| `entailment` | ENT-01, ENT-02, ENT-03 | Candidate wrapped hardcoded literature scalars in a no-op GEE script and stripped approximation/scope nuances (~5 ha vs ~12.5 ha, ~60-61 m crown-to-toe vs ~26-30 m scarp, ~2 cm aliased DInSAR signal, ~10 combined destroyed/damaged houses). | Podolszki et al. (2022), MPGI reconstruction records (7 rehoused families), and Mayor Bišćan's contemporaneous count (6 destroyed + 4 heavily damaged + 2 cracked = 12) corroborate all four headline numbers while confirming that they originate from field/UAV/LiDAR/InSAR literature rather than the candidate's dummy GEE script and carry important scope nuances. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: Multi-level sensing (UAV, LiDAR, ERT, and 150 Sentinel-1A/B scenes from 2014-2020) mapped an active ~5 ha (~300 x 300 m) rotational/composite slide with ~60-61 m total elevation drop (175 m crown to 114 m toe; ~26-30 m main scarp), ~10 destroyed/heavily damaged households, and only ~2 cm apparent C-band DInSAR displacement because rapid multi-meter collapse exceeded the ~2.8 cm half-wavelength limit.
   - *Comparability*: Directly investigates the 13 March 2018 Hrvatska Kostajnica landslide and reports active landslide area (~5 ha; ~12.5 ha broader hazard zone), crown-to-toe elevation drop (~60-61 m, 175 m to 114 m a.s.l.), Sentinel-1 C-band DInSAR displacement (~2 cm apparent center displacement due to ~2.8 cm half-wavelength phase-aliasing limit), and household destruction (~10 households completely destroyed or heavily damaged).
   - *DOI*: `10.3390/s22010177`
2. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Direct Comparable Answer | Al Jazeera Balkans | 2018)
   - *Finding*: Mayor Dalibor Bišćan reported 6 houses completely destroyed, 4 partially/heavily damaged (10 destroyed or heavily damaged), and 2 with cracked walls (12 family homes affected in total) following rapid melting of a record 80 cm snowpack and Una River water levels exceeding 450 cm.
   - *Comparability*: Contemporaneous reporting from Sisak-Moslavina Police and Hrvatska Kostajnica Mayor Dalibor Bišćan directly quantifying household destruction from the 13 March 2018 Stari put landslide.
3. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: Following the July 2018 Government of Croatia decision on landslide housing relief, 7 families from Hrvatska Kostajnica whose homes were destroyed by the March 2018 landslide were allocated permanent replacement housing (6 reconstructed houses and 1 apartment).
   - *Comparability*: metric definition; Official Croatian government reconstruction record counting permanently rehoused families (completely uninhabitable homes) rather than combined destroyed + heavily damaged households.
4. **[Hrvatski geološki institut — Institucionalni profil i projekti istraživanja klizišta Hrvatska Kostajnica (László Podolszki)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | Croatian Geological Survey (HGI-CGS) | 2022)
   - *Finding*: Documents HGI-CGS emergency response and GeoTwinn multi-level remote sensing campaigns over the March 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: no direct answer; Official Croatian Geological Survey documentation confirming institutional emergency field/UAV/LiDAR/ERT/DInSAR campaigns at Hrvatska Kostajnica without tabulating the four numeric metrics inline.
5. **[Psychological First Aid in Central Europe (PFA-CE) — Croatian Red Cross Response to Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | PFA-CE / Croatian Red Cross Consortium | 2018)
   - *Finding*: Confirms emergency evacuation and humanitarian assistance for displaced residents following the March 2018 Hrvatska Kostajnica landslide and concurrent Una River floods.
   - *Comparability*: metric definition, no direct answer; Humanitarian and disaster-response consortium summary documenting resident evacuation and psychosocial intervention in Hrvatska Kostajnica without geospatial deformation metrics.
6. **[Landslide risk management in Croatia: Current state](https://doi.org/10.35123/resylab_2019_40)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Regional Symposium on Landslides in the Adriatic-Balkan Region (ReSyLAB) | 2019)
   - *Finding*: Synthesizes national landslide inventory gaps, emergency remediation practices, and monitoring priorities across Croatia.
   - *Comparability*: spatial extent, no direct answer; National-scale Croatian landslide risk management synthesis providing policy and inventory context after the 2018 Hrvatska Kostajnica disaster.
   - *DOI*: `10.35123/resylab_2019_40`
7. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](http://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Demonstrates how Sentinel-1 C-band InSAR tracks slow pre-failure creep but suffers phase ambiguity and decorrelation across active landslide scarps during rapid movement.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 InSAR landslide study in Andorra explaining phase aliasing and scarp uncertainty when displacements exceed C-band limits.
8. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Shows that Sentinel-1 C-band DInSAR displacement retrieval depends on persistent coherent scatterers and LOS geometry, failing where rapid mass wasting destroys phase coherence.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 DInSAR landslide monitoring study explaining coherent scatterer constraints on vegetated slopes.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide Croatia March 2018`
- `Sentinel-1 InSAR landslide displacement decorrelation`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" area displacement households elevation`
- `"Hrvatska Kostajnica" landslide March 2018 "Croatian Geological Survey" OR "HGI-CGS" OR Copernicus OR EMSR`
- `site:euronews.com OR site:apnews.com OR site:dw.com OR site:balkans.aljazeera.net "Hrvatska Kostajnica" klizište OR landslide 2018`
