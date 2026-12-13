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
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 10
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 5 | Contextual Only: 4 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, no direct answer, spatial extent, temporal span, sensor/methodology
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

External peer-reviewed, government, geotechnical, and news evidence completely corroborates the critical failures flagged in Steps 2, 3, 5, and 6 while providing authoritative reference values that candidate arm eve_gee_codegen_rag failed to produce (exec_ok=false). According to the Croatian Geological Survey multi-level UAV, 0.5 m LiDAR, ERT, and 150-scene Sentinel-1A/B SBAS-DInSAR investigation (Podolszki et al., 2022, DOI: 10.3390/s22010177), the 13 March 2018 Kubarnovo brdo (Stari put) landslide had a modeled active area of ~5 ha within ~300 x 300 m (~9 ha) bounding dimensions (~12.5 ha endangered zone) and a ~61 m crown-to-toe elevation drop (175 m to 114 m a.s.l., ~26 m main scarp; Grizelj et al., 2020). True SLC SBAS-DInSAR captured only ~2 cm of LOS displacement in the slide center because rapid multi-meter collapse exceeded the 2.8 cm C-band half-wavelength limit (whereas candidate code hallucinated ImageCollection.coherence() and band HH on phase-less S1_GRD to output area in ha), and ~10 households were destroyed or heavily damaged along Stari put (7 families permanently rehoused by MPGI, 2019).

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `compatibility` | CMP-01, CMP-04, FAC-01 | Candidate script attempts to compute Sentinel-1 DInSAR displacement as a coherence < 0.7 area (ha) on band HH from amplitude-only COPERNICUS/S1_GRD. | ESA SentiWiki and arXiv:2511.12051v2 confirm S1_GRD discards interferometric phase (requiring SLC) and acquires VV+VH over Europe. Furthermore, Podolszki et al. (2022, DOI: 10.3390/s22010177) show that even true 150-scene Sentinel-1 SLC SBAS-DInSAR captured only ~2 cm LOS displacement in the slide center because rapid multi-meter collapse exceeded the 2.8 cm C-band half-wavelength limit. | confirms |
| `replication` | CMP-03, REP-01, FAC-01 | COPERNICUS/S2_SR returned 0 scenes with CLOUDY_PIXEL_PERCENTAGE < 20 in March 2018 over Hrvatska Kostajnica, and unmasked single-period NDVI < 0.3 over a 5 km circle (~7,854 ha) lacks pre/post change detection. | Podolszki et al. (2022), Geotech (2019), and Al Jazeera Balkans (2018) confirm March 2018 was marked by ~80 cm snow cover, rapid snowmelt, persistent rain, and +5 m Una River flooding—explaining both complete cloud/snow obstruction in March Sentinel-2 scenes and why Croatian Geological Survey relied on 5 cm emergency UAV orthophotos (14 March 2018) and 0.5 m airborne LiDAR to delineate the ~5 ha (~300 x 300 m) landslide. | confirms |
| `compatibility` | CMP-02, FAC-01 | Candidate script reduces SRTM elevation max-min across the entire unmasked 5 km radius circular buffer (and crashes on Reducer.combine outputSuffix TypeError) rather than measuring crown-to-toe landslide drop. | Podolszki et al. (2022) and Grizelj et al. (2020) establish that the landslide sits on the SE slope of 188 m Kubarnovo brdo above the ~100 m Una River, with crown at 175 m a.s.l., toe at 114 m a.s.l. (~61 m total drop), and a ~26 m main head scarp—confirming an unmasked 5 km buffer conflates regional hills with the local slope failure. | confirms |
| `sanity` | SAN-03, CMP-01, CMP-04, FAC-01 | Candidate script references non-existent GEE asset WSF/WSF_2015/v1 (band 'built') and equates raw 10 m settlement pixel counts under NDVI < 0.3 to destroyed households. | Podolszki et al. (2022) (using 5-10 cm NGA/UAV/LiDAR orthophotos tracking Stari put house numbers 7-19), MPGI (2019), Al Jazeera Balkans (2018), and Radio Banovina (2018) establish ~10 destroyed or heavily damaged households (7 permanently state-rehoused families), confirming parcel-scale damage cannot be derived by summing 10 m impervious pixels across a 5 km circle. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) / Croatian Geological Survey (HGI-CGS) | 2022)
   - *Finding*: Establishes a modeled active landslide area of ~5 ha within ~300 x 300 m (~9 ha) bounding dimensions (and ~12.5 ha endangered zone), a maximum crown-to-toe elevation drop of ~61 m (175 m to 114 m a.s.l., ~26 m main scarp), only ~2 cm LOS displacement captured by Sentinel-1 C-band SBAS-DInSAR because rapid multi-meter collapse exceeded the 2.8 cm half-wavelength phase-unwrapping limit, and ~10 households completely destroyed or heavily damaged (Stari put houses 11-19 removed, 7 and 9 damaged).
   - *Comparability*: Directly investigates the 13 March 2018 Kubarnovo brdo (Stari put) landslide in Hrvatska Kostajnica across all four requested dimensions using UAV photogrammetry (14 March 2018), 0.5 m airborne LiDAR, 150-scene Sentinel-1A/B SBAS-DInSAR, NGA orthophotos, and ERT.
   - *DOI*: `10.3390/s22010177`
2. **[Paleoecological and sedimentological characterisation of Middle Miocene sediments from the Hrvatska Kostajnica area (Croatia)](https://doi.org/10.4154/gc.2020.15)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Geologia Croatica / Croatian Geological Survey | 2020)
   - *Finding*: Documents a 26 m vertical geological column at the March 2018 Hrvatska Kostajnica landslide main scarp composed of Upper Badenian to Lower Sarmatian marls and clayey limestones containing high shrink-swell clay minerals (smectite, illite, kaolinite, vermiculite).
   - *Comparability*: metric definition, no direct answer; Samples the exposed 26 m main head scarp of the 13 March 2018 Hrvatska Kostajnica landslide, corroborating head-scarp geometry and smectite-rich marl lithology without reporting total planimetric area, DInSAR displacement, or household counts.
   - *DOI*: `10.4154/gc.2020.15`
3. **[Regional-Scale Landslide Susceptibility Mapping Using Limited LiDAR-Based Landslide Inventories for Sisak-Moslavina County, Croatia](https://doi.org/10.3390/su13084543)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Sustainability (MDPI) / Croatian Geological Survey | 2021)
   - *Finding*: Confirms high landslide susceptibility in Neogene marly hillslopes across Sisak-Moslavina County and demonstrates why high-resolution LiDAR DEMs are required to resolve vegetated/forested Croatian landslides.
   - *Comparability*: spatial extent, no direct answer; County-scale landslide susceptibility study across Sisak-Moslavina County (including Hrvatska Kostajnica); provides regional LiDAR inventory context rather than March 2018 single-event metrics.
   - *DOI*: `10.3390/su13084543`
4. **[Compared analysis of DInSAR data from ascending and descending orbits of Sentinel-1: the Cazzaso case study](https://arxiv.org/abs/2504.12306v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Shows that Sentinel-1 DInSAR measures 1D line-of-sight (LOS) displacement in cm/mm from complex SLC phase over coherent scatterers and suffers decorrelation under rapid large-amplitude slope failure.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological Sentinel-1 DInSAR landslide study on an Italian slope; provides radar-interferometric physics context confirming SLC phase requirements and LOS sensitivity limits.
5. **[Near-Real-Time InSAR Phase Estimation for Large-Scale Surface Displacement Monitoring](https://arxiv.org/abs/2511.12051v2)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2025)
   - *Finding*: Establishes sequential phase-linking over Single-Look-Complex (SLC) SAR archives as a prerequisite for surface displacement retrieval, explaining why GEE's amplitude-only S1_GRD product cannot compute DInSAR.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological InSAR preprint demonstrating that surface displacement estimation requires Single-Look-Complex (SLC) phase-linking pipelines rather than multi-looked GRD amplitude data.
6. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets of the Republic of Croatia (MPGI) | 2019)
   - *Finding*: Confirms that the Croatian government permanently rehoused 7 displaced families whose homes in Hrvatska Kostajnica were destroyed or rendered uninhabitable by the March 2018 landslide.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government housing reconstruction release for the 13 March 2018 Hrvatska Kostajnica landslide; reports permanently state-rehoused families (7) rather than total destroyed/damaged structures (~10), without remote sensing measurements.
7. **[Sentinel-1 SAR Mission & Level-1 SLC vs. GRD Product Specification](https://sentiwiki.copernicus.eu/web/s1-mission)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | European Space Agency (ESA) / Copernicus SentiWiki | 2024)
   - *Finding*: Documents that Sentinel-1 Level-1 GRD products contain detected, multi-looked amplitude with phase information discarded (precluding InSAR/coherence), whereas SLC preserves complex phase, and land IW mode over Europe acquires dual-pol VV+VH rather than HH.
   - *Comparability*: spatial extent, temporal span, no direct answer; Official Copernicus/ESA Sentinel-1 technical documentation explaining Level-1 GRD vs. SLC products and IW polarization modes; provides authoritative sensor context for Steps 3, 5, and 6.
8. **[Rockfall and Slope Hazard Remediation in Hrvatska Kostajnica (March 2018 Events)](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Geotech d.o.o. Geotechnical Engineering Croatia | 2019)
   - *Finding*: Documents the extreme mid-March 2018 snowmelt and heavy precipitation regime in Hrvatska Kostajnica that simultaneously triggered the catastrophic Kubarnovo brdo landslide and Djed hill rockfalls.
   - *Comparability*: spatial extent, metric definition; Engineering-geological site report on the March 2018 rapid snowmelt and rainfall slope failures in Hrvatska Kostajnica, focusing primarily on adjacent Djed hill rockfall protection above residential streets.
9. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: Reports that the 13 March 2018 landslide on Stari put destroyed or heavily damaged around ten ('desetak') residential houses amid rapid snowmelt and Una River flood emergency, with all residents escaping unharmed.
   - *Comparability*: metric definition, sensor/methodology; Next-day ground reporting (14 March 2018) from Stari put in Hrvatska Kostajnica corroborating ~10 destroyed or heavily damaged houses, ~80 cm snowmelt + Una River flood conditions, and zero fatalities, without EO metrics.
10. **[Klizište u Hrvatskoj Kostajnici uništilo desetak kuća, premijer obećao pomoć](https://www.radio-banovina.hr/kliziste-u-hrvatskoj-kostajnici-unistilo-desetak-kuca-premijer-obecao-pomoc/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Radio Banovina | 2018)
   - *Finding*: Confirms roughly ten residential houses were leveled or severely damaged along Stari put on 13 March 2018 while Civil Protection and Prime Minister Andrej Plenković were on site for Una River flooding.
   - *Comparability*: metric definition, sensor/methodology; Same-day regional crisis report (13 March 2018) from the Hrvatska Kostajnica Civil Protection inspection confirming ~10 leveled/heavily damaged homes and road destruction, without satellite measurements.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" landslide March 2018 area elevation drop Sentinel-1 DInSAR households`
- `"Multi-Level Sensing Technologies in Landslide Research" "Hrvatska Kostajnica" Podolszki DInSAR`
- `Hrvatska Kostajnica March 13 2018 landslide destroyed houses Croatia Red Cross government`
- `"10.3390/s22010177" "Hrvatska Kostajnica" "175" OR "114" OR "61" OR "hectares" OR "households" OR "DInSAR"`
- `site:vlada.gov.hr OR site:reliefweb.int OR site:hgi-cgs.hr "Hrvatska Kostajnica" 2018 landslide OR klizište`
- `"sentiwiki.copernicus.eu" OR "sentinel.esa.int" Sentinel-1 GRD amplitude phase interferometry SLC`
