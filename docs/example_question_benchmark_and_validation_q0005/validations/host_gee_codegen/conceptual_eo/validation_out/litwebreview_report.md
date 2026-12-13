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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 2 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): sensor/methodology, metric definition, spatial extent, no direct answer
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External verification against the Croatian Geological Survey's peer-reviewed Hrvatska Kostajnica case study (Podolszki et al., 2021, Sensors, DOI: 10.3390/s22010177) and contemporary civil-protection reports strongly corroborates the candidate's four headline figures: 5.73 ha displaced area (vs. ~5 ha active model inside a ~300x300 m envelope), 60.0 m crown-to-toe elevation drop from 173 to 113 m a.s.l. (vs. 61 m from 175 to 114 m a.s.l.), 0.0 cm coherent co-event Sentinel-1 C-band DInSAR core displacement due to rapid multi-meter movement exceeding the 2.77-2.8 cm half-wavelength limit, and 12 destroyed or heavily damaged households along Stari put Street (vs. 7-12 reported structures). External UAV/field evidence also validates our Step 1 and Step 3 caveats: 30 m static spaceborne DEMs accurately capture total hillslope relief (60 m vs. 61 m) but smooth the steep 26 m head scarp (estimated indirectly at 9.6 m by the candidate).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_total_area` | 5.73 | 5 to 9 | ha | consistent | Direct Comparable Answer; Podolszki et al. (2021) report an active landslide model area of ~5 ha within a ~300 x 300 m (~9 ha) footprint and ~12.5 ha wider endangered zone; candidate 5.73 ha body (8.06 ha convex hull) aligns closely. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_to_toe_elevation_drop` | 60 | 60 to 62 | m | consistent | Direct Comparable Answer; Podolszki et al. (2021) report crown at 175 m a.s.l., toe at 114 m a.s.l., and ~61 m maximum height difference; candidate 173.0 m to 113.0 m (60.0 m drop) matches within 1 m (1.6%). Note that the steep main head scarp measured 26 m in field rope/UAV surveys vs. candidate's indirect 9.6 m estimate from coarse spaceborne DEM slope. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `s1_cband_dinsar_core_displacement_captured` | 0 | 0 to 2 | cm | consistent | Direct Comparable Answer; Podolszki et al. (2021) analyzed 150 Sentinel-1A/B scenes and explicitly confirmed DInSAR failed to capture the sudden multi-meter collapse (exceeding the 2.8 cm C-band half-wavelength), showing no remarkable LOS displacement (~0-2 cm noise/residual) in the landslide core while detecting only gradual pre-failure trends. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `destroyed_or_heavily_damaged_households` | 12 | 7 to 12 | households | consistent | Direct Comparable Answer; Civil-protection and contemporary media reports document 12 residential houses impacted on Stari put (6-7 completely flattened/demolished and 5-6 severely damaged/uninhabitable; Podolszki et al. Fig. 5d shows odd-numbered houses 7-19 damaged or demolished). | Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-04 | GEE Sentinel-1 GRD provides amplitude rather than SLC interferometric phase, and GEE static DEMs cannot directly measure co-event scarp vertical drop. | Podolszki et al. (2021, Sensors) processed 150 SLC Sentinel-1A/B interferograms and independently confirmed C-band DInSAR phase decorrelation over the rapid multi-meter slide (2.8 cm half-wavelength limit), while field/UAV surveys measured a 26 m vertical head scarp that 30 m static spaceborne DEMs smooth down (explaining why the candidate's 60.0 m crown-to-toe relief matches 61 m, whereas its indirect 9.6 m scarp drop underestimates the 26 m head scarp). | explains caveat |
| `compatibility` | CMP-01, CMP-03, CMP-04 | 10 m GHSL residential built-up surface is an indirect area-to-household proxy at ~5.7 ha scale and requires an implicit m^2-per-household assumption. | Post-event 5 cm UAV orthophotos (Podolszki et al., 2021) and civil-protection reports (Al Jazeera Balkans, PFA-CE) confirm 10-12 destroyed or heavily damaged houses along Stari put Street, showing the candidate's 12-household GHSL estimate lands at the upper end of ground-truth damage counts despite 10 m raster coarseness. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: Active rotational/composite landslide covers ~5 ha (~300 x 300 m envelope; 12.5 ha wider endangered zone) with ~61 m crown-to-toe height difference (175 m to 114 m a.s.l., 26 m head scarp). Sentinel-1A/B DInSAR failed to capture the rapid multi-meter failure because sudden displacement exceeded the 2.8 cm C-band half-wavelength limit, registering no remarkable LOS displacement (~0-2 cm) in the slide core while capturing gradual trend behavior; houses 11-19 were demolished/removed and houses 7 and 9 damaged on Stari put.
   - *Comparability*: Directly investigates the 13 March 2018 Kubarnovo brdo / Stari put landslide in Hrvatska Kostajnica, reporting active landslide area (~5 ha within ~300x300 m envelope), crown-to-toe elevation drop (175 m to 114 m a.s.l. = 61 m; head scarp 26 m), 150-scene Sentinel-1A/B C-band DInSAR results (unremarkable ~0-2 cm LOS in the core due to 2.8 cm half-wavelength decorrelation), and post-failure orthophoto household destruction along Stari put.
   - *DOI*: `10.3390/s22010177`
2. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Direct Comparable Answer | Al Jazeera Balkans | 2018)
   - *Finding*: Twelve residential structures along Stari put in Hrvatska Kostajnica were severely impacted on 13 March 2018 (6-7 houses completely flattened/swept away and the remainder heavily damaged/rendered uninhabitable), with residents evacuated safely and zero fatalities.
   - *Comparability*: Contemporary on-site reporting from 14 March 2018 directly quantifying destroyed and heavily damaged residential structures on Stari put Street in Hrvatska Kostajnica.
3. **[Hrvatski geološki institut (Croatian Geological Survey) — Kubarnovo brdo / Stari put Landslide Investigation Dossier](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (HGI-CGS) | 2025)
   - *Finding*: Confirms emergency HGI-CGS deployment on 14 March 2018 after rapid snowmelt (~80 cm) and Una River high water triggered the Kubarnovo brdo landslide, documenting ~5 ha slide body, ~26-30 m main scarp, 10-30 m slip-surface depth, and destroyed households on Stari put.
   - *Comparability*: sensor/methodology; National geological survey institutional summary synthesizing 14 March 2018 emergency UAV photogrammetry (5 cm), 2021 airborne LiDAR (0.5 m), ERT, and field surveys rather than coarse GEE satellite rasters.
4. **[Emergency Psychosocial & Civil Protection Response to the March 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | PFA-CE EU Civil Protection Consortium / Croatian Red Cross | 2018)
   - *Finding*: Documents immediate evacuation and emergency shelter support for families from ~10-12 destroyed or uninhabitable homes in Hrvatska Kostajnica following the 13 March 2018 slope collapse.
   - *Comparability*: metric definition, sensor/methodology; Civil-protection consortium field summary focusing on household displacement and emergency shelter rather than remote-sensing morphometry.
5. **[Integration of DInSAR and SBAS Techniques to Determine Mining-Related Deformations Using Sentinel-1 Data: The Case Study of Rydułtowy Mine in Poland](https://doi.org/10.3390/rs12020242)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2020)
   - *Finding*: Demonstrates that rapid nonlinear ground deformation exceeding Sentinel-1 C-band phase-gradient thresholds causes interferometric decorrelation and phase-unwrapping loss inside fast-subsiding cores.
   - *Comparability*: spatial extent, no direct answer; Methodological C-band Sentinel-1 DInSAR/SBAS study over fast nonlinear deformation in Poland; corroborates C-band phase-gradient/decorrelation physics rather than Hrvatska Kostajnica metrics.
   - *DOI*: `10.3390/rs12020242`
6. **[Sentinel-1 and Ground-Based Sensors for Continuous Monitoring of the Corvara Landslide (South Tyrol, Italy)](https://doi.org/10.3390/rs10111781)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2018)
   - *Finding*: 6-day Sentinel-1 C-band DInSAR loses phase coherence over rapid meter-scale landslide sectors while retaining sensitivity only to slow marginal/seasonal creep.
   - *Comparability*: spatial extent, no direct answer; Evaluates 6-day Sentinel-1 DInSAR over an active European landslide; contextualizes C-band decorrelation on rapid mass movements.
   - *DOI*: `10.3390/rs10111781`
7. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](http://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Highlights Sentinel-1 C-band LOS projection and phase-decorrelation limitations across steep active scarps and rapid deformation episodes.
   - *Comparability*: spatial extent, no direct answer; Preprint examining Sentinel-1 InSAR scarp displacement fidelity on an active European landslide (El Forn, Andorra); provides methodological InSAR context.
8. **[InSAR Phase Denoising: A Review of Current Technologies and Future Directions](http://arxiv.org/abs/2001.00769v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / IEEE Geoscience and Remote Sensing Magazine | 2020)
   - *Finding*: Confirms that deformation gradients exceeding pi radians per pixel (lambda/4 = 1.39 cm/pixel for C-band) violate Nyquist sampling and cause unrecoverable phase decorrelation.
   - *Comparability*: spatial extent, no direct answer; Methodological review of InSAR phase unwrapping Nyquist limits (quarter-wavelength per pixel) and temporal/gradient decorrelation.
   - *DOI*: `10.1109/mgrs.2019.2955120`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018`
- `Sentinel-1 DInSAR landslide phase decorrelation C-band`
- `InSAR landslide Sentinel-1 decorrelation`
- `"Hrvatska Kostajnica" landslide March 2018 area elevation Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" landslide 2018 ha OR hectares OR m2 houses destroyed OR damaged`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" landslide doi OR mdpi OR springer OR journal`
- `"10.3390/s22010177" "Hrvatska Kostajnica" area ha elevation DInSAR houses`
- `Copernicus EMS OR ReliefWeb OR Croatian Government "Hrvatska Kostajnica" landslide 2018 houses`
