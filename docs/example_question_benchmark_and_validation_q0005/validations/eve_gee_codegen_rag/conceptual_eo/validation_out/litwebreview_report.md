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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 4 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): no direct answer, metric definition, sensor/methodology, spatial extent
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

The candidate arm (eve_gee_codegen_rag) crashed during GEE execution (exec_ok=false) and yielded zero numeric answers, while proposing scientifically invalid GEE proxies. Directly comparable peer-reviewed research on the March 13, 2018 Hrvatska Kostajnica landslide (Podolszki et al., 2022, Sensors 22(1):177) and Croatian official records establish an active landslide area of ~5 ha (~300 x 300 m; ~12.5 ha wider zone), a ~60–61 m crown-to-toe elevation drop (175 m to 114 m a.s.l., ~26–30 m main scarp), ~10 destroyed or heavily damaged households along Stari put, and that Sentinel-1 C-band DInSAR could not resolve the sudden multi-meter failure (>2.8 cm half-wavelength phase limit) and found no long-term precursory creep.

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-03, PHY-04 | Candidate attempts DInSAR/coherence on amplitude-only COPERNICUS/S1_GRD (with non-existent .coherence() and 'HH' band) and uses static year-2000 SRTM over a 5 km circle for 2018 elevation drop. | Podolszki et al. (2022, Sensors, DOI: 10.3390/s22010177), Tzouvaras (2021), and Crosetto et al. (2020) confirm that Sentinel-1 DInSAR requires SLC complex phase imagery, that C-band DInSAR could not resolve the sudden multi-meter March 13, 2018 slide (>2.8 cm half-wavelength limit, with no significant pre-failure creep), and that UAV photogrammetry and LiDAR DEMs were required to measure the ~5 ha area and ~60–61 m crown-to-toe drop (175 m to 114 m a.s.l.). | confirms |
| `compatibility` | CMP-01, CMP-03, CMP-04 | Candidate omits pre/post change detection and landslide localization, applying NDVI < 0.3 and WSF built-pixel summation across a 78.5 km2 circle and crashing at runtime (exec_ok=false). | Published field, UAV/LiDAR, government (MPGI), and news evidence show the actual landslide affected ~5 ha on Kubarnovo brdo and destroyed/heavily damaged ~10 households along Stari put—orders of magnitude smaller than an unmasked 5 km radius urban/winter-NDVI footprint, and non-derivable from GEE without post-event VHR/UAV/civil survey data. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: The March 13, 2018 rotational/composite landslide covered ~5 ha (~300 x 300 m active slide within a ~12.5 ha broader zone), dropped ~60–61 m from crown (~175 m a.s.l.) to toe (~114 m a.s.l., with a ~26–30 m main scarp), and destroyed or heavily damaged ~10 households along Stari put Street. Sentinel-1 C-band DInSAR (Dec 2014–Jun 2020) could not capture the sudden multi-meter co-failure displacement because movement exceeded the 2.8 cm half-wavelength limit, and showed no remarkable pre-failure slow creep (only minor ~2 cm localized variations).
   - *Comparability*: Directly investigates the March 13, 2018 Hrvatska Kostajnica landslide (Kubarnovo brdo / Stari put) and reports active area, crown-to-toe elevation drop, Sentinel-1 C-band DInSAR displacement results, and destroyed/heavily damaged households.
   - *DOI*: `10.3390/s22010177`
2. **[Croatian Geological Survey (HGI-CGS) Institutional Research Profile & Hrvatska Kostajnica Multi-Level Landslide Investigation](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Croatian Geological Survey (HGI-CGS) | 2025)
   - *Finding*: Documents HGI-CGS emergency geological mapping beginning March 14, 2018 using UAV photogrammetry, airborne LiDAR DEMs, electrical resistivity tomography, and Sentinel-1 radar interferometry.
   - *Comparability*: no direct answer; Official national geological survey documentation of the emergency March 14, 2018 UAV, LiDAR, ERT, and Sentinel-1 DInSAR field and remote-sensing campaign in Hrvatska Kostajnica.
3. **[Stambeno zbrinjavanje obitelji čije su kuće stradale zbog klizišta (Housing Reconstruction for Families Affected by the Hrvatska Kostajnica Landslide)](https://mpgi.gov.hr/vijesti-8/stambeno-zbrinjavanje-obitelji-cije-su-kuce-stradale-zbog-klizista-6765/6765)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Ministry of Physical Planning, Construction and State Assets, Republic of Croatia | 2018)
   - *Finding*: Confirms state housing replacement for families whose homes were destroyed or rendered uninhabitable by the March 13, 2018 Hrvatska Kostajnica landslide.
   - *Comparability*: metric definition, sensor/methodology; Official Croatian government civil/housing recovery bulletin corroborating residential household destruction in Hrvatska Kostajnica without satellite EO measurements.
4. **[Croatian Red Cross Psychosocial Support & Emergency Response to the March 13, 2018 Hrvatska Kostajnica Landslide](http://www.pfa-ce.eu/news.html)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Psychological First Aid in Central Europe (PFA-CE) / Croatian Red Cross | 2018)
   - *Finding*: Documents immediate evacuation and emergency shelter for families displaced when the March 13, 2018 snowmelt- and flood-triggered landslide destroyed and damaged homes along Stari put.
   - *Comparability*: metric definition, sensor/methodology; Humanitarian field assessment of evacuated households on March 13, 2018; does not measure remote-sensing area, elevation drop, or DInSAR phase.
5. **[Klizište u Hrvatskoj Kostajnici uništilo desetak kuća, premijer obećao pomoć](https://www.radio-banovina.hr/kliziste-u-hrvatskoj-kostajnici-unistilo-desetak-kuca-premijer-obecao-pomoc/)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Radio Banovina | 2018)
   - *Finding*: Reports approximately ten houses destroyed or severely damaged on Stari put in Hrvatska Kostajnica on March 13, 2018, with residents evacuated safely and zero fatalities.
   - *Comparability*: sensor/methodology; Contemporaneous regional news coverage of the March 13, 2018 disaster reporting household damage counts from field authorities.
6. **[Statistical Time-Series Analysis of Interferometric Coherence from Sentinel-1 Sensors for Landslide Detection and Early Warning](https://doi.org/10.3390/s21206799)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Sensors (MDPI) | 2021)
   - *Finding*: Demonstrates that Sentinel-1 interferometric coherence drop detects rapid surface decorrelation from landslides, but requires co-registered Single Look Complex (SLC) phase pairs.
   - *Comparability*: spatial extent, no direct answer; Methodological SAR study confirming that interferometric coherence requires Sentinel-1 SLC complex phase imagery rather than GRD amplitude products.
   - *DOI*: `10.3390/s21206799`
7. **[The Evolution of Wide-Area DInSAR: From Regional and National Services to the European Ground Motion Service](https://doi.org/10.3390/rs12122043)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2020)
   - *Finding*: Explains that C-band (5.6 cm wavelength) DInSAR can track mm/yr slow ground deformation from SLC stacks, whereas sudden meter-scale mass movements exceed the 2.8 cm half-wavelength phase-unwrapping threshold.
   - *Comparability*: spatial extent, no direct answer; Review of Sentinel-1 C-band DInSAR capabilities and physical phase-gradient limitations across Europe.
   - *DOI*: `10.3390/rs12122043`
8. **[Improving Landslide Detection on SAR Data through Deep Learning](https://arxiv.org/abs/2105.00782v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv / IEEE Geoscience and Remote Sensing Letters | 2021)
   - *Finding*: Shows Sentinel-1 GRD backscatter intensity can assist post-event scar classification when paired with pre/post change features, but does not provide interferometric phase displacement.
   - *Comparability*: spatial extent, sensor/methodology, no direct answer; arXiv preprint evaluating Sentinel-1 GRD backscatter vs. Sentinel-2 optical landslide detection, illustrating what GRD amplitude can and cannot measure.
   - *DOI*: `10.1109/lgrs.2021.3127073`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018`
- `Sentinel-1 DInSAR landslide phase aliasing decorrelation C-band`
- `SAR interferometry landslide displacement Sentinel-1`
- `"Hrvatska Kostajnica" landslide 2018 area "Sentinel-1" DInSAR displacement`
- `"Hrvatska Kostajnica" March 2018 landslide area elevation drop households OR houses destroyed damaged`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" landslide DOI OR MDPI OR Landslides OR "Remote Sensing"`
- `"10.3390/s22010177" "Hrvatska Kostajnica" DInSAR displacement ha households elevation`
- `"Hrvatska Kostajnica" klizište ožujak 2018 kuće`
