"""
Data fetching functions for MapToPoster using OSMnx.
"""
import osmnx as ox

def fetch_streets(point: tuple, dist: int):
    """Fetch street network graph."""
    return ox.graph_from_point(point, dist=dist, dist_type='bbox', network_type='all')

def fetch_water(point: tuple, dist: int):
    """Fetch water features."""
    tags = {
        'natural': ['water', 'wetland', 'basin'],
        'water': 'all',
        'waterway': ['riverbank', 'dock', 'canal']
    }
    try:
        return ox.features_from_point(point, tags=tags, dist=dist)
    except:
        return None

def fetch_parks(point: tuple, dist: int):
    """Fetch parks, green spaces, and institutional areas."""
    tags = {
        'leisure': ['park', 'recreation_ground', 'garden'],
        'landuse': ['grass', 'forest', 'military', 'education', 'institutional', 'cemetery'],
        'natural': ['wood', 'scrub'],
        'amenity': ['university', 'college', 'school']
    }
    try:
        return ox.features_from_point(point, tags=tags, dist=dist)
    except:
        return None

def fetch_railways(point: tuple, dist: int):
    """Fetch railway features (rail, subway, light_rail)."""
    tags = {'railway': ['rail', 'subway', 'light_rail', 'tram']}
    try:
        return ox.features_from_point(point, tags=tags, dist=dist)
    except:
        return None

def fetch_airports(point: tuple, dist: int):
    """Fetch airport features (runways, taxiways, terminals)."""
    tags = {
        'aeroway': ['runway', 'taxiway', 'apron', 'terminal', 'gate', 'hangar', 'helipad'],
        'building': ['airport', 'terminal']
    }
    try:
        return ox.features_from_point(point, tags=tags, dist=dist)
    except:
        return None

def fetch_contours(point: tuple, dist: int):
    """Fetch elevation contour lines from OSM (if available in the region)."""
    tags = {
        'contour': True,
        'natural': 'contour'
    }
    try:
        return ox.features_from_point(point, tags=tags, dist=dist)
    except:
        return None
