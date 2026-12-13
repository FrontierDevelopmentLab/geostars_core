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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 7
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, spatial extent, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and official Croatian records strongly corroborate the candidate's ~61 m elevation drop (175 m to 114 m a.s.l.) and its explanation of Sentinel-1 C-band DInSAR phase decorrelation (>2.8 cm half-wavelength threshold). However, full-text verification of the candidate's own cited paper (Podolszki et al., 2021) and Croatian government/civil-protection records reveals three RAG-truncation shortcomings: multiplying '~300 x 300 m' into ~90,000 m² overestimates the ~5 ha (~50,000 m²) mapped landslide body by ~80%, Sentinel-1 SBAS-DInSAR specifically recorded only 2 cm LOS displacement at the landslide center (vs. meters of actual slip), and ~10 households (6–7 destroyed, 3–5 heavily damaged) were explicitly quantified.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Exact match with Podolszki et al. (2021), which reports ~61 m max height difference in Section 2.1 (175 m crown minus 114 m toe) and ~60 m in Section 5. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_elevation_asl_m` | 175 | 175 | m | consistent | Direct Comparable Answer; Exact match with crown elevation (175 m a.s.l.) reported in Podolszki et al. (2021). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation_asl_m` | 114 | 114 | m | consistent | Direct Comparable Answer; Exact match with toe elevation (114 m a.s.l.) reported in Podolszki et al. (2021). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_cband_half_wavelength_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Matches the 2.8 cm Sentinel-1 C-band half-wavelength phase-unwrapping threshold cited in Podolszki et al. (2021) and Fárová et al. (2019); however, candidate omitted the actual 2 cm LOS displacement measured at the landslide center. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `landslide_total_area_m2` | 90000 | 50000 to 62400 | m2 | partially consistent | Direct Comparable Answer; Candidate multiplied the approximate 300 x 300 m bounding dimensions into ~90,000 m² (9 ha), overestimating the actual ~5 ha (~50,000 m²) mapped irregular landslide body reported in Section 4 of Podolszki et al. (2021) (and 260 x 240 m = 62,400 m² in GFOS UNIOS) by ~44–80%. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `entailment` | ENT-01 | Partial RAG chunk retrieval missed Section 3.1 ('Only 2 cm displacement was detected in the center of landslide area') and Section 5 ('multiple households (~10)') of Podolszki et al. (2021). | External triangulation across the full text of Podolszki et al. (2021), Croatian Ministry of Construction housing records (7 rehoused occupied households), and contemporary civil protection/police dispatches (6–7 destroyed, up to 12 total damaged/destroyed including 3 uninhabited) confirms that both the 2 cm DInSAR center displacement and ~10 destroyed/heavily damaged households are well-established quantitative facts in the literature. | confirms |
| `entailment` | ENT-02 | Candidate extrapolated '~300 x 300 m' approximate dimensions into '~90,000 m²' (9 ha), whereas Section 4 of Podolszki et al. (2021) gives ~5 ha (~50,000 m²) for the mapped landslide body. | University of Osijek (GFOS UNIOS) engineering-geology documentation independently gives planimetric dimensions of 260 x 240 m (62,400 m² bounding box) with a 285 m scarp, confirming that the irregular rotational slide occupies ~5 ha (~50,000 m²) inside a ~260–300 m bounding box rather than a full 90,000 m² square. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI / Croatian Geological Survey HGI-CGS) | 2021)
   - *Finding*: Reports ~300 x 300 m approximate landslide dimensions but ~5 ha (~50,000 m²) actual mapped landslide model area (within a ~12.5 ha endangered zone), ~61 m maximum height difference (crown 175 m a.s.l. to toe 114 m a.s.l.), only 2 cm LOS displacement detected at the landslide center by Sentinel-1 C-band SBAS-DInSAR due to the 2.8 cm half-wavelength phase-aliasing limit during multi-meter collapse, and ~10 households completely destroyed or heavily damaged (houses 11–19 removed and 7, 9 damaged along Stari put Street).
   - *Comparability*: Directly investigates the March 13, 2018 Hrvatska Kostajnica landslide (Kubarnovo brdo / Stari put) and explicitly quantifies all four requested sub-questions using UAV, LiDAR, ERT, orthophotos, and 150 Sentinel-1A/B SBAS-DInSAR scenes.
   - *DOI*: `10.3390/s22010177`
2. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta u Hrvatskoj Kostajnici](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: Documents permanent state housing reconstruction for 7 inhabited Kostajnica households rendered homeless by the March 2018 landslide (consistent with ~10–12 total destroyed/damaged structures once 3 uninhabited houses recorded by police are included).
   - *Comparability*: metric definition; Official Croatian Government reconstruction bulletin covering the exact March 2018 Hrvatska Kostajnica landslide; tracks permanently rehoused occupied family households (7 families) rather than unoccupied damaged structures or EO metrics.
3. **[Inženjerskogeološka prospekcija na području Hrvatske Kostajnice: klizište Kubarnovo Brdo – Stara Cesta (HGI-CGS Dossier)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2025)
   - *Finding*: Confirms Croatian Geological Survey emergency engineering-geological prospection and multi-sensor monitoring at Kubarnovo Brdo–Stara Cesta in Hrvatska Kostajnica.
   - *Comparability*: no direct answer; Institutional HGI-CGS project dossier documenting the official engineering-geological investigation of the Kubarnovo Brdo–Stara Cesta landslide and GeoTwinn/safEarth monitoring programs.
4. **[Inženjerska geologija – Suvremeni egzodinamski procesi i pojave: Klizište Kubarnovo Brdo – Stari put (Hrvatska Kostajnica)](https://www.gfos.unios.hr/download/suvremeni-egzodinamski-procesi-i-pojave-4.pdf)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Faculty of Civil Engineering and Architecture Osijek, University of Osijek (GFOS UNIOS) | 2021)
   - *Finding*: Characterizes the 2018 Kubarnovo Brdo–Stari put landslide in Hrvatska Kostajnica with planimetric dimensions of 260 x 240 m (~62,400 m² bounding box), main scarp height of 30 m, and scarp length of 285 m, triggered by snowmelt infiltration and high Una River water levels.
   - *Comparability*: metric definition; Academic engineering-geology synthesis of major Croatian landslides covering the exact 2018 Kubarnovo Brdo–Stari put failure; reports planimetric length x width and main scarp geometry rather than Sentinel-1 DInSAR displacement.
5. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR loses interferometric coherence and suffers phase-unwrapping aliasing whenever rapid landslide movement exceeds ~2.8 cm (λ/2) between consecutive passes.
   - *Comparability*: spatial extent, temporal span, no direct answer; Central European Sentinel-1 C-band DInSAR/PSI landslide study providing sensor-physics context on C-band phase decorrelation during rapid slope failure rather than Hrvatska Kostajnica measurements.
   - *DOI*: `10.3390/rs11222670`
6. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Shows Sentinel-1 DInSAR reliably tracks slow persistent-scatterer LOS deformation on coherent slopes while rapid episodic movements require dense coherent scatterers and multi-orbit decomposition.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological arXiv preprint on Sentinel-1 LOS DInSAR time-series landslide monitoring; corroborates coherent-scatterer and LOS projection constraints.
7. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the March 13, 2018 landslide along Stari put in Hrvatska Kostajnica completely destroyed 6–7 houses and damaged up to 12 family houses in total (including 3 uninhabited structures), triggered by melting of a record 80 cm snowpack and Una River flood stage reaching 450–493 cm.
   - *Comparability*: temporal span, metric definition; Immediate March 14, 2018 disaster reporting quoting Sisak-Moslavina Police Administration and municipal officials on house destruction, snowpack depth, and Una River flood levels; lacks post-event LiDAR/DInSAR measurements.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide March 2018`
- `Sentinel-1 DInSAR landslide Croatia C-band rapid displacement`
- `Sentinel-1 InSAR rapid landslide phase aliasing decorrelation`
- `"10.3390/s22010177" "Hrvatska Kostajnica" DInSAR households area elevation`
- `"Hrvatska Kostajnica" March 2018 landslide area hectares m2 houses destroyed Sentinel-1 DInSAR`
- `"Kubarnovo brdo" OR "Stari put" "Hrvatska Kostajnica" landslide area ha m2 houses destroyed`
- `site:hgi-cgs.hr Hrvatska Kostajnica klizište 2018`
- `site:vlada.gov.hr Hrvatska Kostajnica klizište ožujak 2018 kuće`
- `"Hrvatska Kostajnica" March 13 2018 landslide Reuters OR BBC OR Total Croatia News OR Balkan Insight houses destroyed`
