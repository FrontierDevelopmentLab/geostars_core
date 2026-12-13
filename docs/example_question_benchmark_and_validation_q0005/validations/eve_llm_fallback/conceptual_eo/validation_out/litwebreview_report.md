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
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 2 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): sensor/methodology, spatial extent, metric definition, no direct answer, temporal span
- **Question**: For the March 2018 landslide in Hrvatska Kostajnica, Croatia, what were the total area and elevation drop, how much displacement was captured by Sentinel-1 C-band DInSAR, and how many households were destroyed or heavily damaged?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Authoritative open-access literature (Podolszki et al., Sensors 2022, DOI: 10.3390/s22010177), Croatian Geological Survey reports, and contemporaneous news establish that the March 13, 2018 Hrvatska Kostajnica landslide covered ~5 ha (0.05 km2; ~12.5 ha wider endangered zone), spanned ~60-61 m crown-to-toe elevation drop (~26-30 m main scarp), destroyed or heavily damaged ~10-12 households, and exhibited no pre-failure creep and only ~2 cm localized LOS signal in Sentinel-1 C-band DInSAR due to rapid multi-meter phase decorrelation. The candidate abstains on elevation drop and DInSAR displacement while introducing contradicted fallback claims ('March 1, 2018', '0.5 km2'—a 10x overestimate, and non-existence of open-access DInSAR studies).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `total_landslide_area_km2` | 0.5 | 0.05 to 0.125 | km2 | contradictory | Direct Comparable Answer; Candidate's fallback general-knowledge claim of ~0.5 km2 (50 ha) overestimates the ~5 ha (0.05 km2) active landslide area by 10x and exceeds even the ~12.5 ha (0.125 km2) wider endangered zone by 4x. | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |
| `households_impacted` | 30 | 10 to 12 | households | divergent | Partially Comparable; metric definition; Candidate cites 'at least 30 households were evacuated' instead of answering destroyed/heavily damaged households (~10-12 residential houses along Stari put: 6-7 completely destroyed and 4-5 severely damaged). | Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia |

## Triangulation With Steps 1-7 Validation Outcomes [(?)](# "Steps 1-7 Triangulation: Reconciles internal flags and caveats from Steps 1-7 against external scientific and agency findings (LIT-05).")

| Prior Step [(?)](# "Prior Step: Prior GeoSTARS validation step.") | Check IDs [(?)](# "Check IDs: Canonical XXX-NN check codes.") | Internal Finding [(?)](# "Internal Finding: Internal finding or caveat surfaced in Steps 1-7.") | External Context [(?)](# "External Context: Relevant external paper or agency context.") | Alignment [(?)](# "Alignment: Alignment outcome (confirms, explains caveat, qualifies, contextualizes, or contradicts).") |
| :--- | :--- | :--- | :--- | :--- |
| `physics` | PHY-04 | Step 1 flagged that C-band DInSAR (~2.8 cm/fringe) suffers phase aliasing and coherence loss during rapid meter-scale landslide collapse. | Podolszki et al. (2022, Sensors, DOI: 10.3390/s22010177) directly confirm this exact physical limit at Hrvatska Kostajnica: Sentinel-1 SBAS-DInSAR detected no pre-failure creep and only minor (~2 cm) localized LOS shifts, failing to capture the sudden multi-meter collapse on March 13, 2018. | confirms |
| `compatibility` | CMP-01, CMP-03 | Step 3 warned that Sentinel Hub / retired Copernicus Open Access Hub do not serve ready-made DInSAR displacement maps and that high-resolution UAV/LiDAR DEMs are required for localized landslide elevation drop. | HGI-CGS and Podolszki et al. (2022) used March 14, 2018 UAV photogrammetry, 2021 airborne LiDAR DEMs, and ERT to measure the ~60-61 m crown-to-toe elevation drop (~26-30 m main scarp), while performing dedicated SBAS-DInSAR processing on Sentinel-1 SLC archives. | confirms |
| `compatibility` | CMP-04 | Step 3 noted that the candidate contradicted its opening abstention by offering ungrounded general-knowledge numbers ('March 1, 2018', '0.5 km2', 'at least 30 households'). | External peer-reviewed and news records show those ungrounded fallback figures are factually wrong: the landslide occurred on March 13, 2018 (not March 1), covered ~5 ha / 0.05 km2 (not 0.5 km2), and destroyed or heavily damaged ~10-12 households. | confirms |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Multi-Level Sensing Technologies in Landslide Research—Hrvatska Kostajnica Case Study, Croatia](https://doi.org/10.3390/s22010177)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Sensors (MDPI) | 2022)
   - *Finding*: The March 13, 2018 landslide covered ~5 ha (0.05 km2; ~300 x 300 m, with ~12.5 ha wider endangered zone), spanned ~60-61 m crown-to-toe elevation difference (~175 m to ~114 m a.s.l.) with up to ~26-30 m main scarp height, destroyed or heavily damaged ~10 households (~20 at risk in wider zone), and showed no remarkable pre-failure creep and only minor (~2 cm) localized LOS signal in Sentinel-1 C-band DInSAR because rapid multi-meter collapse exceeded the ~2.8 cm half-wavelength threshold.
   - *Comparability*: Directly investigates the March 13, 2018 Hrvatska Kostajnica landslide (Kubarnovo brdo / Stari put), reporting total landslide area, crown-to-toe elevation drop and scarp height, Sentinel-1 C-band DInSAR displacement results, and destroyed/damaged household counts.
   - *DOI*: `10.3390/s22010177`
2. **[Inženjerskogeološka istraživanja klizišta u Hrvatskoj Kostajnici (Croatian Geological Survey Report)](https://www.hgi-cgs.hr/wp-content/uploads/2025/10/Podolszki-Laszlo-hr.pdf)** (Government / Space Agency | Tier 1 (Authoritative) | Direct Comparable Answer | Croatian Geological Survey (Hrvatski geološki institut, HGI-CGS) | 2022)
   - *Finding*: Emergency UAV mapping on March 14, 2018 and subsequent 2021 LiDAR and ERT surveys established the ~5 ha (~300 x 300 m) failure footprint, ~60 m relief drop, and confirmed rapid snowmelt (~80 cm snow) plus Una River flooding as triggers.
   - *Comparability*: Official national geological survey documentation of the March 13, 2018 Kubarnovo brdo landslide geometry, UAV/LiDAR/ERT surveys, and Sentinel-1 DInSAR monitoring.
3. **[Katastrofalan odron u Hrvatskoj, klizišta aktivirana i u BiH](https://balkans.aljazeera.net/news/balkan/2018/3/14/katastrofalan-odron-u-hrvatskoj-klizista-aktivirana-i-u-bih)** (News & Journalism | Tier 3 (News / Media) | Partially Comparable | Al Jazeera Balkans | 2018)
   - *Finding*: On March 13, 2018, a sudden hillside landslide along Stari put in Hrvatska Kostajnica destroyed 6-7 residential houses and severely damaged 4-5 more (~11-12 houses total), with zero fatalities after residents fled upon hearing ground cracking.
   - *Comparability*: sensor/methodology; Contemporaneous disaster reporting on the March 13, 2018 Hrvatska Kostajnica landslide documenting impacted residential houses along Stari put, without remote-sensing area or DInSAR measurements.
4. **[Rockfall and Slope Instability Remediation in Hrvatska Kostajnica](https://www.geotech.hr/en/rockfall-remediation-hrvatska-kostajnica-2/)** (Scientific Community Report | Tier 2 (Preprint / Community) | Partially Comparable | Geotech Geotechnical Engineering Consortium | 2018)
   - *Finding*: Extreme March 2018 hydro-meteorological forcing (rapid snowmelt and Una River highstand) triggered multiple slope instabilities across Hrvatska Kostajnica.
   - *Comparability*: spatial extent, metric definition, no direct answer; Covers concurrent March 2018 geotechnical slope/rockfall hazards in Hrvatska Kostajnica under the same snowmelt and Una River flood regime, without quantifying the Stari put landslide area or DInSAR phase.
5. **[Sentinel-1 Applications — Land Monitoring and SAR Interferometry](https://sentiwiki.copernicus.eu/web/s1-applications)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | European Space Agency / Copernicus SentiWiki | 2024)
   - *Finding*: Sentinel-1 C-band (~5.55 cm wavelength) interferometry measures mm-to-cm line-of-sight surface deformation from Level-1 SLC phase pairs, subject to half-wavelength (~2.8 cm) phase-unwrapping gradients and coherence preservation.
   - *Comparability*: spatial extent, temporal span, no direct answer; Official ESA/Copernicus technical reference on Sentinel-1 C-band SAR interferometry capabilities and wavelength constraints.
6. **[Landslide Detection Using Time-Series InSAR Method along the Kangding-Batang Section of Shanghai-Nyalam Road](https://doi.org/10.3390/rs15051452)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Remote Sensing (MDPI) | 2023)
   - *Finding*: Time-series C-band InSAR captures slow creeping landslides (mm-cm/yr) but suffers coherence loss and velocity decorrelation when sudden displacements exceed half a radar wavelength between acquisitions.
   - *Comparability*: spatial extent, temporal span, no direct answer; Methodological InSAR landslide study illustrating C-band decorrelation over rapid displacements and vegetated steep slopes.
   - *DOI*: `10.3390/rs15051452`
7. **[M3LEO: A Multi-Modal, Multi-Label Earth Observation Dataset Integrating Interferometric SAR and Multispectral Data](https://arxiv.org/abs/2406.04230)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2024)
   - *Finding*: Generating interferometric SAR products requires dedicated SLC complex phase processing and coherence handling distinct from standard GRD backscatter visualization portals.
   - *Comparability*: spatial extent, temporal span, no direct answer; Preprint contextualizing multi-modal Sentinel-1 InSAR coherence/interferometric products vs. standard backscatter/optical layers.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Hrvatska Kostajnica landslide 2018 Sentinel-1 DInSAR`
- `Hrvatska Kostajnica landslide March 2018 Croatia`
- `landslide Sentinel-1 InSAR`
- `"Hrvatska Kostajnica" landslide March 2018 area elevation drop Sentinel-1 DInSAR`
- `"Hrvatska Kostajnica" landslide 2018 households destroyed damaged hectares m2`
- `"Hrvatska Kostajnica" landslide Copernicus OR ESA OR "Croatian Geological Survey" OR ReliefWeb 2018`
- `"Kubarnovo brdo" "Hrvatska Kostajnica" landslide area ha m2 DOI`
- `"10.3390/s22010177" "Hrvatska Kostajnica" "ha" "households" "DInSAR"`
- `"Hrvatska Kostajnica" klizište OR landslide 2018 site:hgi-cgs.hr`
- `"Hrvatska Kostajnica" landslide March 2018 site:vlada.gov.hr OR site:reuters.com OR site:balkans.aljazeera.net`
