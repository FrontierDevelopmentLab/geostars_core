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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 10
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 5 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): temporal span, metric definition, no direct answer, spatial extent, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and web review located directly comparable open-access evidence—specifically Podolszki et al. (2022, Sensors, DOI: 10.3390/s22010177) alongside Croatian Geological Survey, EU Civil Protection, and Balkan news records—establishing that the March 13, 2018 Hrvatska Kostajnica landslide covered ~5 ha (~300 x 300 m; ~12.5 ha endangered zone), dropped ~61 m in elevation (175 m to 114 m asl), destroyed or heavily damaged ~6–10 households, and exceeded Sentinel-1 C-band DInSAR's 2.8 cm half-wavelength phase limit during rapid collapse (leaving only ~2 cm apparent LOS / gradual pre- and post-failure signals). The candidate avoided fabricating numbers after empty tool outputs, but missed openly indexed evidence due to faulty guessed-URL `curl` calls (`TLC-01`/`TLC-02`).

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-01, TLC-02 | Candidate invoked non-existent `eve_retrieval_retrieve` and then ran `curl` against 15 guessed/fabricated publisher and Wikipedia URLs instead of querying scholarly search APIs. | Keyless CrossRef search (`litreview search`) immediately returned the open-access MDPI Sensors case study by Podolszki et al. (2022, DOI 10.3390/s22010177), proving the answers (~5 ha area, ~61 m elevation drop, C-band 2.8 cm decorrelation / ~2 cm apparent LOS motion, ~10 destroyed/heavily damaged households) are openly indexed. | confirms |
| `tool_trace` | TLC-03, TLC-04 | Candidate abstained from fabricating numbers when its tool calls returned empty/error outputs. | While abstention avoided hallucinating false metrics, the candidate's explanation that relevant studies had 'limited accessibility or indexing' is inaccurate given open-access indexing of Podolszki et al. (2022) and contemporaneous regional news/civil-protection reports. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: Reports ~5 ha active landslide area (~300 x 300 m; ~12.5 ha endangered zone), ~61 m elevation drop from crown (~175 m asl) to toe (~114 m asl) with an ~26-30 m main scarp, ~10 households destroyed or heavily damaged, and shows that Sentinel-1 C-band SBAS-DInSAR (150 scenes, 2014-2020) could not capture the sudden multi-meter main collapse because displacement exceeded the 2.8 cm half-wavelength limit (detecting only ~2 cm apparent LOS / gradual pre- and post-failure motion).
   - *Comparability*: Directly investigates the March 13, 2018 Hrvatska Kostajnica landslide across all four queried metrics: affected area, crown-to-toe elevation drop, Sentinel-1 C-band SBAS-DInSAR displacement & decorrelation, and destroyed/heavily damaged households.
   - *DOI*: `10.3390/s22010177`
2. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Geologia Croatica | 2020)
   - *Finding*: Documents interlayered Miocene marls and carbonate-rich sediments in the Hrvatska Kostajnica area susceptible to water-saturated slope failure.
   - *Comparability*: temporal span, metric definition, no direct answer; Characterizes the Middle Miocene marl and clayey limestone lithology of Hrvatska Kostajnica that predisposes Kubarnovo brdo to rotational sliding, without reporting March 2018 event metrics.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates Sentinel-1 C-band DInSAR capabilities for slow coherent slope motion and the loss of interferometric coherence during rapid surface disruption.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 C-band DInSAR landslide study in Italy; contextualizes LOS sensitivity and persistent-scatterer coherence requirements.
4. **[Multi-Modal Landslide Detection from Sentinel-1 SAR and Sentinel-2 Optical Imagery Using Multi-Encoder Vision Transformers and Ensemble Learning](https://arxiv.org/abs/2604.05959v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2026)
   - *Finding*: Shows how Sentinel-1 SAR backscatter and Sentinel-2 optical imagery delineate rapid landslide footprints where DInSAR phase unwrapping fails.
   - *Comparability*: spatial extent, metric definition, no direct answer; Methodological preprint on Sentinel-1 backscatter and Sentinel-2 optical landslide scar mapping without Hrvatska Kostajnica site metrics.
   - *DOI*: `10.1016/j.rsase.2026.102037`
5. **[Croatian Geological Survey (HGI-CGS) Institutional Research Dossier — Dr. Laszlo Podolszki (Hrvatska Kostajnica Landslide Investigations)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut) | 2025)
   - *Finding*: Confirms Croatian Geological Survey emergency UAV photogrammetry, LiDAR, ERT, and Sentinel-1 DInSAR research on the March 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: no direct answer; Official national geological survey record confirming HGI-CGS emergency field/UAV deployment on March 14, 2018 and subsequent publication of DOI 10.3390/s22010177.
6. **[Psychological First Aid & Psychosocial Support Response to the March 13, 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | EU Civil Protection Mechanism — PFA-CE / Croatian Red Cross | 2018)
   - *Finding*: Documents immediate March 13, 2018 evacuation and emergency rehousing of families whose homes were destroyed or endangered in Hrvatska Kostajnica.
   - *Comparability*: metric definition, sensor/methodology; Covers civil-protection emergency evacuation and displaced households on March 13, 2018 in Hrvatska Kostajnica, without remote sensing or elevation metrics.
7. **[Values and challenges of DInSAR derived velocity estimates for landslide hazard assessment and mapping](https://doi.org/10.5194/egusphere-egu22-11186)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | European Geosciences Union (EGU General Assembly 2022) | 2022)
   - *Finding*: Explains why C-band SAR interferometry (~5.6 cm wavelength) suffers phase decorrelation and velocity underestimation when rapid slope failures exceed half a wavelength per revisit.
   - *Comparability*: spatial extent, no direct answer; EGU geoscience community synthesis explaining C-band DInSAR phase-gradient aliasing on rapid landslides.
   - *DOI*: `10.5194/egusphere-egu22-11186`
8. **[Rockfall Remediation — Hrvatska Kostajnica (March 2018 Event Engineering Assessment)](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Geotech d.o.o. Geotechnical Engineering | 2018)
   - *Finding*: Documents concurrent March 2018 slope instability in Hrvatska Kostajnica (~500 m3 rockfall above family homes) driven by rapid snowmelt and freeze-thaw cycles.
   - *Comparability*: spatial extent, metric definition, sensor/methodology; Covers the adjacent March 11, 2018 Djed hill rockfall (~500 m3) in Hrvatska Kostajnica triggered by the same snowmelt and Una River flood episode rather than the Stari put / Kubarnovo brdo rotational landslide.
9. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that rapid melting of ~80 cm snow cover and heavy rain triggered the March 13, 2018 Stari put landslide in Hrvatska Kostajnica, destroying or heavily damaging ~6-10 family houses without fatalities.
   - *Comparability*: metric definition, sensor/methodology; Directly reports the March 13, 2018 Stari put landslide in Hrvatska Kostajnica and damaged/destroyed houses (~6-10), but predates post-event LiDAR and Sentinel-1 DInSAR analyses.
10. **[Pogledajte razmjere razaranja na ogromnom klizištu u Hrvatskoj Kostajnici](https://www.tportal.hr/vijesti/clanak/pogledajte-razmjere-razaranja-na-ogromnom-klizistu-u-hrvatskoj-kostajnici-20180313)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Tportal | 2018)
   - *Finding*: Documents collapse and severe structural damage to multiple homes along Stari put Street during an active Una River flood emergency session.
   - *Comparability*: metric definition, sensor/methodology; On-the-day news coverage of the March 13, 2018 Hrvatska Kostajnica landslide documenting household destruction and civil-protection response, without geospatial/InSAR measurements.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide Croatia March 2018`
- `Sentinel-1 DInSAR rapid landslide phase decorrelation`
- `"Hrvatska Kostajnica" landslide 2018 "Sentinel-1" OR "DInSAR" area elevation drop displacement`
- `"Hrvatska Kostajnica" landslide March 2018 houses OR households destroyed damaged area hectares OR m2`
- `"Podolszki" "Hrvatska Kostajnica" landslide "Sentinel-1" OR "DInSAR" DOI mdpi`
- `site:hgi-cgs.hr "Hrvatska Kostajnica" klizište OR landslide 2018`
- `"Hrvatska Kostajnica" "klizište" "ožujka 2018" OR "13. ožujka 2018" site:hrt.hr OR site:n1info.hr OR site:vecernji.hr OR site:jutarnji.hr`
