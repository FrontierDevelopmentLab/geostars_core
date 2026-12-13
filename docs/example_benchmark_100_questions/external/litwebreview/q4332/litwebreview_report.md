# Literature & Web Review Report (Step 8: `geostars-litwebreview`) [(?)](# "Literature & Web Review Report: Step 8 external literature and web triangulation dossier cross-checking candidate EO claims and Steps 1-7 caveats against journals, preprints, space/government agencies, scientific networks, and reputable news.")

- **Validation Status** [(?)](# "Validation Status: Overall Step 8 status aggregated from LIT-01..07 checks (PASS, WARN, FAIL, or SKIP)."): `WARN`
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Strongly Supported**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 6
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 2 | Partially Comparable: 2 | Contextual Only: 2 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, sensor/methodology, temporal span, no direct answer
- **Question**: Across the globe from 2016 to the end of 2018, how many commercial-, industrial-, and utility-scale photovoltaic solar facilities (>10 kW) were operating worldwide, what total generating capacity did they reach following post-2009 annual growth, and which pre-existing land-cover classes hosted the largest shares?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

Across the globe from 2016 to the end of 2018, a total of 68,661 commercial-, industrial-, and utility-scale photovoltaic (PV) solar facilities (>10 kW nameplate capacity) were located and verified worldwide using machine-learning segmentation of ESA Sentinel-2 (10 m) and Airbus SPOT 6/7 (1.5 m) satellite imagery—an increase of 432% in tracked facilities over prior asset-level datasets (Kruitwagen et al. 2021, https://doi.org/10.1038/s41586-021-03957-7; Zenodo dataset, https://doi.org/10.5281/zenodo.5005867). Following rapid post-2009 expansion of 41% per year in global PV generating capacity, these >10 kW installations reached an estimated cumulative generating capacity of 423 GW (uncertainty range −75/+77 GW, or 348–500 GW) by the end of 2018 (Kruitwagen et al. 2021, https://doi.org/10.1038/s41586-021-03957-7). For cross-scope comparison, official administrative totals that also include small (<10 kW) residential rooftop systems reported 481.8 GW (IRENA 2019, https://www.irena.org/publications/2019/Mar/Renewable-Capacity-Statistics-2019) to 512 GW (IEA-PVPS 2019, https://iea-pvps.org/trends_reports/trends-2019/) at year-end 2018. Historical land-cover enrichment prior to each facility's estimated installation date showed that pre-existing cropland hosted the largest share of PV solar facilities globally, followed in second place by aridlands and in third place by grassland (Kruitwagen et al. 2021, https://doi.org/10.1038/s41586-021-03957-7); exact numerical class percentages from the paywalled main-text figure breakdown are not itemized in public abstracts and repository summaries.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `global_pv_facilities_gt_10kw_count` | - | 68661 | facilities | uncomparable | Direct Comparable Answer; Verified commercial-, industrial-, and utility-scale (>10 kW) PV generating facilities mapped globally across 2016–2018 Sentinel-2 and SPOT 6/7 imagery (+432% over prior asset-level inventories). | A global inventory of photovoltaic solar energy generating units |
| `global_pv_generating_capacity_end_2018` | - | 348 to 500 | GW | uncomparable | Direct Comparable Answer; Estimated cumulative generating capacity of mapped >10 kW PV facilities as of the end of 2018: 423 GW with uncertainty range −75/+77 GW (348–500 GW). | A global inventory of photovoltaic solar energy generating units |
| `post_2009_annual_pv_capacity_growth_rate` | - | 41 | %/year | uncomparable | Direct Comparable Answer; Compound annual growth rate of global PV solar energy generating capacity between 2009 and 2018 reported by Kruitwagen et al. (2021). | A global inventory of photovoltaic solar energy generating units |
| `total_global_pv_capacity_all_sizes_irena_2018` | - | 481.8 | GW | uncomparable | Partially Comparable; metric definition, sensor/methodology; IRENA administrative total at end of 2018 including <10 kW residential rooftop PV; consistent with 423 GW (−75/+77 GW) for >10 kW facilities once small distributed systems (~15–20% of global capacity) are excluded. | Renewable Capacity Statistics 2019 |
| `total_global_pv_capacity_all_sizes_iea_pvps_2018` | - | 512 | GW | uncomparable | Partially Comparable; metric definition, sensor/methodology; IEA-PVPS cumulative DC capacity across all system sizes at end of 2018, including small residential/off-grid systems below the 10 kW remote-sensing threshold. | Trends in Photovoltaic Applications 2019 |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[A global inventory of photovoltaic solar energy generating units](https://doi.org/10.1038/s41586-021-03957-7)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Nature | 2021)
   - *Finding*: Located and verified 68,661 PV solar facilities (>10 kW) globally (+432% over prior asset-level datasets). Following 41% per year growth in PV generating capacity since 2009, mapped facilities reached an estimated 423 GW (−75/+77 GW, i.e., 348–500 GW) by the end of 2018, with most facilities sited on pre-existing cropland, followed by aridlands and grassland.
   - *Comparability*: Directly maps global commercial-, industrial-, and utility-scale (>10 kW) PV solar facilities from 2016–2018 Sentinel-2 and SPOT 6/7 imagery, reporting post-2009 growth, end-of-2018 capacity, and pre-existing land-cover siting.
   - *DOI*: `10.1038/s41586-021-03957-7`
2. **[A global inventory of solar photovoltaic generating units - dataset](https://zenodo.org/record/5005868)** (Scientific Community Report | Tier 2 (Preprint / Community) | Direct Comparable Answer | Zenodo / University of Oxford & World Resources Institute | 2021)
   - *Finding*: Provides the 68,661 verified global PV facility polygons (>10 kW) detected from Sentinel-2 (2016–2018) and Airbus SPOT 6/7 imagery, with estimated installation dates, nameplate capacity estimates totaling 423 GW (−75/+77 GW), and historic land-cover attributes.
   - *Comparability*: Official open-access geospatial vector inventory accompanying Kruitwagen et al. (2021) for global >10 kW PV installations imaged in 2016–2018.
   - *DOI*: `10.5281/zenodo.5005867`
3. **[Renewable Capacity Statistics 2019](https://www.irena.org/publications/2019/Mar/Renewable-Capacity-Statistics-2019)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | International Renewable Energy Agency (IRENA) | 2019)
   - *Finding*: Cumulative global installed solar PV capacity across all market segments (including residential rooftops <10 kW) reached 481.8 GW at the end of 2018 (487.3 GW total solar including ~5.5 GW CSP).
   - *Comparability*: metric definition, sensor/methodology; Reports national statistical totals for all solar PV capacity at the end of 2018 including <10 kW residential rooftop systems, rather than satellite-detected >10 kW facilities alone.
4. **[Trends in Photovoltaic Applications 2019](https://iea-pvps.org/trends_reports/trends-2019/)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | IEA Photovoltaic Power Systems Programme (IEA-PVPS) | 2019)
   - *Finding*: Global cumulative installed PV capacity across all grid-connected and off-grid segments surpassed 512 GW by the end of 2018.
   - *Comparability*: metric definition, sensor/methodology; Aggregates utility, commercial, and residential (<10 kW) DC PV installations from national market surveys through end of 2018 rather than remote-sensing >10 kW footprints.
5. **[Global photovoltaic solar panel dataset from 2019 to 2022](https://doi.org/10.1038/s41597-025-04985-y)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Scientific Data | 2025)
   - *Finding*: Produces an annual 20 m global PV dataset for 2019–2022 building on earlier 2016–2018 global satellite PV inventories.
   - *Comparability*: temporal span, no direct answer; Extends global 20 m Sentinel-2 PV panel mapping to 2019–2022 rather than covering the 2016–2018 inventory period.
   - *DOI*: `10.1038/s41597-025-04985-y`
6. **[Cropland and rooftops: the global undertapped potential for solar photovoltaics](https://doi.org/10.1088/1748-9326/accc47)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Environmental Research Letters | 2023)
   - *Finding*: Demonstrates high global co-location suitability of solar PV on agricultural croplands due to insolation, gentle slope, and proximity to electricity demand.
   - *Comparability*: metric definition, no direct answer; Evaluates global agrivoltaic cropland and rooftop PV suitability rather than historical 2016–2018 operating facility counts.
   - *DOI*: `10.1088/1748-9326/accc47`

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `global inventory photovoltaic solar energy generating units 2016 2018 land cover`
- `A global inventory of photovoltaic solar energy generating units Kruitwagen`
- `"global inventory of photovoltaic solar energy generating units" "10 kW" 2016 2018 capacity land cover`
- `Kruitwagen 2021 "photovoltaic" "68,661" OR "generating capacity" cropland arid grassland 2009 growth`
- `"10.1038/s41586-021-03957-7" Kruitwagen "68,661" "423" cropland aridlands grassland percent share`
- `IRENA "Renewable Capacity Statistics" 2018 global solar PV capacity GW IEA PVPS 2018`
- `"Kruitwagen" "cropland" "aridlands" "grassland" "%" OR "percent" photovoltaic Nature 2021`
- `"68,661" "423" "Sentinel-2" SPOT Kruitwagen cropland Zenodo DOI land-cover percentage`
- `"ora.ox.ac.uk" Kruitwagen "cropland" "arid" "grassland" "68,661" "423"`
