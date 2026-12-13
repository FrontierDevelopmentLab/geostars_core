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
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Inconclusive**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 9
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 5 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, sensor/methodology, no direct answer, spatial extent, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative open-access literature (Podolszki et al., 2021, Sensors 22(1):177) directly establishes that the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica covered ~5 ha (~300 x 300 m footprint) with a ~60-61 m elevation drop (175 m to 114 m a.s.l.), destroyed or heavily damaged ~10 households along Stari put Street, and registered only ~2 cm of LOS displacement in Sentinel-1 C-band SBAS-DInSAR because the sudden multi-meter failure exceeded the 2.8 cm half-wavelength limit. Candidate arm eve_llm_instruct failed to retrieve these indexed open-access findings, provided no GEE workflow, and directed users to the decommissioned Copernicus Open Access Hub and non-interferometric Sentinel Hub.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `total_landslide_area_ha` | - | 5 to 9 | ha | uncomparable | Direct Comparable Answer; Candidate abstained (null); Podolszki et al. (2021) report ~5 ha active landslide model area within ~300 x 300 m (~9 ha) bounding dimensions and a ~12.5 ha wider endangered zone. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m` | - | 60 to 61 | m | uncomparable | Direct Comparable Answer; Candidate abstained (null); Podolszki et al. (2021) report ~60-61 m total height difference from the crown at 175 m a.s.l. to the toe at 114 m a.s.l. (with a ~26 m main head scarp). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_los_displacement_cm` | - | 2 to 2.8 | cm | uncomparable | Direct Comparable Answer; Candidate abstained (null); Podolszki et al. (2021) report that Sentinel-1 A/B C-band SBAS-DInSAR (150 scenes, 2014-2020) captured only ~2 cm LOS displacement in the landslide center and missed the multi-meter 13 March 2018 failure because sudden displacement exceeded the ~2.8 cm half-wavelength ambiguity limit. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed_or_heavily_damaged` | - | 7 to 12 | households | uncomparable | Direct Comparable Answer; Candidate abstained (null); Podolszki et al. (2021) and contemporaneous Croatian news reports document ~10 households completely destroyed or heavily damaged (odd-numbered houses 11-19 removed and houses 7 and 9 damaged on Stari put Street). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `integrity` | INT-01, CMP-03 | Candidate arm provided an empty GEE workflow (no Mermaid DAG, no code, and complete abstention on all four target metrics). | Podolszki et al. (2021, Sensors 22(1):177, PMC8749565) openly publish all four requested values (~5 ha / ~300x300 m area, ~60-61 m elevation drop, ~2 cm Sentinel-1 DInSAR LOS displacement, and ~10 destroyed/heavily damaged households), proving that the candidate's abstention stemmed from retrieval failure (guessing URLs via curl without scholarly search) rather than missing public literature. | contradicts |
| `compatibility` | CMP-01 | GEE hosts only COPERNICUS/S1_GRD backscatter amplitude (lacking complex SLC phase for DInSAR), and the candidate pointed users to the decommissioned Copernicus Open Access Hub and Sentinel Hub for DInSAR products. | Official Copernicus Data Space Ecosystem documentation and DInSAR literature confirm that ESA's Copernicus Open Access Hub was decommissioned in 2023 (replaced by dataspace.copernicus.eu) and that DInSAR requires Level-1 SLC interferometric phase processing rather than detected GRD imagery served on Sentinel Hub or GEE. | confirms |
| `compatibility` | CMP-04 | C-band (~5.6 cm) DInSAR suffers phase decorrelation and half-wavelength (~2.8 cm) aliasing over rapid multi-meter landslides, requiring UAV/LiDAR/field surveys for true geometry and building damage. | Podolszki et al. (2021) directly confirm this exact physical limitation: across 150 Sentinel-1 A/B scenes, SBAS-DInSAR measured only ~2 cm LOS displacement in the landslide center and failed to capture the multi-meter 13 March 2018 slump because rapid displacement exceeded the 2.8 cm C-band half-wavelength limit, necessitating UAV orthophotos (5 cm), LiDAR (0.5 m DEM), and ERT. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI), Vol. 22, Issue 1, Article 177 (PMC8749565) | 2021)
   - *Finding*: The 13 March 2018 rotational/composite landslide on Kubarnovo brdo covered ~5 ha (~300 x 300 m footprint; ~12.5 ha endangered zone) with a ~60-61 m maximum height drop (crown at 175 m a.s.l. to toe at 114 m a.s.l.; ~26 m main head scarp), destroying or heavily damaging ~10 households along Stari put Street (houses 11-19 removed, 7 and 9 damaged). Across 150 Sentinel-1 A/B scenes (Dec 2014 - Jun 2020), C-band SBAS-DInSAR captured only ~2 cm LOS displacement in the landslide center because the sudden multi-meter collapse exceeded half the C-band radar wavelength (~2.8 cm).
   - *Comparability*: Directly investigates the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica, Croatia, explicitly reporting total landslide area, elevation drop, Sentinel-1 A/B C-band SBAS-DInSAR LOS displacement, and household destruction/damage.
   - *DOI*: `10.3390/s22010177`
2. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2020)
   - *Finding*: Demonstrates that Badenian-Sarmatian marls at the 26 m Hrvatska Kostajnica landslide head scarp contain calcite and shrink-swell clay minerals (smectite, illite, kaolinite, vermiculite) creating multiple weakened sliding planes under snowmelt saturation.
   - *Comparability*: metric definition, sensor/methodology, no direct answer; Analyzes the 26 m head-scarp geological column of the Hrvatska Kostajnica landslide for mineralogy and stratigraphy rather than remote-sensing displacement or damage totals.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Regional-Scale Landslide Susceptibility Mapping Using Limited LiDAR-Based Landslide Inventories for Sisak-Moslavina County, Croatia](https://doi.org/10.3390/su13084543)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Sustainability (MDPI) | 2021)
   - *Finding*: Confirms high landslide susceptibility in Neogene marly hillslopes across Sisak-Moslavina County and highlights airborne LiDAR DEMs as essential for mapping vegetated/rapid landslides.
   - *Comparability*: spatial extent, metric definition, no direct answer; Covers county-wide landslide susceptibility across Sisak-Moslavina County (which includes Hrvatska Kostajnica) using LiDAR inventories rather than single-event March 2018 DInSAR metrics.
   - *DOI*: `10.3390/su13084543`
4. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Shows that Sentinel-1 C-band DInSAR suffers severe coherence loss and phase unwrapping ambiguity when rapid landslide movements exceed the ~2.8 cm half-wavelength gradient between passes.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological C-band Sentinel-1 DInSAR/PSI landslide study in Central Europe; informs interferometric phase-gradient limits rather than Hrvatska Kostajnica figures.
   - *DOI*: `10.3390/rs11222670`
5. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 DInSAR measures 1D line-of-sight (LOS) phase displacement over coherent persistent scatterers using Single Look Complex (SLC) interferometric pairs.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological preprint on Sentinel-1 LOS displacement time-series analysis over coherent landslide scatterers.
6. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: Documents permanent state housing provision and reconstruction support for families whose homes in Hrvatska Kostajnica were destroyed or rendered uninhabitable by the March 2018 landslide.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government housing reconstruction bulletin covering households destroyed/damaged by the March 2018 landslide, without EO/DInSAR measurements.
7. **[Copernicus Sentinel-1 Mission & Data Collections (SLC and GRD)](https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-1)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | European Space Agency / Copernicus Data Space Ecosystem | 2023)
   - *Finding*: Confirms that Copernicus Data Space Ecosystem replaced the decommissioned Copernicus Open Access Hub in 2023 and that interferometric DInSAR requires Level-1 Single Look Complex (SLC) phase+amplitude data rather than detected GRD backscatter.
   - *Comparability*: spatial extent, temporal span, no direct answer; Official Copernicus/ESA data infrastructure specification clarifying Sentinel-1 product levels (SLC vs. GRD) and data hub migration.
8. **[Psychosocial Support Response to the March 13, 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Psychological First Aid in Complex Emergencies (EU Civil Protection / Croatian Red Cross) | 2018)
   - *Finding*: Confirms emergency evacuation and Croatian Red Cross deployment on 13 March 2018 in Hrvatska Kostajnica with zero fatalities despite sudden destruction of residential houses.
   - *Comparability*: metric definition, sensor/methodology, no direct answer; Civil-protection and humanitarian response summary confirming event date and evacuations without remote-sensing metrics.
9. **[Klizište u Hrvatskoj Kostajnici uništilo desetak kuća, premijer obećao pomoć](https://www.radio-banovina.hr/kliziste-u-hrvatskoj-kostajnici-unistilo-desetak-kuca-premijer-obecao-pomoc/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Radio Banovina | 2018)
   - *Finding*: Reports that rapid snowmelt and heavy rain on 13 March 2018 triggered a catastrophic landslide on Stari put Street in Hrvatska Kostajnica that destroyed or heavily damaged around ten ('desetak') houses.
   - *Comparability*: metric definition, sensor/methodology; Contemporaneous local news report from 13 March 2018 directly reporting household destruction counts (~10 houses) and hydro-meteorological triggers, without DInSAR or LiDAR metrics.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide March 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide 2018`
- `Hrvatska Kostajnica Sentinel-1 DInSAR displacement`
- `"Hrvatska Kostajnica" landslide March 2018 Sentinel-1 DInSAR area elevation drop households`
- `"Hrvatska Kostajnica" landslide March 2018 Croatian Geological Survey OR Copernicus OR Red Cross OR ReliefWeb`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" area elevation displacement households`
- `"Hrvatska Kostajnica" "klizište" "13. ožujka 2018" OR "ožujak 2018" kuće`
- `"Copernicus Open Access Hub" decommissioned 2023 "Copernicus Data Space Ecosystem" Sentinel-1 SLC DInSAR`
