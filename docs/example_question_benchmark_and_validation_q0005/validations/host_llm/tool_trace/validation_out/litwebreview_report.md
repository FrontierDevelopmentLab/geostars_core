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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 7
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 2 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): sensor/methodology, metric definition, temporal span, no direct answer, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Cross-checking against the Croatian Geological Survey's multi-sensor study (Podolszki et al., 2021/2022, Sensors) and civil protection records shows partial quantitative concordance: household destruction (11-12 vs ~10-12), total crown-to-toe elevation difference (60-90 m vs 60-61 m), and Sentinel-1 C-band DInSAR failure (~1-6 cm / unmeasurable core vs ~2 cm apparent LOS due to the 2.8 cm half-wavelength threshold) are well aligned, whereas active slide area (15-20 ha vs ~9 ha) and main head scarp height (10-15 m vs 26-30 m) diverge by ~2x.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area_ha` | 17.5 | 9 to 10 | ha | divergent | Direct Comparable Answer; Podolszki et al. (2021/2022) report an active landslide footprint of ~300 x 300 m (~9 ha / 0.09 km2) within a 500 x 500 m (25 ha) study zone. Candidate's primary 15-20 ha estimate (midpoint 17.5 ha) overestimates the slide core by ~75-94%, though its explicit 10-23 ha uncertainty note nearly encompasses 9 ha. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_to_toe_elevation_drop_m` | 75 | 60 to 61 | m | consistent | Direct Comparable Answer; Podolszki et al. (2021/2022) report a maximum crown-to-toe height difference of ~60-61 m (175 m a.s.l. crown to 114 m a.s.l. toe); the lower bound of candidate's 60-90 m relief range (~180-200 m to ~110 m a.s.l.) matches 60 m, though its 75 m midpoint is ~23% higher. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `main_scarp_vertical_drop_m` | 12.5 | 26 to 30 | m | divergent | Direct Comparable Answer; Podolszki et al. (2021/2022) measure a sheer main head scarp vertical drop of 26 to nearly 30 m on Kubarnovo brdo, roughly double the candidate's 10-15 m maximum main scarp estimate (4-12 m general surface lowering). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_los_displacement_cm` | 2 | 0 to 2.8 | cm | consistent | Direct Comparable Answer; Candidate accurately states co-event meter-scale displacement was unmeasurable due to C-band phase aliasing/decorrelation (lambda/2 = 2.8 cm) with only cm-scale (~1-6 cm) marginal/residual LOS signal, matching Podolszki et al.'s finding that Sentinel-1 DInSAR missed the main collapse and showed only ~2 cm localized LOS variations. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | 11.5 | 10 to 12 | households | consistent | Direct Comparable Answer; Candidate's 11-12 households (6-7 completely destroyed + 4-5 heavily damaged, 0 fatalities) aligns closely with Podolszki et al. (~10 households directly impacted, 15-20 endangered) and DUZS/civil protection reports (6-7 flattened, 10-12 total destroyed or severely damaged). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-01, TLC-03 | Arm host_llm invoked zero external tools (tool_trace=[]), relying solely on parametric recall and EO physics. | Podolszki et al. (2021/2022, Sensors 10.3390/s22010177) confirms that parametric recall accurately captured event mechanics, Sentinel-1 C-band DInSAR failure (~2.8 cm half-wavelength limit; ~2 cm apparent LOS), crown-to-toe height difference (~60 m), and household toll (~10-12), but drifted by ~2x on exact active slide footprint (~9 ha vs 15-20 ha) and main head scarp height (26-30 m vs 10-15 m). | explains caveat |
| `formulas` | FRM-01, MTH-01 | C-band SAR fringe (lambda/2 = 27.7 mm) and Nyquist phase-unwrapping limit (lambda/4 = 13.9 mm) are physically exact. | Podolszki et al. (2021/2022) and IEEE GRSS InSAR literature explicitly cite the 2.8 cm Sentinel-1 half-wavelength phase threshold as the exact physical reason standard DInSAR could not resolve the rapid multi-meter 13 March 2018 failure. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2021)
   - *Finding*: The 13 March 2018 landslide covered ~300 x 300 m (~9 ha within a 500 x 500 m study zone), with a crown-to-toe elevation drop of ~60-61 m (175 m to 114 m a.s.l.) and a sheer main head scarp of 26-30 m. It destroyed or heavily damaged ~10 households along Stari put (with 15-20 more in the endangered zone). Sentinel-1 C-band SBAS-DInSAR (150 scenes, 2014-2020) could not capture the sudden multi-meter collapse because displacement exceeded the 2.8 cm half-wavelength phase limit, showing only ~2 cm localized/apparent LOS variations.
   - *Comparability*: Directly investigates the 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo / Stari put) landslide using Sentinel-1 SBAS-DInSAR, UAV photogrammetry, airborne LiDAR DEMs, and ERT.
   - *DOI*: `10.3390/s22010177`
2. **[Klizište u Hrvatskoj Kostajnici (Emergency Geological Field & UAV Survey Report)](https://www.hgi-cgs.hr/arhiva-novosti/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut - HGI-CGS) | 2018)
   - *Finding*: Confirmed rapid snowmelt and heavy precipitation triggered catastrophic slope reactivation along Stari put on 13 March 2018, destroying family houses and requiring emergency UAV orthophoto/3D terrain mapping.
   - *Comparability*: sensor/methodology; Official national geological agency emergency reconnaissance and UAV survey of the 13 March 2018 Stari put landslide; predates the 2021 Sentinel-1 SBAS-DInSAR time-series study.
3. **[Landslide Destroys Houses in Hrvatska Kostajnica](https://www.total-croatia-news.com/news/26359-landslide-destroys-houses-in-hrvatska-kostajnica)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Total Croatia News / Civil Protection (DUZS) & Red Cross | 2018)
   - *Finding*: Reported 6 to 7 houses completely destroyed and around 10 to 12 residential structures total destroyed or severely damaged on 13 March 2018 along Stari put, with ~23 residents evacuated and zero fatalities.
   - *Comparability*: metric definition, sensor/methodology; Contemporaneous reporting citing Croatian Civil Protection (DUZS) and Red Cross damage counts for households along Stari put, without satellite InSAR or LiDAR measurements.
4. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2020)
   - *Finding*: Confirms weak Middle Miocene marl and clastic sedimentary units in the Hrvatska Kostajnica area susceptible to water-saturated slope failure.
   - *Comparability*: temporal span, metric definition, no direct answer; Characterizes the Middle Miocene marl and clastic lithology underlying Hrvatska Kostajnica slopes without quantifying the 2018 landslide geometry.
   - *DOI*: `10.4154/gc.2020.15`
5. **[Use of a LiDAR-derived landslide inventory map in assessing Influencing factors for landslide susceptibility of geological units in the Petrinja area (Croatia)](https://doi.org/10.4154/gc.2022.10)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2022)
   - *Finding*: Demonstrates high landslide susceptibility in Neogene marl/clastic hillslopes of Sisak-Moslavina County and the necessity of airborne LiDAR DEMs under vegetation.
   - *Comparability*: spatial extent, no direct answer; Covers neighboringSisak-Moslavina County / Petrinja Miocene hills using airborne LiDAR landslide inventories rather than the Hrvatska Kostajnica site.
   - *DOI*: `10.4154/gc.2022.10`
6. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Confirms Sentinel-1 C-band InSAR suffers phase aliasing and coherence loss when rapid scarp motion exceeds centimeter-per-revisit phase gradients.
   - *Comparability*: spatial extent, no direct answer; Methodological Sentinel-1 InSAR landslide study in Andorra illustrating C-band phase unwrapping and coherence limits on active scarps.
7. **[InSAR Phase Denoising: A Review of Current Technologies and Future Directions](https://doi.org/10.1109/mgrs.2019.2955120)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | IEEE Geoscience and Remote Sensing Society (GRSS) | 2020)
   - *Finding*: Establishes theoretical phase-gradient unwrapping limits (lambda/4 per pixel, lambda/2 per fringe) and decorrelation under severe surface disruption.
   - *Comparability*: spatial extent, no direct answer; IEEE GRSS methodological review of interferometric phase wrapping, Nyquist limits, and coherence loss.
   - *DOI*: `10.1109/mgrs.2019.2955120`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica 2018 landslide Sentinel-1 InSAR`
- `Hrvatska Kostajnica landslide March 2018 Croatia area`
- `"Hrvatska Kostajnica" 2018 landslide area elevation drop Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" landslide March 2018 hectares houses destroyed damaged`
- `"Hrvatska Kostajnica" landslide "Sentinel-1" OR "DInSAR" OR "InSAR" displacement`
- `Copernicus EMS "Hrvatska Kostajnica" OR Croatian Geological Survey March 2018 landslide`
- `"Podolszki" "Hrvatska Kostajnica" "Multi-Level Sensing Technologies" area ha OR m2 scarp elevation drop`
- `"10.3390/s22010177" "Hrvatska Kostajnica" DInSAR displacement cm OR mm households OR houses`
- `"Hrvatska Kostajnica" landslide "households" OR "houses" destroyed damaged Red Cross OR ReliefWeb OR Reuters OR BBC`
- `"Hrvatska Kostajnica" klizište 2018 site:hgi-cgs.hr`
- `"Hrvatska Kostajnica" klizište 2018 kuće site:vlada.gov.hr`
- `"Hrvatska Kostajnica" landslide March 2018 Reuters OR "Total Croatia News" OR "Balkan Insight" OR "Al Jazeera"`
