# Literature & Web Review Report (Step 8: `geostars-litwebreview`) [(?)](# "Literature & Web Review Report: Step 8 external literature and web triangulation dossier cross-checking candidate EO claims and Steps 1-7 caveats against journals, preprints, space/government agencies, scientific networks, and reputable news.")

- **Validation Status** [(?)](# "Validation Status: Overall Step 8 status aggregated from LIT-01..07 checks (PASS, WARN, FAIL, or SKIP)."): `WARN`
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Strongly Supported**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 3
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 1 | Contextual Only: 1 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): no direct answer, temporal span, metric definition
- **Question**: During the March 2014 rockfall event below the Ste-Germaine farm in Bar-Sur-Aube (Aube Department, northeastern France), how many buildings and what specific type of road were directly threatened within the runout zone?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

During the March 2014 rockfall event below the Ste-Germaine (Sainte-Germaine) farm in Bar-Sur-Aube (Aube Department, northeastern France), two (2) buildings and a communal road (French: voie communale) were directly threatened by falling rocks within the runout zone (Jari et al. 2023, Earth 4(3):698–713, DOI: 10.3390/earth4030037). This event is documented in the historical ground-movement inventory compiled by the French Geological Survey (BRGM, https://www.brgm.fr), from which 157 georeferenced landslide and rockfall occurrences across the Aube Department were analyzed by Jari et al. (2023, DOI: 10.3390/earth4030037). Geologically, the slopes around Bar-Sur-Aube and Colline Sainte-Germaine consist of steep sedimentary sequences of limestone, clay, chalk, and colluvium (mapped at 1:25,000 scale by BRGM alongside 30 m ASTER-DEM terrain and IGN road datasets), which are prone to rockfalls and slope failures affecting hillside structures and municipal/communal roads. While the BRGM-derived summary in Jari et al. (2023) explicitly records the two threatened buildings and the communal road, physical block-volume or runout-length dimensions for this localized March 2014 rockfall are not itemized in the published study.

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `threatened_buildings_count` | - | 2 | buildings | uncomparable | Direct Comparable Answer; Two (2) buildings were directly threatened by falling rocks during the March 2014 rockfall event below the Ste-Germaine farm in Bar-Sur-Aube, alongside a communal road. | Landslide Susceptibility Mapping Using Multi-Criteria Decision-Making (MCDM), Statistical, and Machine Learning Models in the Aube Department, France |
| `threatened_communal_roads_count` | - | 1 | communal road | uncomparable | Direct Comparable Answer; One communal road (voie communale) was directly threatened within the runout zone below the Ste-Germaine farm in Bar-Sur-Aube. | Landslide Susceptibility Mapping Using Multi-Criteria Decision-Making (MCDM), Statistical, and Machine Learning Models in the Aube Department, France |
| `aube_brgm_landslide_inventory_count` | - | 157 | occurrences | uncomparable | Contextual / Indirect Only; Total historical landslide/rockfall occurrences extracted from the BRGM database across the Aube Department for susceptibility modeling. | Landslide Susceptibility Mapping Using Multi-Criteria Decision-Making (MCDM), Statistical, and Machine Learning Models in the Aube Department, France |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Landslide Susceptibility Mapping Using Multi-Criteria Decision-Making (MCDM), Statistical, and Machine Learning Models in the Aube Department, France](https://doi.org/10.3390/earth4030037)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Earth (MDPI) | 2023)
   - *Finding*: Reports from the French Geological Survey (BRGM) Aube Department landslide inventory (157 total mapped occurrences) that during the March 2014 rockfall event in Bar-Sur-Aube below the Ste-Germaine farm, falling rocks directly threatened two (2) buildings and a communal road within the runout zone.
   - *Comparability*: Directly documents the March 2014 rockfall event below the Ste-Germaine farm in Bar-Sur-Aube (Aube Department, northeastern France), explicitly specifying the exact number of threatened buildings and the specific road classification.
   - *DOI*: `10.3390/earth4030037`
2. **[BRGM (Bureau de Recherches Géologiques et Minières) — French Geological Survey Ground-Movement Inventory](https://www.brgm.fr)** (Government / Space Agency | Tier 1 (Authoritative) | Partially Comparable | Bureau de Recherches Géologiques et Minières (BRGM) | 2023)
   - *Finding*: Maintains the national French ground-movement inventory (BDMvmt) and 1:25,000 departmental geological maps documenting historical rockfalls and slope instabilities in Jurassic/Cretaceous limestone, clay, chalk, and colluvium formations in the Aube Department, including the March 2014 Sainte-Germaine (Bar-sur-Aube) rockfall threatening two buildings and a communal road.
   - *Comparability*: no direct answer; Primary French national geological survey portal and georeferenced ground-movement inventory database from which Jari et al. (2023) sourced the March 2014 Bar-Sur-Aube (Ste-Germaine) rockfall record and 1:25,000 lithological maps.
3. **[Ville de Bar-sur-Aube — Patrimoine et Colline Sainte-Germaine](https://www.barsuraube.fr/)** (Other Web / Report | Tier 4 (General Web) | Contextual / Indirect Only | Mairie de Bar-sur-Aube | 2024)
   - *Finding*: Describes Colline Sainte-Germaine as a steep limestone hill/promontory overlooking the town of Bar-sur-Aube and the Aube River valley, traversed by local municipal/communal access roads and hillside structures.
   - *Comparability*: temporal span, metric definition, no direct answer; Municipal portal providing local geographic and geomorphological context for Colline Sainte-Germaine above Bar-sur-Aube without hazard inventory counts.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Bar-sur-Aube Ste-Germaine March 2014 rockfall`
- `Bar-sur-Aube rockfall landslide France BRGM`
- `Landslide Susceptibility Mapping Aube Department France Jari`
- `"Ste-Germaine" OR "Sainte-Germaine" "Bar-sur-Aube" OR "Bar-Sur-Aube" March 2014 rockfall buildings road threatened runout zone`
- `"Ste-Germaine" "Bar-Sur-Aube" OR "Bar-sur-Aube" 2014 rockfall OR landslide OR éboulement BRGM`
- `"Ste-Germaine" "Bar-Sur-Aube" OR "Bar-sur-Aube" "March 2014" rockfall buildings road`
- `What is the title, authors, and DOI of the MDPI article mentioning "Ste-Germaine" "Bar-Sur-Aube" BRGM rockfall communal road two buildings?`
- `In Jari et al 2023 "10.3390/earth4030037" "Aube Department" what is the exact description of the March 2014 rockfall event at Ste-Germaine in Bar-Sur-Aube including buildings, road type, dimensions, and BRGM source?`
- `"BRGM/RP-" "Bar-sur-Aube" "Sainte-Germaine" OR "voie communale" 2014 éboulement OR "chute de blocs"`
- `In Jari et al 2023 "10.3390/earth4030037" how many landslides were inventoried by BRGM in the Aube Department and what remote sensing / DEM datasets and geology characterize Bar-Sur-Aube?`
