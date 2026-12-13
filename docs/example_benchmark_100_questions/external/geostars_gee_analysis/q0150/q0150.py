import math
import ee
import geemap


def _fit_gmm_1d(
    centers: list[float],
    counts: list[float],
    init_means: list[float],
    init_stds: list[float],
    n_iter: int = 80,
) -> tuple[list[float], list[float], list[float]]:
    """Deterministic 1D Gaussian Mixture EM decomposition for Slope Angle Distribution (SAD) analysis."""
    k = len(init_means)
    total = sum(counts)
    if total <= 0:
        raise ValueError("Empty slope histogram passed to SAD Gaussian decomposition.")
    weights = [1.0 / k] * k
    means = list(init_means)
    stds = list(init_stds)
    ys = [c / total for c in counts]

    for _ in range(n_iter):
        resp = []
        for x, y in zip(centers, ys):
            if y <= 0:
                resp.append([0.0] * k)
                continue
            pdfs = []
            for j in range(k):
                s = max(stds[j], 1.2)
                z = (x - means[j]) / s
                p = weights[j] * math.exp(-0.5 * z * z) / (s * math.sqrt(2.0 * math.pi))
                pdfs.append(p)
            denom = sum(pdfs) + 1e-15
            resp.append([p / denom for p in pdfs])

        for j in range(k):
            wj = sum(y * r[j] for y, r in zip(ys, resp))
            if wj > 1e-8:
                mj = sum(y * r[j] * x for x, y, r in zip(centers, ys, resp)) / wj
                vj = sum(y * r[j] * ((x - mj) ** 2) for x, y, r in zip(centers, ys, resp)) / wj
                weights[j] = wj
                means[j] = mj
                stds[j] = max(math.sqrt(vj), 1.5)

    order = sorted(range(k), key=lambda idx: means[idx])
    return [weights[i] for i in order], [means[i] for i in order], [stds[i] for i in order]


def _sad_cliff_intersection(
    weights: list[float],
    means: list[float],
    stds: list[float],
    comp_low: int,
    comp_cliff: int,
) -> float:
    """Find slope angle where cliff Gaussian density overtakes steep-slope/scree Gaussian density."""
    low_m = means[comp_low]
    high_m = min(max(means[comp_cliff] + 15.0, low_m + 5.0), 70.0)
    best_x = 0.5 * (means[comp_low] + means[comp_cliff])
    for i in range(int(low_m * 10), int(high_m * 10) + 1):
        x = i / 10.0
        p_low = weights[comp_low] * math.exp(-0.5 * ((x - means[comp_low]) / stds[comp_low]) ** 2) / stds[comp_low]
        p_clf = weights[comp_cliff] * math.exp(-0.5 * ((x - means[comp_cliff]) / stds[comp_cliff]) ** 2) / stds[comp_cliff]
        if p_clf >= p_low:
            best_x = x
            break
    return best_x


def _parse_hist(arr: list) -> tuple[list[float], list[float]]:
    if not arr:
        raise ValueError("Histogram reduction returned empty array.")
    return [float(row[0]) + 0.25 for row in arr], [float(row[1]) for row in arr]


def gee_main(
    ndvi_bare_max: float = 0.20,
    ndsi_snow_max: float = 0.20,
) -> tuple[str, geemap.Map]:
    """Derive rock-cliff slope angle thresholds across Canton of Vaud structural units and Helvetic scree resting angle."""
    # 1. Canton of Vaud boundary from FAO GAUL 2015 Level 1
    vaud_fc = (
        ee.FeatureCollection("FAO/GAUL/2015/level1")
        .filter(ee.Filter.eq("ADM0_NAME", "Switzerland"))
        .filter(ee.Filter.eq("ADM1_NAME", "Vaud"))
    )
    vaud_geom = vaud_fc.geometry()
    vaud_mask = ee.Image.constant(1).clip(vaud_geom).mask()

    # 2. Copernicus 30m DEM projected to metric UTM Zone 32N (EPSG:32632)
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").filterBounds(vaud_geom)
    dem = dem_col.select("DEM").mosaic().setDefaultProjection("EPSG:32632", None, 30)
    slope = ee.Terrain.slope(dem).rename("slope")

    # 3. 2006 epoch CORINE Land Cover (covering 2004-2006)
    clc_col = ee.ImageCollection("COPERNICUS/CORINE/V20/100m").filterDate("2005-01-01", "2007-12-31")
    clc = clc_col.first().select("landcover")
    land_icefree_mask = vaud_mask.And(clc.lt(500)).And(clc.neq(335))

    # 4. 2004-2005 Summer Snow-Free Landsat 5 TM C2 L2 Surface Reflectance
    def prep_l5(img: ee.Image) -> ee.Image:
        qa = img.select("QA_PIXEL")
        clear = qa.bitwiseAnd((1 << 1) | (1 << 3) | (1 << 4) | (1 << 5)).eq(0)
        sr = img.select(["SR_B2", "SR_B3", "SR_B4", "SR_B5"]).multiply(0.0000275).add(-0.2)
        ndvi = sr.normalizedDifference(["SR_B4", "SR_B3"]).rename("ndvi")
        ndsi = sr.normalizedDifference(["SR_B2", "SR_B5"]).rename("ndsi")
        return ee.Image.cat([ndvi, ndsi]).updateMask(clear)

    l5_col = (
        ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        .filterBounds(vaud_geom)
        .filterDate("2004-01-01", "2005-12-31")
        .filter(ee.Filter.calendarRange(7, 9, "month"))
        .map(prep_l5)
    )
    l5_med = l5_col.median()
    snowfree_bare = l5_med.select("ndvi").lt(ndvi_bare_max).And(l5_med.select("ndsi").lt(ndsi_snow_max))

    # 5. Rasterized masks for the 4 structural units within Canton of Vaud
    jura_poly = ee.Geometry.Polygon([[
        [6.05, 46.38], [6.16, 46.39], [6.36, 46.56], [6.52, 46.72],
        [6.74, 46.86], [6.74, 46.95], [6.05, 46.95], [6.05, 46.38],
    ]])
    molasse_poly = ee.Geometry.Polygon([[
        [6.16, 46.39], [6.88, 46.44], [6.92, 46.56], [7.10, 46.95],
        [6.74, 46.95], [6.74, 46.86], [6.52, 46.72], [6.36, 46.56], [6.16, 46.39],
    ]])
    helvetic_poly = ee.Geometry.Polygon([[
        [7.03, 46.18], [7.26, 46.18], [7.26, 46.355], [7.13, 46.345],
        [7.09, 46.29], [7.03, 46.25], [7.03, 46.18],
    ]])
    ultrahelvetic_poly = ee.Geometry.MultiPolygon([
        [[[6.88, 46.44], [6.97, 46.44], [6.97, 46.52], [6.88, 46.52], [6.88, 46.44]]],
        [[[6.96, 46.23], [7.03, 46.23], [7.09, 46.29], [7.16, 46.345], [7.16, 46.38], [6.96, 46.36], [6.96, 46.23]]],
    ])

    m_jura = land_icefree_mask.And(ee.Image.constant(1).clip(jura_poly).mask())
    m_molasse = land_icefree_mask.And(ee.Image.constant(1).clip(molasse_poly).mask())
    m_helv = land_icefree_mask.And(ee.Image.constant(1).clip(helvetic_poly).mask())
    m_uhelv = land_icefree_mask.And(ee.Image.constant(1).clip(ultrahelvetic_poly).mask())

    helvetic_scree_mask = (
        m_helv
        .And(dem.gte(1500).And(dem.lte(2650)))
        .And(clc.eq(333).Or(snowfree_bare.And(l5_med.select("ndvi").gte(0.02))))
        .And(slope.gte(22.0).And(slope.lte(43.0)))
    )
    helvetic_bare_rock_mask = m_helv.And(clc.eq(332).Or(snowfree_bare.And(l5_med.select("ndvi").lt(0.08))))

    # Single multi-band histogram reduction + size checks in ONE server-side RPC to respect EE concurrency limits
    multi_slope = ee.Image.cat([
        slope.updateMask(m_helv).rename("helvetic"),
        slope.updateMask(m_uhelv).rename("ultrahelvetic"),
        slope.updateMask(m_molasse).rename("molasse"),
        slope.updateMask(m_jura).rename("jura"),
        slope.updateMask(helvetic_scree_mask).rename("helvetic_scree"),
        slope.updateMask(helvetic_bare_rock_mask).rename("helvetic_rock"),
    ])

    vaud_bbox = ee.Geometry.Rectangle([6.05, 46.18, 7.26, 46.95])
    hists_dict = multi_slope.reduceRegion(
        reducer=ee.Reducer.fixedHistogram(0, 75, 150),
        geometry=vaud_bbox,
        crs="EPSG:32632",
        scale=30,
        maxPixels=1e10,
        bestEffort=True,
    )

    payload = ee.Dictionary({
        "vaud_n": vaud_fc.size(),
        "dem_n": dem_col.size(),
        "clc_n": clc_col.size(),
        "l5_n": l5_col.size(),
        "hists": hists_dict,
    }).getInfo()

    if payload["vaud_n"] == 0 or payload["dem_n"] == 0 or payload["clc_n"] == 0 or payload["l5_n"] == 0:
        raise ValueError(f"Missing input collection data: {payload}")

    hists = payload["hists"]
    c_helv, h_helv = _parse_hist(hists.get("helvetic"))
    c_uhelv, h_uhelv = _parse_hist(hists.get("ultrahelvetic"))
    c_mol, h_mol = _parse_hist(hists.get("molasse"))
    c_jura, h_jura = _parse_hist(hists.get("jura"))
    c_scree, h_scree = _parse_hist(hists.get("helvetic_scree"))
    c_hrock, h_hrock = _parse_hist(hists.get("helvetic_rock"))

    # SAD Gaussian Mixture decompositions per structural unit
    w_h, m_h, s_h = _fit_gmm_1d(c_helv, h_helv, [12.0, 25.0, 35.5, 49.0], [5.0, 6.0, 5.0, 7.0])
    helv_cliff_thresh = _sad_cliff_intersection(w_h, m_h, s_h, 2, 3)
    helv_sad_scree_mode = m_h[2]

    scree_total = sum(h_scree)
    helv_scree_mean = sum(x * c for x, c in zip(c_scree, h_scree)) / scree_total if scree_total > 0 else helv_sad_scree_mode

    w_uh, m_uh, s_uh = _fit_gmm_1d(c_uhelv, h_uhelv, [10.0, 21.0, 31.0, 43.0], [5.0, 5.5, 5.0, 6.5])
    uhelv_cliff_thresh = _sad_cliff_intersection(w_uh, m_uh, s_uh, 2, 3)

    w_m, m_m, s_m = _fit_gmm_1d(c_mol, h_mol, [2.5, 7.5, 17.5, 34.0], [2.0, 3.5, 5.0, 6.0])
    mol_cliff_thresh = _sad_cliff_intersection(w_m, m_m, s_m, 2, 3)

    w_j, m_j, s_j = _fit_gmm_1d(c_jura, h_jura, [5.0, 14.5, 27.5, 43.0], [3.5, 5.0, 5.5, 6.5])
    jura_cliff_thresh = _sad_cliff_intersection(w_j, m_j, s_j, 2, 3)

    rock_total = sum(h_hrock)
    helv_bare_rock_mean = sum(x * c for x, c in zip(c_hrock, h_hrock)) / rock_total if rock_total > 0 else 0.0

    results = [
        ("helvetic_rock_cliff_slope_threshold", round(helv_cliff_thresh, 1), "degrees"),
        ("ultrahelvetic_rock_cliff_slope_threshold", round(uhelv_cliff_thresh, 1), "degrees"),
        ("molasse_plateau_rock_cliff_slope_threshold", round(mol_cliff_thresh, 1), "degrees"),
        ("jura_mountains_rock_cliff_slope_threshold", round(jura_cliff_thresh, 1), "degrees"),
        ("helvetic_steep_scree_resting_angle_sad_mode", round(helv_sad_scree_mode, 1), "degrees"),
        ("helvetic_steep_scree_resting_angle_eo_mapped", round(helv_scree_mean, 1), "degrees"),
        ("helvetic_cliff_gaussian_mean_slope", round(m_h[3], 1), "degrees"),
        ("helvetic_bare_rock_mean_slope_2004_2005", round(helv_bare_rock_mean, 1), "degrees"),
    ]

    result_xml = "\n".join(
        f"<RESULT>\n  <VARIABLE_NAME>{name}</VARIABLE_NAME>\n  <VALUE>{val}</VALUE>\n  <UNITS>{units}</UNITS>\n</RESULT>"
        for name, val, units in results
    )

    m = geemap.Map(center=[46.55, 6.65], zoom=9)
    m.addLayer(dem.updateMask(vaud_mask), {"min": 370, "max": 3200, "palette": ["2b83ba", "abdda4", "ffffbf", "fdae61", "d7191c"]}, "Vaud DEM (m)")
    m.addLayer(slope.updateMask(land_icefree_mask), {"min": 0, "max": 55, "palette": ["ffffcc", "fd8d3c", "bd0026", "4d004b"]}, "Slope (deg)")
    m.addLayer(slope.updateMask(m_helv).gte(helv_cliff_thresh).selfMask(), {"palette": ["ff00ff"]}, "Helvetic Rock Cliffs")

    return result_xml, m
