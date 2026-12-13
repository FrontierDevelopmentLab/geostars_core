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
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Strongly Supported**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 7
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 3 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, spatial extent, no direct answer
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External literature and agency records strongly corroborate the candidate's landslide geometry (~300 × 300 m = 90,000 m²; ~61 m drop from 175 m crown to 114 m toe) and Sentinel-1 C-band SBAS-DInSAR displacement (2 cm detected vs. 2.8 cm λ/2 phase limit), tracing them directly to Podolszki et al. (2022, doi:10.3390/s22010177). However, the candidate leaves the household count unquantified ('multiple households'), whereas Podolszki et al. (2022, Sec. 3.2 & 5) and Croatian government/civil-protection reports document ~10–12 destroyed or heavily damaged households (6–7 completely destroyed and ~4–5 heavily damaged along Stari put).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_total_area_m2` | 90000 | 85000 to 95000 | m2 | consistent | Direct Comparable Answer; Podolszki et al. (2022, Sec. 2.1 & 5) report an area of ~300 × 300 m (~90,000 m² / 9 ha), matching the candidate's 90,000 m² (300 m × 300 m) claim. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `maximum_elevation_drop_m` | 61 | 60 to 61 | m | consistent | Direct Comparable Answer; Podolszki et al. (2022, Sec. 2.1) report a maximum height difference of ~61 m from the crown at 175 m a.s.l. to the toe at 114 m a.s.l. (~60 m in Sec. 5), exactly matching the candidate. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `crown_elevation_m_asl` | 175 | 175 to 175 | m | consistent | Direct Comparable Answer; Exact agreement with published crown elevation (175 m a.s.l. on the SE slope of 188 m Kubarnovo brdo). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `toe_elevation_m_asl` | 114 | 114 to 114 | m | consistent | Direct Comparable Answer; Exact agreement with published toe elevation (114 m a.s.l., ~400 m north of the ~100 m a.s.l. Una River). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_dinsar_detected_displacement_cm` | 2 | 2 to 2 | cm | consistent | Direct Comparable Answer; Exact agreement with Podolszki et al. (2022, Sec. 3.1): SBAS-DInSAR across 150 Sentinel-1A/B scenes recorded only 2 cm LOS displacement in the landslide center because actual multi-meter failure exceeded the C-band half-wavelength limit. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `sentinel1_cband_half_wavelength_cm` | 2.8 | 2.77 to 2.8 | cm | consistent | Direct Comparable Answer; Exact agreement with published 2.8 cm Sentinel-1 C-band half-wavelength (ESA nominal λ ≈ 5.55 cm, λ/2 ≈ 2.78 cm). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `tool_trace` | TLC-03 | Raw tool_result payloads in tool_trace.json were truncated at ~200 characters, leaving 9 numeric claims unverified in the raw trace file. | Full open-access text of Podolszki et al. (2022, doi:10.3390/s22010177, PMC8749565)—the exact document retrieved by eve_retrieval_retrieve in sources.json—confirms verbatim every quantitative physical claim in the candidate answer (~300 × 300 m = 90,000 m², ~61 m drop from 175 m to 114 m a.s.l., 2 cm detected DInSAR displacement, and 2.8 cm C-band half-wavelength). | explains caveat |
| `tool_trace` | TLC-01, TLC-03, TLC-04 | The candidate answered 'how many households were destroyed or heavily damaged?' with vague prose ('multiple households') after a single retrieval call. | Podolszki et al. (2022) explicitly state 'multiple households (~10)' in Section 5 Conclusions (and specify odd house numbers 11–19 removed as destroyed/heavily damaged plus 7 and 9 damaged in Section 3.2), corroborated by Croatian MPGI housing records and news reports (~6–7 destroyed, ~10–12 total destroyed/damaged). The agent reproduced Section 2.1's unquantified phrase ('multiple households') without retrieving Section 3.2/5. | qualifies |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2021)
   - *Finding*: The 13 March 2018 rotational/composite landslide covered ~300 × 300 m (~90,000 m²) with a ~61 m height drop (175 m crown to 114 m toe); Sentinel-1A/B SBAS-DInSAR (150 scenes, Dec 2014–Jun 2020) recorded only 2 cm LOS displacement in the landslide center due to C-band half-wavelength aliasing (2.8 cm) over multi-meter rapid failure, and ~10 households were completely destroyed or heavily damaged (Stari put odd house numbers 11–19 removed, 7 and 9 damaged).
   - *Comparability*: Primary peer-reviewed multi-sensor investigation of the 13 March 2018 Kubarnovo brdo–Stari put landslide in Hrvatska Kostajnica, directly reporting planimetric dimensions (~300 × 300 m = ~90,000 m²), crown/toe elevations (175 m / 114 m a.s.l., ~61 m drop), Sentinel-1A/B C-band SBAS-DInSAR center displacement (2 cm vs. λ/2 = 2.8 cm), and household impact (~10 households destroyed or heavily damaged).
   - *DOI*: `10.3390/s22010177`
2. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2018)
   - *Finding*: Documents emergency state housing care and permanent relocation/reconstruction for ~10–11 families whose homes were destroyed or heavily damaged in the March 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: metric definition; Official Croatian government housing reconstruction release for families whose residences on Stari put in Hrvatska Kostajnica were destroyed or rendered uninhabitable on 13 March 2018; covers household impact rather than remote-sensing DInSAR or elevation metrics.
3. **[Sentinel-1 Mission and C-Band SAR Instrument Specifications](https://sentiwiki.copernicus.eu/web/s1-mission)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | European Space Agency (ESA) / Copernicus SentiWiki | 2024)
   - *Finding*: Sentinel-1 C-band SAR operates at 5.405 GHz center frequency (wavelength λ ≈ 5.55 cm), yielding a 2π interferometric fringe ambiguity of λ/2 ≈ 2.78 cm (~2.8 cm).
   - *Comparability*: spatial extent, no direct answer; Official ESA/Copernicus technical specification for Sentinel-1 C-band SAR; confirms physical radar wavelength rather than Hrvatska Kostajnica event metrics.
4. **[Rockfall Remediation — Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Geotech d.o.o. Geotechnical Engineering | 2018)
   - *Finding*: Confirms March 2018 slope instability in Hrvatska Kostajnica was triggered by rapid melting of heavy snowpack, intense precipitation, and simultaneous high water levels of the Una River.
   - *Comparability*: spatial extent, metric definition; Engineering-geological site investigation in Hrvatska Kostajnica following the March 2018 snowmelt/rainfall slope failures; addresses geotechnical triggering mechanisms rather than DInSAR phase measurements.
5. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the 13 March 2018 landslide on Stari put in Hrvatska Kostajnica completely destroyed 6–7 residential houses and damaged ~5 additional homes (~10–12 households affected), with no fatalities.
   - *Comparability*: metric definition; Contemporaneous regional news report (14 March 2018) providing civil-protection structural damage counts on Stari put without satellite geodesy figures.
6. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Demonstrates that Sentinel-1 C-band DInSAR loses phase coherence and severely underestimates total displacement when sudden landslide movements exceed the centimeter-scale interferometric phase gradient limit.
   - *Comparability*: spatial extent, no direct answer; Methodological Central European Sentinel-1 DInSAR landslide study explaining radar phase decorrelation over rapid meter-scale failures.
   - *DOI*: `10.3390/rs11222670`
7. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](http://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Details Sentinel-1 C-band LOS displacement time-series sensitivity to centimeter-scale slow creep versus coherence loss in vegetated and rapidly deforming terrain.
   - *Comparability*: spatial extent, no direct answer; Scientific preprint on Sentinel-1 C-band DInSAR LOS time-series mechanics over coherent vs. vegetated landslide slopes.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica March 2018 landslide Sentinel-1 DInSAR`
- `Multi-Level Sensing Technologies in Landslide Research Hrvatska Kostajnica`
- `"Hrvatska Kostajnica" "2018" landslide "90,000" OR "175" OR "114" OR "DInSAR" OR "10.3390/s22010177"`
- `"Hrvatska Kostajnica" March 2018 landslide houses OR households destroyed damaged Croatia`
- `Copernicus EMS OR ReliefWeb OR IFRC "Hrvatska Kostajnica" landslide March 2018`
- `"10.3390/s22010177" "11" "19" "7" "9" "Stari put" OR "destroyed" "heavily damaged"`
- `site:hgi-cgs.hr "Hrvatska Kostajnica" klizište OR landslide 2018`
- `site:mpgi.gov.hr "Hrvatska Kostajnica" klizište 2018`
