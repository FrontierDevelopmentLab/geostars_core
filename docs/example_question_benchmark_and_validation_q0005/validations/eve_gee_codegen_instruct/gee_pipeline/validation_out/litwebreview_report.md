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
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): sensor/methodology, metric definition, spatial extent, temporal span, no direct answer
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Peer-reviewed multi-sensor research on the March 13, 2018 Hrvatska Kostajnica landslide (Podolszki et al., 2022, Sensors) and official Croatian Geological Survey / Ministry records establish a ~9 ha (300 x 300 m) footprint on Kubarnovo brdo, a 61 m crown-to-toe elevation drop (175 m to 114 m a.s.l.; ~26 m main scarp), ~10 destroyed or heavily damaged households, and C-band Sentinel-1 DInSAR phase decorrelation (registering only ~2 cm nominal local LOS shifts because rapid multi-metre failure exceeded the 2.8 cm half-wavelength limit). In contrast, eve_gee_codegen_instruct fails at runtime on a hallucinated 'OSM/building_footprints' asset and relies on placeholder geometry (348.43 ha), arbitrary SRTM datum subtraction (71.05 m), and a hard-zeroed '.multiply(0.0)' GRD stub, fully corroborating the critical failures flagged in Steps 2, 3, 5, and 6.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area_ha (partial code branch before crash)` | 348.432 | 6 to 10 | ha | contradictory | Direct Comparable Answer; Candidate script aborts at runtime (emitting no <RESULT>); its hardcoded 0.02 x 0.02 degree box evaluates to 348.43 ha, ~39x larger than the actual ~9 ha (300 x 300 m) landslide body. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop_m (partial code branch before crash)` | 71.0527 | 60 to 62 | m | consistent | Direct Comparable Answer; Published crown-to-toe elevation drop is 61 m (175 m crown to 114 m toe; ~26 m main scarp). Candidate script's unprinted branch computes mean 2000 SRTM over 348.43 ha minus a hardcoded 100 m placeholder (171.05 - 100 = 71.05 m), which is methodologically invalid despite numerical proximity. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `mean_displacement_cm (partial code branch before crash)` | 0 | 1.5 to 2.8 | cm | divergent | Direct Comparable Answer; Podolszki et al. (2022) report only nominal ~2 cm local LOS shifts in Sentinel-1 SBAS-DInSAR because rapid multi-metre collapse exceeded the 2.8 cm C-band half-wavelength limit (phase decorrelation). Candidate script outputs 0.0 cm solely because line 66 multiplies phase-free S1_GRD VV backscatter by 0.0. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `sanity` | SAN-03, REP-01 | Candidate script fails STAC sanity check and crashes in GEE replication on non-existent table 'OSM/building_footprints', producing zero <RESULT> outputs. | Podolszki et al. (2022), HGI-CGS, MPGI Croatia, and Al Jazeera Balkans document ~10 destroyed or heavily damaged households (6 flattened plus several severely damaged) from field and UAV surveys, which cannot be obtained from a non-existent GEE table. | confirms |
| `compatibility` | CMP-01, CMP-04, FAC-01 | COPERNICUS/S1_GRD in GEE lacks complex interferometric phase and line 66 multiplies VV amplitude by 0.0 as a placeholder. | Podolszki et al. (2022) and Buono et al. (2025, arXiv:2504.12306) confirm that Sentinel-1 DInSAR requires SLC phase imagery; moreover, rapid metre-scale movement on March 13, 2018 exceeded C-band's 2.8 cm half-wavelength phase-unwrapping threshold, causing decorrelation and leaving only ~2 cm nominal local LOS fringe shifts. | explains caveat |
| `factuality` | CMP-03, FAC-01, FAC-02 | Candidate hardcodes a 0.02 x 0.02 degree box (348.43 ha) and subtracts an arbitrary 100 m constant from static 2000 SRTM mean elevation (71.05 m). | Podolszki et al. (2022) and Bostjančić et al. (2021) show the true Kubarnovo brdo landslide was ~300 x 300 m (~9 ha) with a 61 m crown-to-toe elevation drop (175 m to 114 m a.s.l.) mapped via UAV photogrammetry and LiDAR rather than coarse 30 m SRTM over a 3.5 km2 rectangle. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: The March 13, 2018 Kubarnovo brdo landslide covered ~300 x 300 m (~9 ha), dropped ~61 m from a 175 m a.s.l. crown (~26 m main scarp) to a 114 m a.s.l. toe, destroyed or heavily damaged ~10 households, and exceeded Sentinel-1 C-band half-wavelength (2.8 cm) phase unwrapping limits during rapid collapse (registering only nominal ~2 cm local LOS shifts in 2014-2020 SBAS-DInSAR).
   - *Comparability*: Directly investigates the March 13, 2018 Hrvatska Kostajnica (Kubarnovo brdo / Stari Put) landslide across dimensions/area, crown-to-toe elevation profile, Sentinel-1 C-band DInSAR displacement, and household destruction.
   - *DOI*: `10.3390/s22010177`
2. **[Klizište u Hrvatskoj Kostajnici (Emergency Field Reconnaissance and UAV Survey of the Hrvatska Kostajnica Landslide)](https://www.hgi-cgs.hr/kliziste-u-hrvatskoj-kostajnici/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (Hrvatski geološki institut - HGI-CGS) | 2018)
   - *Finding*: Emergency HGI-CGS field teams and UAV surveys mapped the March 13, 2018 landslide along Stari Put beneath Kubarnovo brdo triggered by rapid snowmelt (~80 cm snowpack) and heavy rain, confirming multiple destroyed and damaged family houses with zero fatalities.
   - *Comparability*: sensor/methodology; Official March 14, 2018 emergency field reconnaissance and UAV photogrammetric survey of the exact Hrvatska Kostajnica landslide, prior to multi-year Sentinel-1 DInSAR processing.
3. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta (Housing Care for Families Affected by the Hrvatska Kostajnica Landslide)](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of Croatia (MPGI) | 2018)
   - *Finding*: Documents permanent state housing reconstruction and relocation assistance for families whose homes were destroyed or severely damaged in the March 13, 2018 Hrvatska Kostajnica landslide (~10-11 households).
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government housing reconstruction record for households rendered uninhabitable by the March 2018 Hrvatska Kostajnica landslide; does not report remote sensing metrics.
4. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 DInSAR landslide displacement retrieval requires Single Look Complex (SLC) interferometric phase time series separated by ascending and descending orbital geometries over coherent scatterers.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 DInSAR landslide study in Italy; explains SLC interferometric phase and ascending/descending geometry requirements rather than Hrvatska Kostajnica numbers.
5. **[Regional-Scale Landslide Susceptibility Mapping Using Limited LiDAR-Based Landslide Inventories for Sisak-Moslavina County, Croatia](https://doi.org/10.3390/su13084543)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Sustainability (MDPI) | 2021)
   - *Finding*: Shows that high-resolution LiDAR DEMs are required to accurately delineate small-to-medium hillside landslides in Sisak-Moslavina County, Croatia, where 30 m global DEMs under-resolve scarp morphology.
   - *Comparability*: spatial extent, metric definition, no direct answer; Covers LiDAR-based landslide inventories and regional susceptibility across Sisak-Moslavina County (including Hrvatska Kostajnica) without single-event DInSAR or household counts.
   - *DOI*: `10.3390/su13084543`
6. **[Emergency Response to the March 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Contextual / Indirect Only | EU Civil Protection PFA-CE Consortium / Croatian Red Cross | 2018)
   - *Finding*: Documents emergency evacuation and temporary accommodation of residents displaced when the March 13, 2018 hillside collapse destroyed and damaged homes in Hrvatska Kostajnica.
   - *Comparability*: metric definition, no direct answer; Civil-protection and humanitarian response report confirming resident evacuations and displaced households in Hrvatska Kostajnica.
7. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the March 13, 2018 landslide on Stari Put in Hrvatska Kostajnica completely flattened ~6 houses and heavily damaged several others (~10-11 total affected households), triggered by rapid melting of ~80 cm snowpack.
   - *Comparability*: sensor/methodology; Contemporaneous March 14, 2018 on-site reporting of destroyed and damaged houses in Hrvatska Kostajnica; does not cover geodetic or DInSAR measurements.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica March 2018 landslide Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" March 2018 landslide area hectares elevation Sentinel-1 DInSAR displacement`
- `"Hrvatska Kostajnica" 2018 landslide houses destroyed damaged households Staro Selo`
- `"10.3390/s22010177" "Hrvatska Kostajnica" hectares elevation households DInSAR`
- `site:hgi-cgs.hr Hrvatska Kostajnica kliziste landslide 2018`
- `site:reuters.com OR site:balkaninsight.com OR site:aljazeera.net "Hrvatska Kostajnica" landslide March 2018`
