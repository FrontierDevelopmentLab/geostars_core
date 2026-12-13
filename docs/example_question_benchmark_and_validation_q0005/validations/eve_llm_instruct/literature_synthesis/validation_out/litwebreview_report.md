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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 5 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, sensor/methodology, spatial extent, temporal span, no direct answer
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and official records completely resolve q0005: the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica covered ~5 ha (~300 x 300 m, within a ~12.5 ha endangered zone), dropped ~60–61 m in elevation (175 m crown to 114 m toe; ~26 m head scarp), registered only 2 cm of LOS displacement in Sentinel-1A/B C-band SBAS-DInSAR because rapid multi-meter failure exceeded the 2.8 cm half-wavelength phase-unwrapping limit, and destroyed or heavily damaged ~10 households along Stari put Street. Candidate arm eve_llm_instruct honestly abstained rather than hallucinating numbers, but erroneously blamed limited external indexing/accessibility and pointed users to Sentinel Hub / retired SciHub for pre-computed DInSAR products.

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `claims` | CLM-01 | Candidate abstained with zero quantitative claims, attributing non-retrieval to 'limited accessibility or indexing of the relevant reports and studies'. | Open-access peer-reviewed literature indexed in CrossRef and PubMed Central (Podolszki et al., Sensors 2022, DOI: 10.3390/s22010177) explicitly publishes all four requested values: ~5 ha (~300 x 300 m) area, ~60–61 m elevation drop (175 m to 114 m a.s.l.), 2 cm Sentinel-1 C-band DInSAR LOS displacement, and ~10 destroyed/heavily damaged households. | contradicts |
| `entailment` | ENT-02 | Candidate recommended checking 'Sentinel-1 DInSAR products' on Sentinel Hub (https://www.sentinel-hub.com/) or ESA's retired Copernicus Open Access Hub. | Podolszki et al. (2022) and Buono et al. (arXiv:2504.12306v1) confirm that Sentinel-1 DInSAR requires complex SLC interferometric time-series processing (150 Sentinel-1A/B scenes via SBAS-DInSAR) rather than standard Sentinel Hub GRD backscatter, and that C-band DInSAR only captured 2 cm in the slide center due to the 2.8 cm half-wavelength phase-unwrapping limit. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI), Vol. 22, Issue 1, 177 (PMC8749565) | 2022)
   - *Finding*: The 13 March 2018 rotational-composite landslide on Kubarnovo brdo covered ~300 x 300 m (~5 ha active landslide model area within a ~12.5 ha endangered zone), spanned a ~60–61 m maximum elevation drop (crown at 175 m a.s.l. to toe at 114 m a.s.l., with a ~26 m head scarp), destroyed or heavily damaged ~10 households along Stari put Street (houses 11–19 removed and 7, 9 damaged), and showed only 2 cm LOS displacement in Sentinel-1A/B C-band SBAS-DInSAR (150 scenes, Dec 2014–Jun 2020) because abrupt multi-meter co-event failure exceeded the 2.8 cm half-wavelength phase-unwrapping limit.
   - *Comparability*: Directly answers all four components of q0005 for the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica, Croatia using Sentinel-1A/B SBAS-DInSAR, UAV, LiDAR, historical orthophotos, and ERT.
   - *DOI*: `10.3390/s22010177`
2. **[Mineralogical and geochemical characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Geologia Croatica | 2020)
   - *Finding*: Characterizes the 26 m exposed main scarp column of late Badenian to early Sarmatian marls and clayey limestones containing high shrink-swell smectite/illite clays that preconditioned multiple sliding surfaces.
   - *Comparability*: metric definition, sensor/methodology; Examines the exact 13 March 2018 Hrvatska Kostajnica landslide head scarp (26 m geological column) via mineralogical/geochemical sampling rather than satellite DInSAR or household damage counts.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Sentinel-1 C-band DInSAR tracks slow millimeter-to-centimeter LOS displacements over coherent scatterers using complex SLC phase time series, whereas rapid non-coherent failures suffer phase decorrelation.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 DInSAR landslide case study in Italy; contextualizes C-band LOS persistent/distributed scatterer coherence requirements and phase-gradient limits.
4. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](http://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / Remote Sensing Applications: Society and Environment | 2026)
   - *Finding*: Fusing Sentinel-2 optical bare-soil scar detection with Sentinel-1 SAR backscatter amplitude detects rapid landslide scars where standard interferometric phase unwrapping fails.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; Methodological preprint on fusing Sentinel-1 SAR backscatter and Sentinel-2 optical disturbance signatures when rapid slope failures decorrelate interferometric phase.
   - *DOI*: `10.1016/j.rsase.2026.102037`
5. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta (Housing provision for families whose homes were damaged by landslides)](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets, Government of the Republic of Croatia | 2018)
   - *Finding*: Documents government emergency response and permanent housing reconstruction/provision for families whose homes were destroyed or rendered uninhabitable in the 13 March 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government bulletin documenting household destruction and state rehousing after the 13 March 2018 Hrvatska Kostajnica landslide; does not report remote-sensing area, elevation drop, or DInSAR metrics.
6. **[Croatian Geological Survey (HGI-CGS) Landslide Research Summary — László Podolszki](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2025)
   - *Finding*: Confirms national geological survey leadership of the 2018–2022 Hrvatska Kostajnica emergency UAV photogrammetry, LiDAR, ERT, and Sentinel-1 DInSAR landslide investigations.
   - *Comparability*: no direct answer; Institutional record from the national geological survey confirming HGI-CGS emergency UAV/field mapping on 14 March 2018 and subsequent multi-sensor Hrvatska Kostajnica investigations.
7. **[Croatian Red Cross Psychosocial Support Response to the March 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Psychological First Aid Central Europe / Croatian Red Cross | 2018)
   - *Finding*: Reports immediate 13 March 2018 evacuation and emergency shelter/psychosocial support for residents displaced when ~10 houses on Stari put were destroyed or severely damaged during concurrent Una River flooding.
   - *Comparability*: metric definition, sensor/methodology; Humanitarian/community response report on the 13 March 2018 Hrvatska Kostajnica evacuation and damaged households; lacks geospatial area, elevation, and SAR metrics.
8. **[Rockfall Remediation in Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | Geotech d.o.o. Geotechnical Engineering | 2019)
   - *Finding*: Documents concurrent slope instability and rockfall hazards in Hrvatska Kostajnica following extreme late-winter snowmelt and rainfall in March 2018.
   - *Comparability*: spatial extent, metric definition, no direct answer; Covers adjacent slope/rockfall hazard engineering in Hrvatska Kostajnica triggered during the same March 2018 hydrometeorological crisis.
9. **[Klizište u Hrvatskoj Kostajnici uništilo desetak kuća, premijer obećao pomoć (Landslide in Hrvatska Kostajnica destroyed around ten houses, Prime Minister promised aid)](https://www.radio-banovina.hr/kliziste-u-hrvatskoj-kostajnici-unistilo-desetak-kuca-premijer-obecao-pomoc/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Radio Banovina | 2018)
   - *Finding*: Reports that on 13 March 2018 a massive landslide on Stari put in Hrvatska Kostajnica destroyed or heavily damaged roughly ten family houses ('desetak obiteljskih kuća') and roads within minutes, with no casualties.
   - *Comparability*: metric definition, sensor/methodology; Contemporaneous 13 March 2018 on-site journalism corroborating household destruction (~10 houses), Stari put location, snowmelt/rain trigger, and Civil Protection HQ inspection.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica March 2018 landslide Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide 2018 Croatia`
- `"Hrvatska Kostajnica" March 2018 landslide area elevation drop Sentinel-1 DInSAR displacement`
- `"Hrvatska Kostajnica" 13 March 2018 landslide houses destroyed damaged Croatia`
- `"Hrvatska Kostajnica" landslide Copernicus EMS OR Croatian Geological Survey OR IFRC OR ReliefWeb 2018`
- `"Hrvatska Kostajnica" landslide InSAR OR DInSAR Sentinel-1 C-band`
- `"10.3390/s22010177" OR "s22010177" "Hrvatska Kostajnica" "DInSAR" displacement mm OR cm area ha households`
- `"Hrvatska Kostajnica" klizište "13. ožujka 2018" OR "ožujka 2018" kuće vlada.gov.hr OR civilna-zastita.gov.hr OR hrt.hr`
- `site:arxiv.org Sentinel-1 DInSAR landslide phase decorrelation rapid displacement`
