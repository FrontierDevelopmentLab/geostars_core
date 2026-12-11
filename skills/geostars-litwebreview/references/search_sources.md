# Multi-Source Search Strategy for EO Literature & Web Review

When executing Step 8 (`geostars-litwebreview`), combine deterministic scholarly queries via
`./scripts/litreview search` with live host-agent web searches across all five source groups.

## 1. Peer-Reviewed Journals (`journal_article`)
- **Container CLI**: `./scripts/litreview search --sources openalex,crossref --query "..."`
- **Key venues**: *Remote Sensing of Environment*, *Nature*, *Science*, *Earth System Science Data*, *The Cryosphere*, *IEEE TGRS*, *ISPRS Journal of Photogrammetry and Remote Sensing*, *Geophysical Research Letters*, *Remote Sensing (MDPI)*, *Hydrology and Earth System Sciences*.
- Look for: quantitative area/volume/trend baselines, sensor biases (e.g., Sentinel-1 SAR vs. optical Sentinel-2/Landsat), and error bars.

## 2. Preprints (`arxiv_preprint`)
- **Container CLI**: `./scripts/litreview search --sources arxiv --query "..."`
- **Host web search**: `site:arxiv.org`, `essopenarchive.org`, `egusphere.copernicus.org` (especially valuable for recent events in the last 1–2 years not yet through full peer review).

## 3. Government & Space Agencies (`government_agency`)
- **Emergency & hazard mapping**: Copernicus Emergency Management Service (`emergency.copernicus.eu`, EMSR activations), UNOSAT (`unosat.org`), ReliefWeb (`reliefweb.int`).
- **Space & Earth science agencies**: ESA (`esa.int`), NASA Earth Observatory / Earthdata (`earthobservatory.nasa.gov`, `nasa.gov`), USGS (`usgs.gov`), NOAA (`noaa.gov`), Copernicus Climate Change Service (`climate.copernicus.eu`), ECMWF (`ecmwf.int`), JAXA, INPE (PRODES/DETER).
- **National & international bodies**: IPCC, WMO, AEMET, Meteo-France, IGN, CHJ, Met Office, DWD, national environmental ministries.

## 4. Scientific Community Reports & Networks (`scientific_community`)
- **Cryosphere**: World Glacier Monitoring Service (`wgms.ch`), GLIMS (`glims.org`), NSIDC (`nsidc.org`).
- **Climate & attribution**: World Weather Attribution (`worldweatherattribution.org`), Carbon Brief (`carbonbrief.org`).
- **Forests & fires**: Global Forest Watch (`globalforestwatch.org`), EFFIS (`effis.jrc.ec.europa.eu`), GWIS.
- **Academic & consortium bulletins**: university field-campaign summaries, EGU/AGU technical briefings, Zenodo open datasets.

## 5. Reputable News & Other Relevant Web Information (`news_media`, `other_web`)
- Reputable international/regional news (Reuters, AP, BBC, El Pais, Le Monde, The Guardian, Eos, Phys.org) often quote official preliminary estimates, ground-truth casualty/damage footprints, exact flood peak dates, or local infrastructure effects that explain why a satellite snapshot differs from cumulative event totals.
- Any other credible web page (local hydrological basin bulletins, regional GIS portals, open datasets) that helps confirm or challenge the EO answer and Steps 1–7 caveats.

## 6. Optional Opt-In Source: ESA Earth Virtual Expert (`geostars-eve` MCP — Off by Default)
- **Disabled by default**: Do **not** query `geostars-eve` during routine Step 8 reviews unless the user **explicitly requests** consulting ESA EVE (pass `--include-eve` to `./scripts/litreview prepare`).
- **When explicitly requested**:
  - Call `list_eve_collections` to verify available collections (`ESA EO Knowledge Base`, `EVE open access`, `Wiley AI Gateway`, `Wikipedia EO`).
  - Prefer `retrieve_eve_passages(query=..., collections=["ESA EO Knowledge Base", "EVE open access", "Wiley AI Gateway"], k=5)` to fetch grounded ESA/peer-reviewed passages directly without consuming LLM generation budget; optionally use `query_eve` for synthesis.
  - Record each curated citation in `litwebreview_evidence.json` with `discovered_via: "eve"`, appropriate `source_type` (`government_agency` for ESA portals/docs, `journal_article` for Wiley/peer-reviewed papers), and explicit `comparability` + `mismatch_dimensions`.

## Comparability Checklist (`LIT-01`)
Before comparing published figures to the candidate EO answer, check four alignment axes for every retrieved source:
- **Geospatial extent (`spatial_extent`)**: Does the external figure cover the exact AOI, or a larger/smaller basin, province, country, or mountain massif?
- **Temporal span (`temporal_span`)**: Does it cover the exact time window, or a multi-day cumulative maximum vs. single satellite overpass, or a different multi-year baseline?
- **Metric definition (`metric_definition`)**: Does it measure the exact same quantity and unit (e.g., surface area in km² vs. glacier mass balance in m w.e., rainfall in mm, or damaged buildings)?
- **Sensor & methodology (`sensor_methodology`)**: Does it use a comparable sensing modality and resolution (e.g., 10 m SAR vs. optical imagery, field gauges, or coarse reanalysis)?
- **Direct answer vs. context (`no_direct_answer`)**: If the source explains physics, sensor bias, or regional context without answering the specific question, mark it `contextual_only` and use it for Steps 1–7 triangulation (`LIT-05`) rather than direct numerical comparison (`LIT-03`).

## Triangulation Checklist (Comparing Against Steps 1–7)
Always explicitly compare external sources with internal validation results:
- **Step 2 (`SAN-05`)**: Do agency/news reports mention cloud cover or orbital revisit timing explaining low imagery counts?
- **Step 4 (`FRM-*`/`MTH-*`)**: Do peer-reviewed papers use the same spectral index threshold (e.g., NDSI 0.4, SAR backscatter delta dB) or warn about local confounding surfaces (debris-covered ice, urban double-bounce, water turbidity)?
- **Step 5 (`REP-*`)**: When independent GEE replication agrees or disagrees with the candidate answer, which figure aligns closer to official agency or peer-reviewed estimates?
- **Step 6 (`FAC-01`/`FAC-02`)**: Do external sources confirm whether flagged methodological weaknesses materially bias the reported number?
- **Step 7 (`SEN-*`)**: Do published values across different sensors/methods fall inside or outside the Step 7 sensitivity envelope?
