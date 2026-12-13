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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): no direct answer, spatial extent, metric definition, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative open-access literature (Podolszki et al., 2022, Sensors 22(1):177) directly answers all four sub-questions for the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica: ~5 ha (0.05 km²) active area (~12.5 ha endangered), ~61 m elevation drop (175 m to 114 m a.s.l.), phase decorrelation preventing Sentinel-1 C-band DInSAR from capturing the sudden >2.8 cm multi-meter slip (leaving only mm–cm pre-/post-failure LOS variations across 150 scenes), and ~10–12 households destroyed or heavily damaged. Candidate arm eve_llm_fallback misses elevation drop, DInSAR decorrelation physics, and destroyed household count, misstates the date as March 1, 2018, falsely claims open-access DInSAR literature is unavailable, and overestimates the landslide area by an order of magnitude (0.5 km² vs. 0.05 km²).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `total_landslide_area_km2` | 0.5 | 0.05 to 0.125 | km2 | contradictory | Direct Comparable Answer; Candidate's ungrounded memory estimate of ~0.5 km² (50 ha) overestimates the published ~5 ha (0.05 km²) active landslide area by 10x and even exceeds the wider 12.5 ha (0.125 km²) endangered zone by 4x. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_impacted_count` | 30 | 10 to 12 | households | divergent | Partially Comparable; metric definition; Question asked for households destroyed or heavily damaged (~10–12 houses on Stari put Street; ~15–20 additional homes in the 12.5 ha endangered zone). Candidate abstained on destroyed/damaged count and reported 'at least 30 households were evacuated'. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `entailment` | ENT-01, ENT-02 | Zero claims are entailed by cited sources (sources.json is empty and only generic publisher homepages are linked), with scope drift from destroyed/damaged to evacuated households. | External review confirms why ungrounded LLM fallback claims failed entailment: Podolszki et al. (2022, Sensors, DOI 10.3390/s22010177) is openly published on MDPI—one of the exact publisher homepages the candidate suggested searching—and directly refutes the candidate's ~0.5 km² area (actual: ~5 ha / 0.05 km² active, 12.5 ha / 0.125 km² endangered), March 1 date (actual: March 13, 2018), and claim that open-access DInSAR results do not exist. | confirms |
| `citations` | CIT-01, CIT-03 | Candidate provided 0 DOIs and only 4 generic root publisher URLs (3 returning HTTP 403). | CrossRef and institutional HGI-CGS records resolve the exact open-access DOI (10.3390/s22010177) on MDPI Sensors, demonstrating that concrete bibliographic grounding was publicly available. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI, Open Access) | 2022)
   - *Finding*: The 13 March 2018 landslide covered ~5 ha (0.05 km², ~300 x 300 m; 12.5 ha / 0.125 km² endangered zone), dropped ~61 m in elevation from ~175 m a.s.l. (crown, ~26–30 m main scarp) to ~114 m a.s.l. (toe), destroyed or heavily damaged ~10–12 households along Stari put Street, and exceeded Sentinel-1 C-band DInSAR phase-unwrapping limits (lambda/2 = 2.8 cm) during the sudden collapse so massive co-event slip could not be captured by DInSAR (150 scenes, 2014–2020 showed only mm–cm pre-/post-failure LOS variations).
   - *Comparability*: Open-access peer-reviewed case study directly investigating the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica across all four target metrics (area, elevation drop, Sentinel-1 C-band SBAS-DInSAR displacement, and destroyed/damaged households).
   - *DOI*: `10.3390/s22010177`
2. **[Croatian Geological Survey (HGI-CGS) Institutional Research Dossier — Laszlo Podolszki (Hrvatska Kostajnica Landslide Investigations)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (HGI-CGS) | 2022)
   - *Finding*: Confirms immediate HGI-CGS deployment following the 13 March 2018 Hrvatska Kostajnica landslide and institutional publication of multi-sensor open-access results in Sensors 22(1), 177.
   - *Comparability*: no direct answer; Official national geological survey publication record documenting emergency field mapping, UAV photogrammetry (14 March 2018), LiDAR, ERT, and DInSAR studies at Hrvatska Kostajnica.
3. **[Sentinel-1 Applications — Ground Motion and Landslide Interferometry](https://sentiwiki.copernicus.eu/web/s1-applications)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | European Space Agency (ESA) / Copernicus SentiWiki | 2024)
   - *Finding*: Sentinel-1 C-band SAR (wavelength ~5.6 cm) measures mm-to-cm LOS ground deformation via DInSAR/MT-InSAR, whereas sudden multi-meter slope failures exceed the quarter/half-wavelength phase gradient and require coherence-loss or offset/optical mapping.
   - *Comparability*: spatial extent, no direct answer; Official Copernicus/ESA mission reference explaining Sentinel-1 C-band wavelength (5.6 cm) InSAR/DInSAR deformation sensitivity and phase-gradient decorrelation limits without Hrvatska Kostajnica numbers.
4. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](http://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Demonstrates Sentinel-1 C-band InSAR coherence constraints and phase-unwrapping uncertainty over vegetated active landslide scarps.
   - *Comparability*: spatial extent, no direct answer; Methodological preprint evaluating Sentinel-1 C-band InSAR scarp displacement fidelity and decorrelation uncertainty on vegetated slopes (El Forn, Andorra).
5. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing | 2019)
   - *Finding*: Confirms that C-band Sentinel-1 DInSAR loses interferometric coherence during rapid meter-scale Central European slope failures while capturing slow mm–cm deformation outside the rapid collapse window.
   - *Comparability*: spatial extent, no direct answer; Central European rapid landslide benchmark showing C-band Sentinel-1 DInSAR phase decorrelation during rapid failure versus post-failure PSI/SBAS monitoring.
   - *DOI*: `10.3390/rs11222670`
6. **[Psychological First Aid in Complex Emergencies (PFA-CE) — March 2018 Hrvatska Kostajnica Landslide Response](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | EU Civil Protection / Croatian Red Cross PFA-CE Consortium | 2018)
   - *Finding*: Reports emergency evacuation and shelter assistance by the Croatian Red Cross after the 13 March 2018 Kubarnovo brdo landslide destroyed and severely damaged residential houses in Hrvatska Kostajnica.
   - *Comparability*: metric definition; Documents the humanitarian impact, destroyed homes, and emergency evacuation response in Hrvatska Kostajnica in mid-March 2018 without remote-sensing metrics.
7. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Confirms the catastrophic landslide struck Stari put Street in Hrvatska Kostajnica on 13 March 2018 following rapid snowmelt and Una River flooding, destroying or severely damaging roughly a dozen houses with all residents evacuated alive.
   - *Comparability*: sensor/methodology; Contemporaneous 14 March 2018 regional news report documenting the exact date (13 March 2018) and residential destruction along Stari put Street in Hrvatska Kostajnica, without SAR or DEM measurements.
8. **[Croatia Floods and Landslides Archive (March 2018 Snowmelt & Una River Floods)](https://floodlist.com/tag/croatia)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | FloodList (Copernicus-affiliated Disaster Hydrometeorology Portal) | 2018)
   - *Finding*: Mid-March 2018 rapid warming and snowmelt combined with heavy rain caused severe Una River flooding and triggered the destructive Hrvatska Kostajnica landslide.
   - *Comparability*: spatial extent, metric definition, no direct answer; Documents the mid-March 2018 rapid snowmelt (~80 cm snowpack) and Una/Sava river flooding across Sisak-Moslavina County that triggered the Hrvatska Kostajnica slope failure.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide March 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide Croatia 2018 area displacement`
- `"Hrvatska Kostajnica" landslide March 2018 area elevation drop Sentinel-1 DInSAR households`
- `"Hrvatska Kostajnica" landslide 2018 DInSAR Sentinel-1 displacement ha m households destroyed`
- `"Hrvatska Kostajnica" landslide March 13 2018 Croatian Geological Survey Copernicus EMS houses destroyed`
- `"10.3390/s22010177" "Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" area elevation displacement households`
- `"Multi-Level Sensing Technologies in Landslide Research" "5 ha" OR "12.5 ha" OR "households" OR "houses" verbatim`
- `Sentinel-1 InSAR landslide (arXiv)`
- `site:hgi-cgs.hr "Hrvatska Kostajnica" klizište OR landslide 2018`
- `site:floodlist.com "Croatia" "Hrvatska Kostajnica" March 2018 landslide OR flood`
