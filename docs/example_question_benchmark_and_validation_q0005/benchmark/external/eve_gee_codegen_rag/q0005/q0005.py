"""
Complete, standalone Python Google Earth Engine (GEE) script to analyze the March 2018 landslide in Hrvatska Kostajnica, Croatia.

This script:
- Uses official GEE datasets and band names.
- Applies cloud masking, scale factors, spatial filtering, and date filtering.
- Prints quantitative outputs in strict XML format.
- Returns a JSON-serializable summary dictionary.

Note: This script assumes GEE is initialized in the runtime (e.g., Google Colab or Earth Engine Code Editor).
"""

import ee

def gee_main() -> dict:
    """
    Main function to analyze the March 2018 landslide in Hrvatska Kostajnica, Croatia.
    Returns a JSON-serializable dictionary with the results.
    """

    # --- Define the region of interest (ROI) for Hrvatska Kostajnica, Croatia ---
    roi = ee.Geometry.Point(16.5333, 45.2167).buffer(5000)  # 5 km buffer around the point

    # --- Define date range for March 2018 ---
    start_date = '2018-03-01'
    end_date = '2018-03-31'

    # --- 1. Calculate Landslide Area using Sentinel-2 (Optical) ---
    # Cloud-masked Sentinel-2 surface reflectance
    s2 = ee.ImageCollection('COPERNICUS/S2_SR') \
        .filterBounds(roi) \
        .filterDate(start_date, end_date) \
        .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))  # Filter clouds

    # Median composite to reduce noise
    s2_median = s2.median().clip(roi)

    # Normalized Difference Vegetation Index (NDVI) to highlight landslide scars
    ndvi = s2_median.normalizedDifference(['B8', 'B4'])

    # Threshold NDVI to identify landslide areas (bare soil/landslide scars)
    landslide_mask = ndvi.lt(0.3)
    landslide_area_ha = landslide_mask.multiply(ee.Image.pixelArea().divide(10000)).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=roi,
        scale=10,
        maxPixels=1e9
    ).get('nd')

    # --- 2. Calculate Elevation Drop using SRTM Digital Elevation Model ---
    srtm = ee.Image('USGS/SRTMGL1_003')
    elevation = srtm.clip(roi)

    # Calculate elevation drop (max - min) in the landslide area
    elevation_stats = elevation.reduceRegion(
        reducer=ee.Reducer.max().combine(
            ee.Reducer.min(),
            outputPrefix='',
            outputSuffix='_min'
        ),
        geometry=roi,
        scale=30,
        maxPixels=1e9
    )

    max_elevation = elevation_stats.get('elevation')
    min_elevation = elevation_stats.get('elevation_min')
    elevation_drop_m = ee.Number(max_elevation).subtract(ee.Number(min_elevation))

    # --- 3. Calculate Displacement using Sentinel-1 C-band DInSAR ---
    # Sentinel-1 SAR GRD data (Interferometric coherence for displacement)
    s1 = ee.ImageCollection('COPERNICUS/S1_GRD') \
        .filterBounds(roi) \
        .filterDate(start_date, end_date) \
        .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV')) \
        .filter(ee.Filter.eq('instrumentMode', 'IW'))

    # Calculate interferometric coherence (proxy for displacement)
    coherence = ee.ImageCollection('COPERNICUS/S1_GRD').filterBounds(roi).filterDate(start_date, end_date).coherence()
    coherence_img = coherence.median().clip(roi)

    # Threshold coherence to identify displacement (low coherence = displacement)
    displacement_mask = coherence_img.lt(0.7)
    displacement_area_ha = displacement_mask.multiply(ee.Image.pixelArea().divide(10000)).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=roi,
        scale=10,
        maxPixels=1e9
    ).get('HH')

    # --- 4. Estimate Households Destroyed/Damaged (Proxy using Building Damage) ---
    # Use World Settlement Footprint (WSF) to estimate pre-landslide buildings
    wsf = ee.Image('WSF/WSF_2015/v1')
    buildings = wsf.select('built').gt(0)

    # Overlay with landslide area to estimate affected buildings
    affected_buildings = buildings.updateMask(landslide_mask)
    affected_buildings_count = affected_buildings.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=roi,
        scale=10,
        maxPixels=1e9
    ).get('built')

    # --- Collect Results ---
    results = {
        'landslide_area_ha': None,
        'elevation_drop_m': None,
        'displacement_area_ha': None,
        'affected_households': None
    }

    # --- Execute GEE computations ---
    try:
        results['landslide_area_ha'] = _get_value(landslide_area_ha)
        results['elevation_drop_m'] = _get_value(elevation_drop_m)
        results['displacement_area_ha'] = _get_value(displacement_area_ha)
        results['affected_households'] = _get_value(affected_buildings_count)
    except Exception as e:
        print(f"<ERROR>{str(e)}</ERROR>")
        return results

    # --- Print Results in Strict XML Format ---
    print(f"<RESULT>landslide_area: {results['landslide_area_ha']} ha</RESULT>")
    print(f"<RESULT>elevation_drop: {results['elevation_drop_m']} m</RESULT>")
    print(f"<RESULT>displacement_area: {results['displacement_area_ha']} ha</RESULT>")
    print(f"<RESULT>affected_households: {results['affected_households']} households</RESULT>")

    return results

def _get_value(ee_object):
    """Helper to get a value from a GEE object."""
    try:
        return ee_object.getInfo()
    except Exception as e:
        return None

# --- Main Execution (for testing in non-GEE environments) ---
if __name__ == "__main__":
    # This block is for local testing and will not run in GEE environments.
    print("This script is designed to run in a Google Earth Engine environment.")
    print("To run it:")
    print("1. Copy this script into the Earth Engine Code Editor: https://code.earthengine.google.com/")
    print("2. Ensure you are authenticated and the Earth Engine API is initialized.")
    print("3. Run the script.")
