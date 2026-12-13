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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 5 | Contextual Only: 2 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, sensor/methodology, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative open-access literature (Podolszki et al., 2021, Sensors 22(1), 177, DOI: 10.3390/s22010177) and official Croatian Geological Survey / Ministry of Construction records contradict eve_llm_fallback's fallback claims and resolve all four quantitative sub-questions that the candidate missed. The Kubarnovo brdo landslide occurred on 13 March 2018 (not March 1), covered an active modeled area of ~5 ha (0.05 km2; ~300 x 300 m = 0.09 km2 bounding box, 5.6x-10x smaller than the candidate's ~0.5 km2 guess), exhibited a ~60-61 m crown-to-toe elevation drop (175 m to 114 m a.s.l., with a 26 m head scarp), and destroyed or heavily damaged ~10 households along Stari put Street. Contrary to the candidate's claim that Sentinel-1 DInSAR figures are absent from open-access documents, Podolszki et al. (2021) analyzed 150 Sentinel-1A/B scenes via SBAS-DInSAR and reported only 2 cm of LOS displacement in the landslide center because the sudden multi-meter collapse exceeded Sentinel-1's 2.8 cm C-band half-wavelength ambiguity limit.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `total_affected_area_km2` | 0.5 | 0.05 to 0.09 | km2 | contradictory | Direct Comparable Answer; Candidate's ungrounded fallback estimate of ~0.5 km2 (50 ha) overestimates the LiDAR/UAV-modeled active landslide area (~5 ha = 0.05 km2) by 10x and its ~300 x 300 m bounding dimensions (0.09 km2) by 5.6x (even the wider redefined endangered hazard zone is only ~12.5 ha = 0.125 km2). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `integrity` | INT-01 | Candidate arm (eve_llm_fallback) contains no Mermaid DAG or runnable GEE pipeline, failing structural graph integrity under gee_pipeline mode. | Podolszki et al. (2021, DOI: 10.3390/s22010177) demonstrate that answering this multi-part question requires integrating Sentinel-1A/B SLC SBAS-DInSAR with high-resolution UAV/LiDAR DEM differencing and orthophoto building inspection—none of which were formulated or executed by the fallback LLM. | confirms |
| `compatibility` | CMP-01, CMP-03 | Step 3 flagged missing DInSAR/DEM processing steps (CMP-03 critical) and noted that GEE's COPERNICUS/S1_GRD lacks SLC phase while Copernicus Open Access Hub is decommissioned (CMP-01 warning). | Podolszki et al. (2021) and HGI-CGS (2018) confirm that elevation drop (~60-61 m), active area (~5 ha), and building destruction (~10 households) came from 5 cm UAV orthophotos and 0.5 m LiDAR DEMs, while DInSAR required 150 Sentinel-1A/B SLC scenes rather than GRD intensity imagery. | confirms |
| `compatibility` | CMP-04 | Step 3 warned that C-band SAR (~5.6 cm wavelength) suffers interferometric phase aliasing and decorrelation over rapid meter-scale landslides, and questioned the candidate's claim that open-access DInSAR results do not exist. | Podolszki et al. (2021, open-access CC-BY in MDPI Sensors), Fárová et al. (2019), and Lau et al. (2023) directly corroborate CMP-04: Sentinel-1 C-band SBAS-DInSAR captured only 2 cm LOS displacement in the Hrvatska Kostajnica slide center because the sudden multi-meter collapse exceeded the 2.8 cm half-wavelength threshold. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey (HGI-CGS) | 2021)
   - *Finding*: Documents that the 13 March 2018 Kubarnovo brdo landslide covered ~5 ha (0.05 km2; ~300 x 300 m bounding area = 0.09 km2; ~12.5 ha wider endangered zone) with a ~60-61 m crown-to-toe elevation drop (175 m to 114 m a.s.l.; ~26 m head scarp), destroyed or heavily damaged ~10 households on Stari put Street, and registered only 2 cm LOS displacement in Sentinel-1A/B C-band SBAS-DInSAR (150 scenes, Dec 2014-Jun 2020) because the rapid multi-meter collapse exceeded the 2.8 cm C-band half-wavelength limit.
   - *Comparability*: Open-access peer-reviewed HGI-CGS study directly answering all four sub-questions for the 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo / Stari put) landslide: area (~5 ha active body; ~300 x 300 m bounding dimensions), elevation drop (~60-61 m crown-to-toe; 26 m head scarp), Sentinel-1A/B C-band SBAS-DInSAR displacement (2 cm LOS in slide center), and destroyed/heavily damaged households (~10).
   - *DOI*: `10.3390/s22010177`
2. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Geologia Croatica | 2020)
   - *Finding*: Logs a 26 m exposed geological column at the Hrvatska Kostajnica landslide head scarp composed of Upper Badenian to Lower Sarmatian marls and clayey limestones containing smectite and illite shrink-swell clays.
   - *Comparability*: metric definition, no direct answer; Analyzes the 26 m vertical geological column exposed at the March 2018 Hrvatska Kostajnica landslide main scarp, confirming scarp relief and shrink-swell marl lithology without reporting total slide area or DInSAR displacement.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Klizište u Hrvatskoj Kostajnici](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (HGI-CGS) | 2018)
   - *Finding*: Reports HGI-CGS emergency geological survey and 14 March 2018 UAV orthophoto acquisition over the Kubarnovo brdo–Stari put landslide activated on 13 March 2018.
   - *Comparability*: sensor/methodology, no direct answer; Official Croatian Geological Survey rapid-response field reconnaissance and UAV photogrammetry bulletin on the 13 March 2018 Hrvatska Kostajnica landslide; confirms event date, hydro-meteorological trigger, and residential destruction prior to full SBAS-DInSAR/LiDAR quantification.
4. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: Confirms permanent state housing reconstruction for 7 families whose homes were destroyed or rendered uninhabitable by the 13 March 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government housing reconstruction record for the 13 March 2018 Hrvatska Kostajnica landslide; documents permanently state-rehoused families (7) rather than remote-sensing morphometry.
5. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the sudden 13 March 2018 Hrvatska Kostajnica landslide destroyed or heavily damaged around ten (desetak) houses amid rapid snowmelt and Una River flooding, with no fatalities.
   - *Comparability*: sensor/methodology, metric definition; Contemporaneous regional news report (14 March 2018) corroborating the 13 March 2018 collapse date, rapid snowmelt and Una River flood trigger, and destruction/heavy damage of roughly ten (~10) family houses on Stari put.
6. **[Geodetsko-geološki monitoring klizišta u Hrvatskoj Kostajnici](https://repozitorij.geof.unizg.hr/object/geof:452/FILE0/download)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | University of Zagreb, Faculty of Geodesy | 2019)
   - *Finding*: Documents post-failure geodetic and remote-sensing deformation assessment of the March 2018 Hrvatska Kostajnica slope failure above the Una River.
   - *Comparability*: metric definition, no direct answer; Academic geodetic study of the March 2018 Hrvatska Kostajnica landslide providing local geodetic/photogrammetric context alongside HGI-CGS investigations.
7. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Confirms that Sentinel-1 C-band DInSAR loses phase coherence and underestimates rapid, large-magnitude landslide displacements exceeding the half-wavelength gradient.
   - *Comparability*: spatial extent, no direct answer; Contextual European Sentinel-1 DInSAR landslide study demonstrating C-band interferometric decorrelation and phase-unwrapping failure during rapid meter-scale slope movements.
   - *DOI*: `10.3390/rs11222670`
8. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Highlights Sentinel-1 InSAR phase-gradient and coherence constraints on active deep-seated landslides and the necessity of combining radar with high-resolution DEM/subsurface data.
   - *Comparability*: spatial extent, no direct answer; Methodological preprint on Sentinel-1 SLC InSAR limitations and subsurface coupling in deep-seated landslides; supports Step 3 SAR physics caveats.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica March 2018 landslide Sentinel-1 DInSAR displacement`
- `"Hrvatska Kostajnica" March 2018 landslide "Sentinel-1" DInSAR displacement area elevation drop`
- `"Hrvatska Kostajnica" landslide March 13 2018 Copernicus EMS OR Croatian Geological Survey households destroyed damaged`
- `"Hrvatska Kostajnica" "Kubarnovo brdo" OR "PMC8749565" landslide area ha m2 elevation drop DInSAR households`
- `"Hrvatska Kostajnica" landslide March 2018 "The Landslide Blog" OR "Petley" OR "Croatian Geological Survey" OR "hgi-cgs"`
- `"Hrvatska Kostajnica" landslide March 13 2018 houses destroyed Reuters OR AP OR "Total Croatia News" OR IFRC`
- `site:hgi-cgs.hr OR site:gov.hr OR site:reliefweb.int "Hrvatska Kostajnica" 2018 landslide`
- `site:reuters.com OR site:total-croatia-news.com OR site:balkans.aljazeera.net "Hrvatska Kostajnica" landslide March 2018`
