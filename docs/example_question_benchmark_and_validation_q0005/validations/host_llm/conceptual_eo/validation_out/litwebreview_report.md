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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 9
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 5 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, spatial extent, sensor/methodology, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative multi-sensor investigations by the Croatian Geological Survey (Podolszki et al., Sensors 2021/2022) strongly corroborate the candidate's Sentinel-1 C-band DInSAR physics and ~cm-scale apparent displacement (2 cm published vs. 0 / 1–6 cm claimed; 2.8 cm half-wavelength limit), crown-to-toe elevation drop (~60–61 m published vs. 60–90 m relief range), and household toll (~10 total impacted / 7 rehoused families vs. 11–12 claimed). However, parametric recall overestimates the active landslide footprint (15–20 ha claimed vs. ~5 ha active body and ~12.5 ha endangered zone) and understates the sheer main head scarp drop (10–15 m claimed vs. 26–30 m observed).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_active_area_ha` | 17.5 | 5 to 9 | ha | divergent | Direct Comparable Answer; Candidate headline estimate of 15–20 ha (midpoint 17.5 ha) overestimates the ~5 ha active landslide footprint (~300 x 300 m = 9 ha bounding box) mapped by CGS/Podolszki et al. (2021/2022), and slightly exceeds even the ~12.5 ha broader endangered hazard zone (though the candidate's wider ~10–23 ha uncertainty note overlaps the 12.5 ha hazard zone). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_to_toe_elevation_drop_m` | 75 | 60 to 61 | m | consistent | Direct Comparable Answer; Candidate's crown-to-toe topographic relief range (60–90 m, from ~180–200 m down to ~110 m a.s.l.) brackets the published ~60–61 m total height difference (crown at 175 m a.s.l., toe at 114 m a.s.l.) at its lower bound, with midpoint 75 m within 23% of 61 m. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `main_scarp_vertical_drop_m` | 12.5 | 26 to 30 | m | divergent | Direct Comparable Answer; Candidate's local main scarp height estimate (~10–15 m max, 4–12 m general vertical lowering) underestimates the 26 m geological column and nearly 30 m maximum head scarp height documented by CGS field and UAV surveys. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_los_displacement_cm` | 2 | 0 to 2.8 | cm | consistent | Direct Comparable Answer; Candidate states co-event slide-core displacement was unmeasurable (0 / decorrelated) or at most ~1–6 cm in LOS due to the 2.8 cm C-band half-wavelength limit; Podolszki et al. (2021/2022) report that Sentinel-1A/1B SBAS-DInSAR failed to capture the multi-meter collapse (>2.8 cm half-wavelength) and registered only 2 cm of apparent LOS displacement in the landslide center. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | 11.5 | 7 to 11 | households | consistent | Direct Comparable Answer; Podolszki et al. (2021/2022) report ~10 households completely destroyed or heavily damaged on Stari put Street (5 odd-numbered houses 11–19 demolished/removed and houses 7 & 9 damaged, plus 7 permanently rehoused families per MPGI 2019); candidate's 11–12 houses (6–7 destroyed + 4–5 heavily damaged) is slightly on the high side (~15% above ~10) while closely matching the 6–7 completely destroyed count. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-01, PHY-04 | Step 1 verified Sentinel-1A/1B operational availability in March 2018 and C-band half-wavelength (2.8 cm) / Nyquist (1.4 cm/pixel) phase-aliasing physics. | Podolszki et al. (2021/2022, Sensors 22:177) analyzed 150 Sentinel-1A/1B scenes (Dec 2014 – Jun 2020) via SBAS-DInSAR and explicitly confirmed that sudden multi-meter movement on 13 March 2018 exceeded the 2.8 cm half-wavelength limit, yielding only 2 cm apparent central displacement. | confirms |
| `compatibility` | CMP-01, CMP-03 | Step 3 confirmed that UAV photogrammetry, LiDAR DEMs, and geophysical surveys are required instead of C-band DInSAR for rapid meter-scale landslides, and noted sensitivity to active-core vs. hazard-boundary area definitions. | Croatian Geological Survey (HGI-CGS) deployed 5 cm UAV photogrammetry on 14 March 2018, 0.5 m aerial LiDAR DEMs in 2021, and ERT tomograms, distinguishing the ~5 ha active slide body from the ~12.5 ha endangered zone—explaining part (though not all) of the candidate's upward bias toward 15–20 ha. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: The 13 March 2018 rotational/composite landslide on SE Kubarnovo brdo covered ~5 ha (~300 x 300 m, 283 m cross-section length; ~12.5 ha endangered zone), dropped ~60–61 m from crown (175 m a.s.l.) to toe (114 m a.s.l.) with an almost 30 m (26 m column) main scarp, destroyed or heavily damaged ~10 households on Stari put Street, and registered only ~2 cm LOS displacement in Sentinel-1A/1B SBAS-DInSAR because sudden multi-meter movement exceeded the 2.8 cm C-band half-wavelength threshold.
   - *Comparability*: Primary peer-reviewed multi-sensor case study of the 13 March 2018 Hrvatska Kostajnica landslide by Croatian Geological Survey researchers, reporting landslide area (~5 ha active body; ~300 x 300 m extent; ~12.5 ha endangered zone), crown-to-toe elevation drop (~60–61 m from 175 m to 114 m a.s.l.; ~26–30 m head scarp), Sentinel-1A/1B SBAS-DInSAR displacement (~2 cm detected vs. 2.8 cm half-wavelength limit), and household toll (~10 houses destroyed or heavily damaged along Stari put Street).
   - *DOI*: `10.3390/s22010177`
2. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2020)
   - *Finding*: Confirms that the 26 m exposed main scarp of the Hrvatska Kostajnica landslide consists of Middle Miocene (late Badenian to early Sarmatian) pelitic marls rich in calcite and swelling smectite/illite clays prone to saturation-induced failure.
   - *Comparability*: metric definition, no direct answer; Characterizes the 26 m Badenian–Sarmatian marl and clayey limestone geological column sampled at the March 2018 Hrvatska Kostajnica landslide main scarp without reporting DInSAR or area totals.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR loses interferometric coherence and aliases phase when landslide displacement exceeds lambda/4 (~1.4 cm) per pixel between 6-day acquisitions, restricting valid LOS measurements to slow marginal zones.
   - *Comparability*: spatial extent, no direct answer; Central European Sentinel-1 C-band DInSAR landslide benchmark demonstrating phase-gradient saturation and vegetation decorrelation on rapid slope failures.
   - *DOI*: `10.3390/rs11222670`
4. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Highlights that Sentinel-1 DInSAR measures 1D LOS projections over coherent scatterers and requires combining ascending/descending geometries on slow deformations while failing over incoherent rapid collapse cores.
   - *Comparability*: spatial extent, no direct answer; Preprint evaluating Sentinel-1 LOS persistent-scatterer DInSAR capabilities and geometric constraints on European hillslope landslides.
5. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](http://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / Remote Sensing Applications: Society and Environment | 2026)
   - *Finding*: Confirms that rapid catastrophic landslides require SAR amplitude/coherence change or optical imagery rather than DInSAR phase unwrapping to map the disturbed scar footprint.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Methodological preprint on fusing Sentinel-1 SAR backscatter/coherence change with Sentinel-2 optical data when rapid landslides decorrelate interferometric phase.
   - *DOI*: `10.1016/j.rsase.2026.102037`
6. **[Klizište u Hrvatskoj Kostajnici (Emergency Geological & UAV Survey of the Hrvatska Kostajnica Landslide)](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2018)
   - *Finding*: Documents emergency 14 March 2018 CGS deployment following rapid snowmelt (~80 cm snowpack) and Una River flooding, establishing UAV 3D surface models and hazard zonation for destroyed/endangered homes along Stari put.
   - *Comparability*: no direct answer; Official Croatian Geological Survey emergency reconnaissance report from 14 March 2018 establishing UAV photogrammetric orthophoto (5 cm) and field boundary mapping of the Kubarnovo brdo slide.
7. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta (Housing Provision for Families Impacted by the Hrvatska Kostajnica Landslide)](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: Confirms that 7 Hrvatska Kostajnica families whose homes were destroyed in the 13 March 2018 landslide were permanently rehoused by the state into 6 renovated houses and 1 apartment, alongside demolition of destroyed family houses.
   - *Comparability*: metric definition; Official Croatian Government housing reconstruction bulletin reporting the exact number of permanently displaced households rehoused by the state after the 13 March 2018 Hrvatska Kostajnica slide (excludes damaged-but-repairable/vacant structures).
8. **[Values and challenges of DInSAR derived velocity estimates for landslide hazard assessment and mapping](https://doi.org/10.5194/egusphere-egu22-11186)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | EGU General Assembly (EGUsphere) | 2022)
   - *Finding*: Synthesizes physical limits of C-band DInSAR velocity estimation on steep, vegetated, snow-affected slopes when sudden failure exceeds the interferometric ambiguity threshold.
   - *Comparability*: spatial extent, no direct answer; European Geosciences Union geohazard community synthesis on C-band DInSAR velocity aliasing and snow/vegetation coherence loss.
   - *DOI*: `10.5194/egusphere-egu22-11186`
9. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports the sudden 13 March 2018 collapse above Hrvatska Kostajnica during Una River flood emergency, noting around 6–10 residential houses destroyed or severely damaged and ~23 residents evacuated with zero fatalities.
   - *Comparability*: temporal span, metric definition; Immediate post-event journalism (14 March 2018) reporting initial emergency civil-protection counts of destroyed and damaged homes and resident evacuations in Hrvatska Kostajnica.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide March 2018 area Croatia`
- `"Hrvatska Kostajnica" landslide 2018 Sentinel-1 DInSAR area elevation drop`
- `"Hrvatska Kostajnica" landslide March 2018 houses destroyed hectares m2`
- `"Hrvatska Kostajnica" landslide Copernicus EMS OR ESA OR "Croatian Geological Survey" 2018`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" landslide doi OR journal OR DInSAR`
- `"Hrvatska Kostajnica" landslide "DInSAR" "Sentinel-1" cm OR mm`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" "households" OR "houses" "area" "DInSAR"`
- `"Hrvatska Kostajnica" landslide 2018 site:vlada.gov.hr OR site:hgi-cgs.hr OR site:balkans.aljazeera.net`
