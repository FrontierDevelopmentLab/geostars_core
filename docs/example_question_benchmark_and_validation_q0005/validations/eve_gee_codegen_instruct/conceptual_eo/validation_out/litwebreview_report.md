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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 6
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 2 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): spatial extent, no direct answer, metric definition, temporal span, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative multi-sensor research by the Croatian Geological Survey (Podolszki et al., 2022) establishes that the 13 March 2018 Kubarnovo brdo landslide in Hrvatska Kostajnica covered ~5 ha (~300 x 300 m; ~12.5 ha endangered zone), dropped ~60-61 m from crown (175 m) to toe (114 m) with a 26-30 m main headscarp, registered only ~2 cm of apparent LOS displacement in Sentinel-1 C-band DInSAR due to 2.8 cm half-wavelength phase aliasing, and destroyed or heavily damaged ~10 households along Stari put Street. By contrast, the candidate arm crashed at runtime on a non-existent GEE asset ('OSM/building_footprints') and relied on physically invalid placeholders (349 ha dummy box, static 2000 SRTM minus 100 m, and S1_GRD backscatter multiplied by 0.0).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area_ha (hardcoded dummy box vs. published)` | 348.7 | 5 to 12.5 | ha | contradictory | Direct Comparable Answer; Candidate script crashed without output, and its hardcoded 0.02x0.02 deg polygon (~348.7 ha) is ~28-70x larger than the actual ~5 ha active landslide (~9 ha 300x300 m footprint; ~12.5 ha endangered zone). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_displacement_cm (hardcoded 0.0 placeholder vs. published)` | 0 | 1.8 to 2.2 | cm | divergent | Direct Comparable Answer; Candidate script multiplies Sentinel-1 GRD VV backscatter by 0.0 (placeholder), whereas actual Sentinel-1 SLC DInSAR captured ~2 cm apparent LOS displacement in the landslide center due to 2.8 cm C-band half-wavelength aliasing. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-04 | COPERNICUS/S1_GRD lacks interferometric phase for DInSAR (and multiplies VV by 0.0), while static Feb 2000 SRTM cannot measure March 2018 co-event elevation drop. | ESA SentiWiki confirms GRD discards phase (requiring SLC for DInSAR), and Podolszki et al. (2022) show that even true Sentinel-1 SLC DInSAR captured only ~2 cm apparent displacement due to the 2.8 cm half-wavelength phase-gradient limit, requiring UAV photogrammetry and LiDAR to measure the ~60-61 m crown-to-toe elevation drop (26-30 m headscarp). | confirms |
| `compatibility` | CMP-01, CMP-03, CMP-04 | Candidate script uses a synthetic 349 ha rectangle, omits landslide scar detection and building damage classification, and crashes on non-existent 'OSM/building_footprints'. | Podolszki et al. (2022) and Al Jazeera Balkans confirm the actual Kubarnovo brdo landslide covered ~5 ha (~300x300 m) along Stari put Street and destroyed or heavily damaged ~10 households, none of which can be obtained from static building counts over a 349 ha box. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://www.mdpi.com/1424-8220/22/1/177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2022)
   - *Finding*: The 13 March 2018 composite landslide on Kubarnovo brdo spanned ~300 x 300 m with an active landslide model area of ~5 ha (~12.5 ha broader endangered zone), a maximum crown-to-toe elevation drop of ~60-61 m (175 m to 114 m a.s.l., with a 26-30 m main headscarp), ~10 destroyed or heavily damaged households along Stari put Street (houses 11-19 removed, 7 and 9 damaged), and only ~2 cm apparent LOS displacement in the landslide center via Sentinel-1 C-band DInSAR because multi-meter failure exceeded the 2.8 cm half-wavelength limit.
   - *Comparability*: Directly investigates the 13 March 2018 Hrvatska Kostajnica (Kubarnovo brdo / Stari put) landslide using Sentinel-1 DInSAR, UAV photogrammetry, LiDAR, orthophotos, and field surveys, reporting all four target metrics.
   - *DOI*: `10.3390/s22010177`
2. **[Sentinel-1 SAR Products (Level-1 SLC vs. GRD) Technical Specification](https://sentiwiki.copernicus.eu/web/s1-products)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | European Space Agency (ESA) / Copernicus SentiWiki | 2024)
   - *Finding*: Sentinel-1 Level-1 GRD products consist of focused SAR data that have been detected, multi-looked, and projected to ground range with phase information discarded; interferometric applications (InSAR/DInSAR) require Level-1 Single Look Complex (SLC) products.
   - *Comparability*: spatial extent, no direct answer; Official ESA/Copernicus sensor product specification explaining why Level-1 GRD cannot support DInSAR phase interferometry.
3. **[An InSAR Phase Unwrapping Framework for Large-scale and Complex Events](https://arxiv.org/abs/2603.21378v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2026)
   - *Finding*: Abrupt surface-breaking displacements exceeding half-wavelength phase-gradient thresholds severely disrupt interferometric phase continuity and cause standard DInSAR phase unwrapping to underestimate or lose coherence.
   - *Comparability*: spatial extent, no direct answer; Methodological InSAR preprint corroborating phase unwrapping breakdown across abrupt surface-rupturing displacement gradients.
4. **[InSAR-Informed In-Situ Monitoring for Deep-Seated Landslides](https://arxiv.org/abs/2311.01564v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2023)
   - *Finding*: Sentinel-1 SLC interferometry captures slow millimeter-to-centimeter landslide creep but requires complex phase processing and suffers decorrelation during rapid scarp failure.
   - *Comparability*: spatial extent, no direct answer; Sentinel-1 SLC InSAR landslide case study providing methodological context on scarp deformation fidelity and decorrelation.
5. **[Rockfall remediation - Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Geotech d.o.o. Engineering Geology Croatia | 2018)
   - *Finding*: Documents extreme March 2018 hydro-meteorological slope instability in Hrvatska Kostajnica along the Una River corridor caused by rapid snowmelt and heavy precipitation.
   - *Comparability*: spatial extent, metric definition; Geotechnical engineering report on the concurrent March 2018 mass-movement emergency in Hrvatska Kostajnica (adjacent Djed hill rockfall on 11 March 2018).
6. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports the 13 March 2018 hillside collapse in Hrvatska Kostajnica during peak Una River snowmelt flooding, immediately leveling at least 6-7 family homes and damaging roughly a dozen structures with zero fatalities.
   - *Comparability*: temporal span, sensor/methodology; Immediate 14 March 2018 ground reporting on household destruction in Hrvatska Kostajnica prior to post-event demolition and geological survey mapping.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica March 2018 landslide Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide 2018 Croatia`
- `Kubarnovo brdo Hrvatska Kostajnica landslide`
- `Sentinel-1 DInSAR landslide phase gradient decorrelation`
- `InSAR landslide displacement Sentinel-1 phase unwrapping`
- `"Hrvatska Kostajnica" March 2018 landslide area elevation drop Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" 2018 landslide households houses destroyed damaged Croatia`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" landslide area hectares OR m2 DOI`
- `"10.3390/s22010177" "Hrvatska Kostajnica" area ha OR m2 elevation DInSAR households`
