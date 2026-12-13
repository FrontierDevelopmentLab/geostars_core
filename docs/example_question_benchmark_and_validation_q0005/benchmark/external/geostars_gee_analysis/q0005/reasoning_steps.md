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

# Multi-Sensor Google Earth Engine Methodology & Sensor Physics Summary (q0005)

## 1. Dataset Discovery & Catalog Verification over Hrvatska Kostajnica, Croatia
- **Study Area**: Hillslopes of Hrvatska Kostajnica north of the Una River (`45.220°–45.240° N, 16.520°–16.568° E`).
- **Optical Imagery**: Both `COPERNICUS/S2_SR_HARMONIZED` (Level-2A surface reflectance, 13 low-cloud scenes in May–Sept 2017 and 11 low-cloud scenes in April–Aug 2018 starting `2018-04-08`) and `COPERNICUS/S2_HARMONIZED` (Level-1C TOA reflectance, including cloud-free `<1%` April anniversary acquisitions on `2017-03-29`/`2017-04-03` and `2018-04-08`) are verified available.
- **Digital Elevation Models**: `COPERNICUS/DEM/GLO30` is deprecated in GEE and superseded by `COPERNICUS/DEM/GLO30_2024_1` (30 m WorldDEM/TanDEM-X DSM, `DEM` band), cross-checked against `USGS/SRTMGL1_003` (30 m `elevation` band). Native tile projection is explicitly preserved prior to `ee.Terrain.slope()` so `.mosaic()` does not reset scale to 1-degree EPSG:4326. Both DEMs are pre-event static elevation models; GEE does not host a post-March-2018 high-resolution UAV/LiDAR DEM for pixel-wise DEM-of-Difference, so vertical drop is quantified as crown-to-toe topographic elevation drop across the delineated landslide body.
- **C-Band SAR (`COPERNICUS/S1_GRD` vs DInSAR Phase Limitation)**: GEE archives only Ground Range Detected (`COPERNICUS/S1_GRD`) log-scaled backscatter intensity (`VV`, `VH` in dB; 75 IW scenes over Jan–May 2018) and **does not provide Single Look Complex (`SLC`) complex phase ($I/Q$) imagery**. Consequently, interferometric phase unwrapping for C-band DInSAR line-of-sight (LOS) displacement cannot be computed inside GEE. Moreover, from C-band radar physics ($\lambda \approx 5.55\text{ cm}$, $\lambda/2 \approx 2.77\text{ cm}$ per interferometric fringe), catastrophic multi-meter slope failures exceed the unambiguous phase gradient threshold over 6–12 day repeats and induce severe temporal/geometric decorrelation across the main fast-moving slide mass, restricting C-band DInSAR to mm/cm-scale marginal or precursory deformation while failing to capture multi-meter main-body displacement. In GEE, we quantify ascending and descending IW `VV` backscatter intensity change ($|\Delta\sigma^0_{\text{VV}}|$ in dB) across March 2018 as an observable radar proxy of surface disruption.
- **Building Footprints & Households**: Catalog inspection confirmed that `GOOGLE/Research/open-buildings/v3/polygons` and `GOOGLE/Research/open-buildings-temporal/v1` cover only Africa, Latin America, the Caribbean, and South/Southeast Asia (zero coverage in Europe/Croatia). Instead, we use the European Commission JRC 10 m Sentinel-2-derived settlement layers for 2018 (`JRC/GHSL/P2023A/GHS_BUILT_S_10m` residential `built_surface` where `built_surface_nres == 0`, `JRC/GHSL/P2023A/GHS_BUILT_C` residential height classes `11–15`, and `JRC/GHSL/P2023A/GHS_POP` 100 m census population) over the delineated landslide body plus a 45 m downslope toe parcel buffer (constrained at or below the headscarp elevation, since building roofs have near-zero NDVI both before and after slope movement and thus lie immediately downslope of the `dNDVI` vegetation-loss edge) to estimate affected residential structures/households (~140 m² detached residential footprint per household), while noting that 10 m gridded settlement layers cannot distinguish engineering damage states ("destroyed" vs "heavily damaged").

## 2. Analytical Pipeline Steps
1. **Anniversary Bare-Scarp Anchor**: Compare cloud-free April 2017 vs April 2018 `COPERNICUS/S2_HARMONIZED` composites (`dNDVI < -0.08`, `dRed > 0.015`, `slope >= 5°`, 15 m morphological closing) across the full town AOI to isolate the dominant March 2018 landslide scarp (`~45.2285° N, 16.5603° E`) free of spring deciduous phenology artifacts.
2. **Full Disturbed Landslide Body Delineation**: Intersect the connected components of the immediate post-event April 2018 `COPERNICUS/S2_SR_HARMONIZED` hillslope disturbance mask (`dNDVI < -0.10`, `dRed > 0.015`, `slope >= 6°`, 10 m 1-pixel morphological closing) with the anniversary scarp anchor to capture both the bare main scarp and slumped/rafted turf blocks extending down to the residential road at the toe.
3. **Topographic Relief**: Extract `DEM_max - DEM_min` across the delineated landslide polygon from `COPERNICUS/DEM/GLO30_2024_1` and `USGS/SRTMGL1_003`.
4. **Sentinel-1 C-Band Backscatter Change**: Compute mean and peak $|\Delta\sigma^0_{\text{VV}}|$ (dB) between pre-event (`2018-01-01` to `2018-03-10`) and post-event (`2018-03-16` to `2018-05-15`) ascending and descending IW `COPERNICUS/S1_GRD` stacks over the landslide polygon.
5. **Residential Household Exposure**: Sum residential built-up surface (`m^2`), count contiguous 10 m residential settlement clusters, and sum 100 m residential population within the landslide body and 45 m downslope toe parcel margin to estimate affected households.
