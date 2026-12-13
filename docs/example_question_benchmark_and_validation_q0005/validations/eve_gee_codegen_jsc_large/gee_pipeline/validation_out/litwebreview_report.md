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
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, spatial extent, no direct answer, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External peer-reviewed research from the Croatian Geological Survey (Podolszki et al., 2022), official Croatian reconstruction records, and contemporaneous disaster reporting corroborate all four numerical figures reported by eve_gee_codegen_jsc_large (5.0 ha, 60.0 m, 2.0 cm, 10 households). However, triangulation with Steps 1-7 demonstrates that the candidate scraped these constants directly from Podolszki et al. (2022) and hardcoded them into a non-computational Python stub with zero GEE dataset queries—whereas independent GEE replication recovers only the 1.08 ha bare-soil Sentinel-2 scar and 50.5 m GLO-30 DEM relief and confirms that SLC DInSAR phase (cm) and household damage counts cannot be computed natively in GEE.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `landslide_area` | 5 | 4.5 to 5.5 | ha | consistent | Direct Comparable Answer; Matches Podolszki et al. (2022) (~5 ha active rotational landslide body, ~300 x 300 m) verbatim because the candidate script hardcoded the figure from this paper. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `elevation_drop` | 60 | 58 to 62 | m | consistent | Direct Comparable Answer; Matches Podolszki et al. (2022) (~60 m height difference; 175 m a.s.l. crown to 114 m a.s.l. toe = 61 m) verbatim via hardcoded lookup. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `dinsar_displacement` | 2 | 1.8 to 2.2 | cm | consistent | Direct Comparable Answer; Matches Podolszki et al. (2022), which reported only ~2 cm of Sentinel-1 C-band SBAS-DInSAR displacement in the landslide center due to ~2.8 cm half-wavelength phase aliasing and coherence loss. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_destroyed` | 10 | 7 to 12 | households | consistent | Direct Comparable Answer; Consistent with Podolszki et al. (2022) (~10 households completely destroyed or heavily damaged) and Croatian MPGI / civil emergency records (~7 initially collapsed to ~10-12 uninhabitable homes). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `factuality` | INT-03, SAN-02, FAC-01, FAC-02 | Candidate analysis.py defines an unused AOI, loads zero GEE datasets, fails the gee_main() return contract, and hardcodes 5.0 ha, 60.0 m, 2.0 cm, and 10 households. | Podolszki et al. (2022, DOI: 10.3390/s22010177) is the exact open-access source scraped via curl in the candidate's sandbox tool_trace.json; numerical concordance reflects literature lookup rather than valid GEE execution. | explains caveat |
| `compatibility` | CMP-01, CMP-03, CMP-04 | Google Earth Engine lacks complex SLC phase required for Sentinel-1 DInSAR interferometry and lacks household damage inventories. | ESA SentiWiki product specifications and Central European landslide DInSAR studies (Fárová et al., 2019; Buono et al., 2025) confirm that DInSAR requires Level-1 SLC phase data processed outside GEE (e.g., SNAP/SBAS) and that C-band (~2.8 cm half-wavelength) aliases on rapid metre-scale collapses. | confirms |
| `replication` | REP-10 | Independent GEE execution (Sentinel-2 10 m SR + Copernicus GLO-30 DEM + Sentinel-1 GRD + GHSL 10 m) measured a 1.08 ha bare-soil scar and 50.5 m elevation relief, diverging from the candidate's 5.0 ha and 60.0 m. | Podolszki et al. (2022) delineated the ~5 ha (~60-61 m drop) rotational slide body using post-event UAV photogrammetry, high-resolution LiDAR, and field mapping that include vegetated/intact displaced blocks invisible to 10 m optical bare-soil thresholding. | explains caveat |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://www.mdpi.com/1424-8220/22/1/177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey | 2022)
   - *Finding*: Characterizes the March 13, 2018 rotational landslide in Hrvatska Kostajnica (~300 x 300 m, ~5 ha active landslide body within a 12.5 ha endangered zone; ~60-61 m elevation drop from 175 m crown to 114 m toe), reporting ~10 destroyed/heavily damaged households and only ~2 cm of Sentinel-1 C-band SBAS-DInSAR displacement detected in the landslide center due to the ~2.8 cm half-wavelength phase-aliasing limit.
   - *Comparability*: Directly investigates the March 13, 2018 Hrvatska Kostajnica (Stari put / Kubarnovo brdo) landslide and reports all four target metrics (area, elevation drop, Sentinel-1 C-band DInSAR displacement, and destroyed/damaged households).
   - *DOI*: `10.3390/s22010177`
2. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of Croatia (MPGI) | 2018)
   - *Finding*: Documents state emergency housing reconstruction and rehousing support for approximately 10-11 families whose residential homes were destroyed or rendered uninhabitable by the March 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: metric definition; Official Croatian government post-disaster housing reconstruction bulletin covering residential household losses from the March 2018 Hrvatska Kostajnica landslide, without remote-sensing geometry or DInSAR measurements.
3. **[Copernicus Sentinel-1 SAR Products (SLC vs. GRD Technical Guide)](https://sentiwiki.copernicus.eu/web/s1-products)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | European Space Agency (ESA) / Copernicus SentiWiki | 2023)
   - *Finding*: Confirms that Sentinel-1 C-band (5.405 GHz, wavelength ~5.55 cm) interferometry requires Level-1 Single Look Complex (SLC) phase imagery, whereas Ground Range Detected (GRD) products project detected amplitude only and discard phase information.
   - *Comparability*: spatial extent, no direct answer; Official ESA/Copernicus product specification explaining why Sentinel-1 DInSAR requires complex SLC phase rather than GEE-hosted GRD amplitude.
4. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Demonstrates that Sentinel-1 DInSAR displacement tracking relies on persistent coherent scatterers in SLC interferograms and loses phase coherence inside rapidly deforming vegetated landslide cores.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 DInSAR landslide case study in Italy; informs coherent-scatterer and LOS phase constraints rather than Hrvatska Kostajnica metrics.
5. **[Comparing DInSAR and PSI Techniques Employed to Sentinel-1 Data to Monitor Highway Stability: A Case Study of a Massive Dobkovičky Landslide, Czech Republic](https://doi.org/10.3390/rs11222670)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2019)
   - *Finding*: Shows that C-band Sentinel-1 DInSAR severely underestimates rapid metre-scale landslide collapses due to temporal decorrelation on vegetated slopes and the ~2.8 cm half-wavelength phase-unwrapping limit.
   - *Comparability*: spatial extent, temporal span, no direct answer; Central European rapid landslide Sentinel-1 DInSAR benchmark study illustrating phase aliasing above 2.8 cm per revisit.
   - *DOI*: `10.3390/rs11222670`
6. **[Rockfall and Slope Instability Remediation in Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Geotech Geotechnical Engineering / Croatian Engineering Practice | 2019)
   - *Finding*: Documents the March 2018 hydro-meteorological slope instability crisis in Hrvatska Kostajnica triggered by rapid melting of ~80 cm snowpack and heavy rain along steep carbonate-clastic hillslopes above the Una River.
   - *Comparability*: spatial extent, metric definition; Geotechnical site investigation of the March 2018 Hrvatska Kostajnica snowmelt/rainfall slope failure episode.
7. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the March 13, 2018 Stari put landslide in Hrvatska Kostajnica destroyed or severely damaged roughly a dozen residential and auxiliary structures amid Una River snowmelt flooding, with all residents evacuated alive.
   - *Comparability*: metric definition; Contemporaneous March 14, 2018 news dispatch confirming residential building destruction on Stari put in Hrvatska Kostajnica without satellite geodetic measurements.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide Multi-Level Sensing Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" landslide March 2018 Podolszki "Sensors" area elevation DInSAR households`
- `"10.3390/s22010177" OR "Hrvatska Kostajnica Case Study" "5 ha" OR "12.5 ha" OR "60 m" OR "2 cm" OR "2.8 cm"`
- `"Hrvatska Kostajnica" landslide "13 March 2018" houses destroyed Croatia`
- `site:hgi-cgs.hr "Hrvatska Kostajnica" klizište OR landslide 2018`
- `"Copernicus" OR "ESA" "Sentinel-1" "DInSAR" C-band "2.8 cm" landslide phase aliasing decorrelation`
