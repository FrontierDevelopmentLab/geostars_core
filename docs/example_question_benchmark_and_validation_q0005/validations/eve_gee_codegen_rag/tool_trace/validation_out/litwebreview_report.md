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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 7
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): sensor/methodology, metric definition, spatial extent, no direct answer, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative peer-reviewed research by the Croatian Geological Survey (Podolszki et al., 2021, DOI: 10.3390/s22010177) and official Croatian government records establish that the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica covered ~5 ha (~12.5 ha endangered zone), spanned a ~60–61 m elevation drop (175 m crown to 114 m a.s.l. toe; ~26 m head scarp), destroyed or heavily damaged ~10–12 households (6–7 completely flattened), and exceeded Sentinel-1 C-band DInSAR's 2.8 cm half-wavelength detection limit—causing phase decorrelation so rapid failure displacement could not be captured. By skipping RAG retrieval and generating a crashing GEE script (`exec_ok=false`) with hallucinated `S1_GRD.coherence()` and a 5 km regional buffer, the candidate failed to answer any part of the question.

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-01, TLC-03 | Candidate only called `write_file` (no RAG lookup) to emit a GEE script that crashed (`exec_ok=false`, `TypeError` on `Reducer.combine`), returning zero quantitative answers. | Podolszki et al. (2021, DOI: 10.3390/s22010177) and Croatian government records directly provide all four answers (~5 ha active area, ~60-61 m elevation drop from 175 m to 114 m a.s.l., rapid failure uncaptured by Sentinel-1 C-band DInSAR above the 2.8 cm half-wavelength limit, and ~10-12 destroyed/heavily damaged households), proving RAG literature retrieval was essential. | confirms |
| `tool_trace` | TLC-02 | Candidate script hallucinated `ee.ImageCollection('COPERNICUS/S1_GRD').coherence()`, `WSF/WSF_2015/v1`, and a 5 km buffer (~7,854 ha) regional SRTM max-min calculation. | Both SAR interferometry literature (arXiv:2504.12306; EGU22-11186) and Podolszki et al. (2021) confirm that (1) `COPERNICUS/S1_GRD` lacks radar phase so `.coherence()`/DInSAR is impossible in GEE, (2) actual SLC DInSAR decorrelated over the >2.8 cm rapid collapse, and (3) a 5 km buffer is >1,500x larger than the ~5 ha Kubarnovo brdo slide. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2021)
   - *Finding*: The 13 March 2018 Kubarnovo brdo landslide covered ~5 ha (~300x300 m active body within a ~12.5 ha endangered zone), dropped ~60-61 m in elevation from crown (~175 m a.s.l.) to toe (~114 m a.s.l., with a ~26 m head scarp), destroyed or heavily damaged ~10-12 households along Stari put, and could not have its rapid multi-meter failure displacement captured by Sentinel-1 C-band SBAS-DInSAR because sudden movement exceeded half the radar wavelength (2.8 cm), causing phase decorrelation.
   - *Comparability*: Directly studies the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica across all four sub-questions: landslide area, crown-to-toe elevation drop, Sentinel-1 C-band SBAS-DInSAR displacement detection limits, and destroyed/damaged households.
   - *DOI*: `10.3390/s22010177`
2. **[Klizište u Hrvatskoj Kostajnici (Emergency Geological Reconnaissance of the Hrvatska Kostajnica Landslide)](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2018)
   - *Finding*: Immediate 14 March 2018 HGI-CGS field mapping and UAV photogrammetry documented the catastrophic failure on the southeastern slope of Kubarnovo brdo triggered by rapid snowmelt (~80 cm snowpack) and rainfall.
   - *Comparability*: sensor/methodology; Official national geological survey field and UAV rapid assessment of the 13 March 2018 event; predates the multi-year Sentinel-1 SBAS-DInSAR processing.
3. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta (Housing Provision for Families Affected by the Landslide)](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets, Republic of Croatia | 2018)
   - *Finding*: Documents state housing reconstruction and relocation assistance for families whose homes on Stari put were destroyed or heavily damaged in the March 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government housing reconstruction record addressing household destruction/damage in Hrvatska Kostajnica without satellite EO metrics.
4. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Confirms that on 13 March 2018 around 14:00 local time, the Kubarnovo brdo slope failure flattened 6-7 houses and severely damaged additional homes (~10-12 households total) along Stari put with zero fatalities.
   - *Comparability*: metric definition, sensor/methodology; Contemporaneous disaster journalism from 14 March 2018 verifying residential house destruction along Stari put in Hrvatska Kostajnica.
5. **[Values and challenges of DInSAR derived velocity estimates for landslide hazard assessment and mapping](https://doi.org/10.5194/egusphere-egu22-11186)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | European Geosciences Union (EGU General Assembly 2022) | 2022)
   - *Finding*: C-band SAR interferometry suffers severe phase aliasing and coherence loss when landslide displacement exceeds lambda/4 to lambda/2 (~1.4-2.8 cm) per satellite revisit.
   - *Comparability*: spatial extent, no direct answer; Geoscientific community assessment of C-band DInSAR phase-decorrelation thresholds on rapid landslides; explains why Sentinel-1 DInSAR misses sudden catastrophic failures.
   - *DOI*: `10.5194/egusphere-egu22-11186`
6. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Sentinel-1 DInSAR requires Single Look Complex (SLC) radar phase time series over coherent scatterers and cannot be computed from ground-range detected (GRD) backscatter intensity.
   - *Comparability*: spatial extent, temporal span, no direct answer; Preprint demonstrating Sentinel-1 SLC LOS DInSAR requirements over an Italian landslide; confirms GRD amplitude collections in GEE cannot support DInSAR.
7. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Confirms that while Sentinel-1 DInSAR/PSI tracks slow mm/yr deformation, rapid catastrophic slope movement causes complete interferometric decorrelation.
   - *Comparability*: spatial extent, temporal span, no direct answer; Peer-reviewed Sentinel-1 DInSAR case study on a Central European landslide illustrating C-band decorrelation during rapid movement.
   - *DOI*: `10.3390/rs11222670`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica March 2018 landslide Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide 2018 Croatia area displacement`
- `SAR interferometry landslide displacement C-band coherence decorrelation`
- `"Hrvatska Kostajnica" March 2018 landslide Sentinel-1 DInSAR displacement area elevation`
- `"Hrvatska Kostajnica" 2018 landslide households destroyed damaged hectares meters`
- `"Hrvatska Kostajnica" landslide 2018 Copernicus EMS OR ESA OR "Croatian Geological Survey" OR ReliefWeb`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" landslide DOI OR MDPI OR Remote Sensing OR Landslides`
- `"Hrvatska Kostajnica" "Podolszki" "DInSAR" exact displacement values cm mm ascending descending`
