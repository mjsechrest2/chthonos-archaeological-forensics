"""Live connectivity probe for open global archaeological & remote-sensing APIs."""
import json
import time
import urllib.request
import urllib.parse

ENDPOINTS = [
    (
        "USGS_3DEP_1m_ImageServer",
        "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer?f=json",
    ),
    (
        "USGS_3DEP_Export_Test_Ohio",
        "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?bbox=-82.435,40.045,-82.425,40.055&bboxSR=4326&size=128,128&imageSR=3857&format=tiff&pixelType=F32&f=image",
    ),
    (
        "PDOK_AHN4_NL_WCS",
        "https://service.pdok.nl/rws/ahn/wcs/v1_0?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCapabilities",
    ),
    (
        "Swisstopo_STAC_ALTI3D",
        "https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.swissalti3d/items?bbox=7.43,46.94,7.45,46.96&limit=2",
    ),
    (
        "IGN_France_WMS_ALTI",
        "https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetCapabilities",
    ),
    (
        "UK_EA_LiDAR_ArcGIS_DTM",
        "https://environment.data.gov.uk/image/rest/services/SURVEY/LIDAR_Composite_1m_DTM_2022_Elevation/ImageServer?f=json",
    ),
    (
        "UK_EA_LiDAR_WCS_v2",
        "https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m/wcs?service=WCS&request=GetCapabilities",
    ),
    (
        "Historic_England_NHLE",
        "https://services-eu1.arcgis.com/ZOdjAz3a08K420qF/arcgis/rest/services/National_Heritage_List_for_England_NHLE_v02_VIEW/FeatureServer/0?f=json",
    ),
    (
        "Planetary_Computer_STAC",
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-2-l2a",
    ),
    (
        "Planetary_Computer_S1_RTC",
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc",
    ),
    (
        "Planetary_Computer_3DEP",
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/3dep-lidar-dtm",
    ),
    (
        "Planetary_Computer_COP_DEM",
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/cop-dem-glo-30",
    ),
    (
        "Esri_World_Imagery_Tile",
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/16/24414/32589",
    ),
    (
        "OSM_Overpass",
        "https://overpass-api.de/api/status",
    ),
    (
        "Wikidata_SPARQL",
        "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote("SELECT ?item WHERE { ?item wdt:P31 wd:Q839954 } LIMIT 1"),
    ),
    (
        "NRHP_NPS_ArcGIS",
        "https://mapservices.nps.gov/arcgis/rest/services/cultural_resources/nrhp_locations/MapServer?f=json",
    ),
    (
        "Pleiades_API",
        "https://pleiades.stoa.org/places/579885/json",
    ),
    (
        "Denmark_Dataforsyningen_Check",
        "https://api.dataforsyningen.dk/",
    ),
    (
        "Spain_IGN_MDT_WCS",
        "https://servicios.idee.es/wcs-inspire/mdt?SERVICE=WCS&REQUEST=GetCapabilities",
    ),
    (
        "Poland_GUGiK_NMT_WCS",
        "https://mapy.geoportal.gov.pl/wss/service/PZGIK/NMT/GRID1/WCS/DigitalTerrainModel?SERVICE=WCS&REQUEST=GetCapabilities",
    ),
]

def probe():
    results = {}
    for name, url in ENDPOINTS:
        t0 = time.time()
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "CHTHONOS-Archaeological-Forensics/1.0 (research)"},
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read(4096)
                dt = round(time.time() - t0, 2)
                ct = resp.headers.get("Content-Type", "")
                results[name] = {
                    "ok": True,
                    "status": resp.status,
                    "content_type": ct,
                    "bytes_sample": len(data),
                    "latency_s": dt,
                    "preview": data[:120].decode("utf-8", errors="replace").replace("\n", " "),
                }
                print(f"[OK]   {name:32s} {resp.status} ({dt:4.2f}s) {ct[:40]}")
        except Exception as e:
            dt = round(time.time() - t0, 2)
            results[name] = {"ok": False, "error": str(e), "latency_s": dt}
            print(f"[FAIL] {name:32s} ({dt:4.2f}s) {str(e)[:80]}")
    with open("data/api_probe_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

if __name__ == "__main__":
    probe()
