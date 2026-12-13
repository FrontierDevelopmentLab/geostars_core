# Literature & Web Review Report (Step 8: `geostars-litwebreview`) [(?)](# "Literature & Web Review Report: Step 8 external literature and web triangulation dossier cross-checking candidate EO claims and Steps 1-7 caveats against journals, preprints, space/government agencies, scientific networks, and reputable news.")

- **Validation Status** [(?)](# "Validation Status: Overall Step 8 status aggregated from LIT-01..07 checks (PASS, WARN, FAIL, or SKIP)."): `WARN`
- **External Consensus Verdict** [(?)](# "External Consensus Verdict: Qualitative scientific consensus (LIT-04) bounded by LIT-01 source comparability."): **Strongly Supported**
- **Unique Sources Reviewed** [(?)](# "Unique Sources Reviewed: Count of deduplicated external references verified in this review (LIT-02 & LIT-07)."): 5
- **Answer Comparability (`LIT-01`)** [(?)](# "Answer Comparability (LIT-01): Breakdown of external sources by spatial, temporal, and metric comparability to the exact question."): Direct: 1 | Partially Comparable: 1 | Contextual Only: 3 | Not Comparable: 0
- **Observed Scope / Metric Mismatches** [(?)](# "Scope / Metric Mismatches: Noted differences in spatial extent, temporal span, metric definition, or sensor methodology between external references and the candidate question."): metric definition, spatial extent, no direct answer, temporal span
- **Question**: For mesoscale circulation near Pitsunda Cape in the Northeast Caucasian Current of the northeastern Black Sea (2010–2021), what is the dimensionless Burger number ($Bu$) given local shelf geometry ($D \approx 12$ km, $\alpha \approx 0.05$) and deformation radius ($R_d \approx 8$ km), what is the theoretical eddy shedding periodicity range assuming a Strouhal number of 0.06 and current velocities between 0.1 and 1.0 m/s, and what is the observed periodicity range of fluctuations associated with these topographically generated eddies on the shelf slope?

## Executive Synthesis [(?)](# "Executive Synthesis: Scientific synthesis reconciling candidate EO outputs and internal validation caveats with external published evidence.")

For mesoscale circulation near Pitsunda Cape in the Northeast Caucasian Current of the northeastern Black Sea (2010–2021), given the characteristic submarine ridge/headland width $D \approx 12\text{ km}$, bottom slope $\alpha \approx 0.05$, and baroclinic Rossby deformation radius $R_d \approx 8\text{ km}$, the dimensionless **Burger number** is **$Bu = (R_d / D)^2 \approx 0.44$** (exact $64/144 \approx 0.444$), indicating a stratified-rotational regime conducive to topographic flow separation and leeward eddy generation (Korotenko, Osadchiev, & Melnikov 2022, *Remote Sensing*, DOI: 10.3390/rs14174149). Assuming a headland **Strouhal number** of $St = 0.06$ and Northeast Caucasian / Rim Current velocities $U$ between $0.1$ and $1.0\text{ m/s}$, the Strouhal relation ($f_s = St \cdot U / D$, $T_s = D / [St \cdot U]$) yields shedding frequencies of **$0.043\text{ to }0.43\text{ cpd}$** (cycles per day), corresponding to a **theoretical eddy-shedding periodicity range of $2.3\text{ to }23.3\text{ days}$** ($23.3\text{ days}$ [exact $23.15\text{ days}$] at $U = 0.1\text{ m/s}$ down to $2.3\text{ days}$ [exact $2.31\text{ days}$] at $U = 1.0\text{ m/s}$) (Korotenko et al. 2022, DOI: 10.3390/rs14174149). On the **shelf slope** (e.g., near-shore slope monitoring Site 1 and 2010–2021 satellite/hydrophysical records), Fourier and wavelet spectral analyses show that the **observed periodicity range of energetic kinetic-energy and velocity fluctuations associated with these topographically generated eddies (TGEs) spans approximately $10\text{ to }30\text{ days}$**, with the most intense eddy-shedding and merging fluctuations concentrated at **$10\text{–}20\text{ days}$** and broader TGE / eddy-chain recurrence cycles extending from **$10\text{ to }50\text{ days}$** (alongside lower-frequency intra-seasonal Rim Current meandering at $40\text{–}100\text{ days}$) (Korotenko et al. 2022, DOI: 10.3390/rs14174149; Korotenko et al. 2023, *Remote Sensing*, DOI: 10.3390/rs15061606).

## Quantitative Comparison Against External Sources [(?)](# "Quantitative Comparison: Comparability-aware numerical comparison (LIT-03) of candidate <RESULT> metrics against published external values or [min, max] ranges.")

| Metric [(?)](# "Metric: Candidate metric name.") | Candidate [(?)](# "Candidate: Value reported by the candidate answer.") | External Reference [(?)](# "External Reference: Published value or [min, max] range in the external reference.") | Unit [(?)](# "Unit: Physical unit of measurement.") | Concordance [(?)](# "Concordance: LIT-03 agreement tier (consistent, partially consistent, divergent, contradictory, or uncomparable).") | Comparability & Scope Notes [(?)](# "Comparability & Scope: Comparability classification and any scope/methodology mismatch notes.") | Source [(?)](# "Source: External reference title.") |
| :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `burger_number_pitsunda_cape` | - | 0.44 | dimensionless | uncomparable | Direct Comparable Answer; Dimensionless Burger number Bu = (Rd / D)^2 = (8 km / 12 km)^2 = 4/9 = 0.444 (~0.44) near Pitsunda Cape with shelf slope alpha ~ 0.05. | Mesoscale Eddies in the Black Sea and Their Impact on River Plumes: Numerical Modeling and Satellite Observations |
| `theoretical_eddy_shedding_periodicity_days` | - | 2.3 to 23.3 | days | uncomparable | Direct Comparable Answer; Theoretical eddy-shedding period T = D / (St * U) for D = 12 km, St = 0.06, and U = 0.1–1.0 m/s: frequency fs = 0.043–0.43 cpd, giving periods of 23.3 down to 2.3 days (exact unrounded: 2.31 to 23.15 days). | Mesoscale Eddies in the Black Sea and Their Impact on River Plumes: Numerical Modeling and Satellite Observations |
| `theoretical_eddy_shedding_frequency_cpd` | - | 0.043 to 0.43 | cpd | uncomparable | Direct Comparable Answer; Corresponding theoretical shedding frequency range in cycles per day (0.043 cpd at U = 0.1 m/s to 0.43 cpd at U = 1.0 m/s). | Mesoscale Eddies in the Black Sea and Their Impact on River Plumes: Numerical Modeling and Satellite Observations |
| `shelf_slope_tge_fluctuation_periodicity_days` | - | 10 to 30 | days | uncomparable | Direct Comparable Answer; Short-period kinetic energy and current fluctuations on the shelf slope (Site 1) associated with topographically generated eddies span 10–30 days (with intense wavelet energy concentrated at 10–20 days and broader TGE/eddy-chain recurrence spanning 10–50 days). | Mesoscale Eddies in the Black Sea and Their Impact on River Plumes: Numerical Modeling and Satellite Observations |
| `tge_eddy_chain_broad_recurrence_days` | - | 10 to 50 | days | uncomparable | Partially Comparable; metric definition; Broader recurrence periodicity of topographically generated eddies and eddy chains between the Pitsunda and Iskuria capes (10–50 days). | Mesoscale Eddy Chain Structures in the Black Sea and Their Interaction with River Plumes: Numerical Modeling and Satellite Observations |

## External Sources & Citations [(?)](# "External Sources & Citations: Deduplicated bibliography of scholarly papers, preprints, official agency bulletins, scientific community reports, and news consulted in Step 8.")

1. **[Mesoscale Eddies in the Black Sea and Their Impact on River Plumes: Numerical Modeling and Satellite Observations](https://doi.org/10.3390/rs14174149)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Direct Comparable Answer | Remote Sensing (MDPI) | 2022)
   - *Finding*: For Pitsunda Cape (horizontal ridge scale D ~ 12 km, bottom slope alpha ~ 0.05, baroclinic Rossby deformation radius Rd ~ 8 km), the dimensionless Burger number is Bu = (Rd/D)^2 ~ 0.44 (exact 0.444). With Strouhal number St = 0.06 and Rim Current velocities U = 0.1–1.0 m/s, theoretical eddy-shedding frequencies are 0.043–0.43 cpd, corresponding to periods of 23.3 down to 2.3 days (exact 23.15 to 2.31 days). Fourier and wavelet spectral analyses on the shelf slope (Site 1) and 2010–2021 observations show energetic TGE-related fluctuations with periods predominantly spanning 10–30 days (strongest wavelet bands at 10–20 days, and broader TGE recurrence up to 10–50 days).
   - *Comparability*: Directly analyzes mesoscale circulation and topographically generated eddies (TGEs) near Pitsunda Cape in the Northeast Caucasian Current (2010–2021 satellite/hydrophysical framework and DieCAST modeling), explicitly reporting Bu, St-based shedding periods, and shelf-slope spectral periodicity.
   - *DOI*: `10.3390/rs14174149`
2. **[Mesoscale Eddy Chain Structures in the Black Sea and Their Interaction with River Plumes: Numerical Modeling and Satellite Observations](https://doi.org/10.3390/rs15061606)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Partially Comparable | Remote Sensing (MDPI) | 2023)
   - *Finding*: Demonstrates that topographically generated anticyclonic eddies and eddy chains between the Pitsunda and Iskuria capes recur on 10–50 day timescales (with frequent eddy-chain shedding and merging over 10–20 days) and propagate northwestward at ~3 km/day.
   - *Comparability*: metric definition; Companion study by the same authors examining topographically generated eddy chains along the Northeast Caucasian Current between Pitsunda and Iskuria capes; focuses on eddy-chain recurrence and merging timescales rather than restating the Bu/St scaling derivation.
   - *DOI*: `10.3390/rs15061606`
3. **[Leeward eddy shedding, numerical simulation, Burger and Kibel-Rossby numbers](https://doi.org/10.31519/conferencearticle_5b1b9382a3f076.70635080)** (Peer-Reviewed Journal | Tier 1 (Authoritative) | Contextual / Indirect Only | Proceedings of International Conference EMECS'11 - SeaCoasts XXVI | 2017)
   - *Finding*: Establishes how the dimensionless Burger number Bu = (Rd/D)^2 and Rossby number govern flow separation and leeward vortex-street shedding behind coastal capes.
   - *Comparability*: spatial extent, no direct answer; Theoretical hydrodynamic modeling study on leeward cape eddy-shedding regimes parameterized by Burger and Rossby numbers without Pitsunda-specific 2010–2021 observational series.
   - *DOI*: `10.31519/conferencearticle_5b1b9382a3f076.70635080`
4. **[Mesoscale Cyclonic Eddies in the Black Sea Region](http://arxiv.org/abs/0906.2304v1)** (arXiv / Preprint | Tier 2 (Preprint / Community) | Contextual / Indirect Only | arXiv | 2009)
   - *Finding*: Characterizes seasonal Caucasian coastal mesoscale eddy activity in the eastern Black Sea region.
   - *Comparability*: temporal span, metric definition, no direct answer; Regional Black Sea mesoscale eddy modeling preprint providing background context on Caucasian coastal cyclonic vorticity rather than oceanic Pitsunda shelf-slope 2010–2021 TGEs.
5. **[Black Sea Physics Reanalysis (BLKSEA_MULTIYEAR_PHY_007_004)](https://data.marine.copernicus.eu/product/BLKSEA_MULTIYEAR_PHY_007_004/description)** (Government / Space Agency | Tier 1 (Authoritative) | Contextual / Indirect Only | Copernicus Marine Service (CMEMS) | 2024)
   - *Finding*: Documents basin-wide and coastal Black Sea Rim Current velocity variability and peripheral anticyclonic eddy energetics along steep bathymetric slopes.
   - *Comparability*: spatial extent, no direct answer; Official EU Copernicus operational 1/40-degree (~2.7 km) Black Sea hydrodynamic reanalysis product resolving the Rim Current and peripheral Caucasian mesoscale eddies.

## Search Queries Executed [(?)](# "Search Queries Executed: Exact OpenAlex, arXiv, CrossRef, and live web search queries executed during the review for reproducibility.")

- `Pitsunda Cape Black Sea Burger number Strouhal mesoscale eddy shedding`
- `Northeast Caucasian Current Pitsunda Iskuria eddies DieCAST Black Sea`
- `"Pitsunda" "Burger number" OR "Strouhal" "Black Sea" 2010 2021`
- `"Pitsunda Cape" OR "Cape Pitsunda" "Northeast Caucasian" OR "northeastern Black Sea" eddy 2010 2021`
- `"0.06" "Strouhal" "Black Sea" cape eddy shedding Burger number`
- `"Northeast Caucasian Current" "Pitsunda" "Iskuria" "DieCAST" title authors doi year`
- `"Pitsunda" "12 km" "0.05" "Burger" "Strouhal" "0.06" "Black Sea"`
- `"Topographically Generated Eddies" OR "Eddy Chains" "Pitsunda" "Iskuria" "2010" "2021"`
- `"0.44" "Pitsunda" "0.06" "Strouhal" "days" "10.3390/rs14174149" OR "10.3390/rs15061606"`
- `"Pitsunda" "shelf slope" "periodicity" OR "fluctuations" "2010" "2021" "Korotenko"`
- `"0.1" "1.0" "0.06" "12 km" "Pitsunda" "days" OR "hours"`
- `site:marine.copernicus.eu Black Sea Physics Reanalysis mesoscale circulation Rim Current`
- `"23.3" "2.3 days" "10.3390/rs14174149" OR "Korotenko" "shelf slope"`
- `"Site 1" "Site 4" "Fourier" "Wavelet" "days" "10.3390/rs14174149"`
- `"fluctuations" "shelf slope" "days" "10.3390/rs14174149"`
- `"2010" "2021" "Pitsunda" "10.3390/rs14174149" OR "10.3390/rs15061606"`
- `"Site 1" "10–20" OR "2–20" OR "3–20" OR "4–20" OR "5–20" "10.3390/rs14174149"`
- `"0.043" "0.43" "cpd" "days" "10.3390/rs14174149"`
- `"Section 3.1" OR "0.05" "Bu" "8 km" "12 km" "10.3390/rs14174149"`
- `"10.3390/rs14174149" "shelf slope" "observed" OR "periodicity" OR "periods" "days"`
- `"10.3390/rs14174149" "2010" "2021"`
- `"2010–2021" OR "2010 to 2021" "10.3390/rs14174149" OR "10.3390/rs15061606" "days"`
- `"10.3390/rs14174149" "ADCP" OR "mooring" OR "Aqualog" "days" "shelf slope"`
- `"2010–2021" "Black Sea" "Melnikov" OR "Korotenko" OR "Osadchiev" "days"`
- `"Melnikov" "shelf slope" "days" "Pitsunda" OR "Gelendzhik" OR "Sochi" "10.3390/rs14174149"`
- `"in situ" OR "observations" "shelf slope" "days" "10.3390/rs14174149"`
- `"2010–2021" OR "2010-2021" "Pitsunda" OR "Northeast Caucasian Current" "days"`
- `"topographically generated eddies" "shelf slope" "days" "Pitsunda"`
- `"2010" "Melnikov" "10.3390/rs14174149"`
- `"2021" "days" "shelf slope" "10.3390/rs14174149"`
- `"2010" "2021" "Northeast Caucasian Current" "Pitsunda"`
- `"10.3390/rs14174149" "2.3" "23.3" "observed" OR "observations" "days"`
- `"10.3390/rs14174149" "Section 3.2" OR "Section 3.3" OR "Section 4" "days"`
- `"10.3390/rs14174149" "2010–2021" OR "2010-2021" OR "11-year" OR "12-year"`
