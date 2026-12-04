"""
Utility to load features from GeoJSON for fictional or local map datasets.
"""
import geopandas as gpd
import osmnx as ox
import networkx as nx
from shapely.geometry import box
import numpy as np

def load_from_geojson(path: str):
    """
    Loads a GeoJSON file or a directory of GeoJSON files and splits them into layers compatible with the renderer.
    """
    if not path or not os.path.exists(path):
        raise FileNotFoundError(f"GeoJSON path not found: {path}")

    # Load all GeoJSON files if path is a directory
    if os.path.isdir(path):
        files = [os.path.join(path, f) for f in os.listdir(path) if f.endswith('.geojson')]
        if not files:
            raise FileNotFoundError(f"No .geojson files found in directory: {path}")
        print(f"  v Loading Directory: {path} ({len(files)} files)")
        gdfs = []
        for f in files:
            try:
                g = gpd.read_file(f)
                if not g.empty:
                    gdfs.append(g)
            except Exception as e:
                print(f"  ! Error reading {f}: {e}")
        
        if not gdfs:
            raise ValueError(f"No valid GeoJSON data found in directory: {path}")
        
        # Merge them
        combined_df = pd.concat(gdfs, ignore_index=True)
        gdf = gpd.GeoDataFrame(combined_df, geometry='geometry')
    else:
        gdf = gpd.read_file(path)

    if gdf.empty:
        raise ValueError(f"GeoJSON dataset is empty: {path}")

    # Safety: Filter out invalid/empty geometries
    gdf = gdf[gdf.geometry.notna()]
    gdf = gdf[gdf.geometry.is_valid]
    
    # CRS Handling
    bounds = gdf.total_bounds
    is_local_coords = (abs(bounds[0]) > 180 or abs(bounds[1]) > 90)
    
    if is_local_coords:
        gdf.crs = None # Fictional Cartesian
        print(f"  v Local Coordinates Detected: Bounds={bounds}")
    elif gdf.crs is None:
        gdf.set_crs(epsg=4326, inplace=True)

    # 1. Categorize Features with robust column checks and fictional fallbacks
    def filter_layer(conditions):
        mask = np.zeros(len(gdf), dtype=bool)
        for col, vals in conditions.items():
            if col in gdf.columns:
                if vals is True:
                    mask |= gdf[col].notna()
                elif isinstance(vals, list):
                    mask |= gdf[col].isin(vals)
                else:
                    mask |= (gdf[col] == vals)
        return gdf[mask].copy()

    # Los Santos specific: sometimes 'type' is used instead of 'highway' or 'natural'
    # We add fallbacks to our filter conditions
    def filter_by_name(keywords):
        if 'name' not in gdf.columns: return gpd.GeoDataFrame(columns=gdf.columns, crs=gdf.crs)
        mask = gdf['name'].str.contains('|'.join(keywords), case=False, na=False)
        return gdf[mask].copy()

    water = filter_layer({
        'natural': ['water', 'wetland', 'basin', 'sea', 'ocean'],
        'water': True,
        'waterway': ['riverbank', 'dock', 'canal', 'river', 'stream'],
        'type': ['water', 'river', 'sea', 'Lake']
    })
    # Fallback to name-based keywords for water
    if water.empty:
        water = filter_by_name(['Ocean', 'Sea', 'Lake', 'River', 'Canal', 'Harbor', 'Strait', 'Creek', 'Bay', 'Basin'])

    parks = filter_layer({
        'leisure': ['park', 'recreation_ground', 'garden'],
        'landuse': ['grass', 'forest', 'military', 'education', 'institutional', 'cemetery', 'meadow'],
        'natural': ['wood', 'scrub', 'beach', 'sand'],
        'type': ['park', 'forest', 'beach']
    })
    # Fallback to name-based keywords for parks
    if parks.empty:
        parks = filter_by_name(['Park', 'Forest', 'Garden', 'Beach', 'Mountain', 'Hill', 'Reservoir', 'Wood', 'Golf'])

    railways = filter_layer({'railway': True, 'type': ['rail', 'train']})
    airports = filter_layer({'aeroway': True, 'type': ['airport', 'runway']})
    
    # Roads fallback: if no 'highway', check 'type' or use everything that looks like a line
    roads_gdf = filter_layer({'highway': True, 'type': ['primary', 'secondary', 'residential', 'motorway', 'street']})
    
    # If still empty for roads, and it's a fictional dataset with LineStrings, assume they are roads
    if roads_gdf.empty:
        roads_gdf = gdf[gdf.geometry.type.isin(['LineString', 'MultiLineString'])]

    print(f"  v Layers Identified: Roads={len(roads_gdf)}, Water={len(water)}, Parks={len(parks)}")

    # 2. Build Road Graph
    G = nx.MultiDiGraph()
    G.graph['crs'] = gdf.crs
    
    # Detect Coordinate System: 
    # If coordinates are outside [-180, 180], it's likely a local coordinate system (like GTA 5)
    # Most renderers expect lat/lon-ish scales for math. 
    # We also check if we need to scale down huge units.
    bounds = gdf.total_bounds
    is_local_coords = (abs(bounds[0]) > 180 or abs(bounds[1]) > 90)
    
    # For GTA 5 (Los Santos), coordinates are in the thousands (-4000 to 8000).
    # We don't necessarily NEED to scale them to WGS84, but we need to ensure 
    # the 'dist' calculation and renderer don't overflow or zoom-out too far.
    
    for idx, row in roads_gdf.iterrows():
        geom = row.geometry
        if geom is None: continue
        
        gtype = getattr(geom, 'geom_type', None) or getattr(geom, 'type', None)
        
        if gtype in ['LineString', 'MultiLineString']:
            u, v = f"node_{idx}_a", f"node_{idx}_b"
            data = row.to_dict()
            data['geometry'] = geom
            
            # Extract coords based on geometry type
            if gtype == 'LineString':
                u_coords, v_coords = geom.coords[0], geom.coords[-1]
            else: # MultiLineString
                if not list(geom.geoms): continue
                u_coords, v_coords = geom.geoms[0].coords[0], geom.geoms[-1].coords[-1]

            if not G.has_node(u):
                G.add_node(u, x=u_coords[0], y=u_coords[1])
            if not G.has_node(v):
                G.add_node(v, x=v_coords[0], y=v_coords[1])
            
            G.add_edge(u, v, **data)
    
    print(f"  v Graph Created: Nodes={G.number_of_nodes()}, Edges={G.number_of_edges()}")

    # 3. Estimate Metadata
    bounds = gdf.total_bounds
    center = ((bounds[1] + bounds[3]) / 2, (bounds[0] + bounds[2]) / 2)
    
    span_x = bounds[2] - bounds[0]
    span_y = bounds[3] - bounds[1]
    
    if is_local_coords:
        # For local coordinates, use the larger span as the primary distance
        dist = max(span_x, span_y) / 2
        print(f"  v Fictional Mode: Local Units={dist:.1f}, BBox_Span=[{span_x:.1f}, {span_y:.1f}], Center={center}")
    else:
        # For WGS84, use a rough degree-to-meter conversion
        dist = (max(span_x, span_y) / 2) * 111320
        print(f"  v Geo Mode: Estimated Dist={dist:.1f}m, Center={center}")
    
    return {
        'G': G, 'water': water, 'parks': parks,
        'railways': railways, 'airports': airports,
        'contours': None, 'center': center, 'dist': dist or 5000
    }

import math
import pandas as pd
import os
