"""
Map rendering and poster creation logic for MapToPoster.
"""
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.font_manager import FontProperties
from shapely.geometry import box
import osmnx as ox
import os

from config import PRINT_SIZES

def create_gradient_fade(ax, color: str, location: str = 'bottom', zorder: int = 10, theme: dict = None) -> None:
    """
    Creates a fade effect at the top or bottom of the map.
    Size can be controlled via theme: 'fade_size_bottom' and 'fade_size_top'.
    """
    vals = np.linspace(0, 1, 256).reshape(-1, 1)
    gradient = np.hstack((vals, vals))
    
    rgb = mcolors.to_rgb(color)
    my_colors = np.zeros((256, 4))
    my_colors[:, 0], my_colors[:, 1], my_colors[:, 2] = rgb
    
    if location == 'bottom':
        my_colors[:, 3] = np.linspace(1, 0, 256)
        fade_size = theme.get('fade_size_bottom', 0.12) if theme else 0.12
        extent_y_start = 0
        extent_y_end = fade_size
    else:
        my_colors[:, 3] = np.linspace(0, 1, 256)
        fade_size = theme.get('fade_size_top', 0.08) if theme else 0.08
        extent_y_start = 1.0 - fade_size
        extent_y_end = 1.0

    custom_cmap = mcolors.ListedColormap(my_colors)
    
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    y_range = ylim[1] - ylim[0]
    
    y_bottom = ylim[0] + y_range * extent_y_start
    y_top = ylim[0] + y_range * extent_y_end
    
    ax.imshow(gradient, extent=[xlim[0], xlim[1], y_bottom, y_top], 
              aspect='auto', cmap=custom_cmap, zorder=zorder, origin='lower')

def get_edge_styles(G, theme: dict) -> None:
    """
    Assigns colors and widths to edges based on road type hierarchy directly on the graph.
    Supports theme-level multiplier and hierarchy overrides.
    """
    # Base hierarchy
    ROAD_STYLES = {
        'motorway':       {'width': 2.5, 'color_key': 'road_motorway'},
        'motorway_link':  {'width': 1.8, 'color_key': 'road_motorway'},
        'trunk':          {'width': 2.0, 'color_key': 'road_primary'},
        'trunk_link':     {'width': 1.5, 'color_key': 'road_primary'},
        'primary':        {'width': 1.8, 'color_key': 'road_primary'},
        'primary_link':   {'width': 1.3, 'color_key': 'road_primary'},
        'secondary':      {'width': 1.4, 'color_key': 'road_secondary'},
        'secondary_link': {'width': 1.0, 'color_key': 'road_secondary'},
        'tertiary':       {'width': 1.0, 'color_key': 'road_tertiary'},
        'tertiary_link':  {'width': 0.8, 'color_key': 'road_tertiary'},
        'residential':    {'width': 0.7, 'color_key': 'road_residential'},
        'living_street':  {'width': 0.7, 'color_key': 'road_residential'},
        'pedestrian':     {'width': 0.5, 'color_key': 'road_residential'},
        'footway':        {'width': 0.4, 'color_key': 'road_residential'},
        'path':           {'width': 0.4, 'color_key': 'road_residential'},
        'unclassified':   {'width': 0.6, 'color_key': 'road_residential'},
    }
    DEFAULT_STYLE = {'width': 0.6, 'color_key': 'road_default'}
    
    # Theme can provide a multiplier (primary way to adjust density)
    multiplier = theme.get('linewidth_multiplier', 1.0)
    
    # Theme can also provide a full hierarchy override (advanced)
    overrides = theme.get('linewidth_hierarchy', {})
    
    if G is None:
        return
        
    for u, v, k, data in G.edges(keys=True, data=True):
        highway = data.get('highway', 'unclassified')
        if isinstance(highway, list):
            highway = highway[0] if highway else 'unclassified'
        
        style = ROAD_STYLES.get(highway, DEFAULT_STYLE)
        
        # Calculate width: theme_override OR (base_width * multiplier)
        base_width = style.get('width', 0.6)
        final_width = overrides.get(highway, base_width * multiplier)
        
        data['color'] = theme.get(style['color_key'], theme['road_default'])
        data['linewidth'] = final_width

def create_poster(
    city: str, 
    country: str, 
    point: tuple, 
    dist: int, 
    output_file: str, 
    theme: dict, 
    fonts: dict = None, 
    size: str = '12x16', 
    dpi: int = 300, 
    layout: str = 'overlay', 
    bleed: float = 0,
    margin: float = 0.5,
    attribution: bool = False,
    show_markers: bool = False,
    G=None, water=None, parks=None, railways=None, airports=None, contours=None
) -> None:
    """
    Generate a map poster for the specified city.
    """
    if size in PRINT_SIZES:
        fig_width, fig_height = PRINT_SIZES[size]
    else:
        fig_width, fig_height = PRINT_SIZES['12x16']
    
    fig_width_with_bleed = fig_width + (2 * bleed)
    fig_height_with_bleed = fig_height + (2 * bleed)
    
    footer_ratio = 0.18 if layout == 'footer' else 0
    total_height = fig_height_with_bleed * (1 + footer_ratio) if layout == 'footer' else fig_height_with_bleed
    
    # Data fetch check
    if G is None and (not any([water, parks, railways, airports, contours])):
        print("  ! Error: No map data provided to create_poster and fetching is disabled in renderer.")
        return
    
    print("Rendering map...")
    fig, ax = plt.subplots(figsize=(fig_width_with_bleed, total_height), facecolor=theme['bg'])
    
    # Calculate margins in relative figure units
    # Total figure size (inches)
    fig_w = fig_width_with_bleed
    fig_h = total_height
    
    # Margins and bleed in inches
    # Bleed is added outside the trim. Trim is (fig_width, fig_height).
    # Margin is inside the trim.
    
    left_margin_rel = (bleed + margin) / fig_width_with_bleed
    right_margin_rel = (bleed + margin) / fig_width_with_bleed
    bottom_margin_rel = (bleed + margin) / total_height
    top_margin_rel = (bleed + margin) / total_height

    # Footers need extra space at the bottom (relative to the axis container)
    if layout == 'footer':
        footer_h_rel = footer_ratio / (1 + footer_ratio)
        # Adjust map area to be above the footer but still respect margins
        map_bottom = footer_h_rel + bottom_margin_rel
        map_top = 1.0 - top_margin_rel
        map_height = map_top - map_bottom
    else:
        map_bottom = bottom_margin_rel
        map_top = 1.0 - top_margin_rel
        map_height = map_top - map_bottom

    map_left = left_margin_rel
    map_width = 1.0 - left_margin_rel - right_margin_rel
    
    ax.set_position([map_left, map_bottom, map_width, map_height])
    ax.set_facecolor(theme['bg'])
        
    # Calculate axes aspect ratio (inches)
    # total_height includes footer if present
    ax_w_in = map_width * fig_width_with_bleed
    ax_h_in = map_height * total_height
    ax_aspect = ax_h_in / ax_w_in
    
    # Detect if we're using local/fictional coordinates (e.g. GTA 5, Cities Skylines)
    # If points are clearly outside the WGS84 range, we treat dist as the literal span.
    is_local = (abs(point[0]) > 90 or abs(point[1]) > 180)
    
    if is_local:
        print(f"  v Local Coordinate Mode Detected: Bypass degree conversion.")
        lat_deg = dist * 1.05 # Add small buffer
        lon_deg = (dist * 1.05) / ax_aspect if ax_aspect > 0 else dist * 1.05
    else:
        # Calculate geographic bounds (approximate meters to degrees for OSM/WGS84)
        context_dist = dist * 1.1
        lat_deg_base = context_dist / 111320
        # Protect against division by zero/near-zero at poles for local coords that look like lat/lon
        cos_lat = np.cos(np.radians(point[0]))
        if abs(cos_lat) < 0.001: cos_lat = 0.001
        lon_deg_base = context_dist / (111320 * cos_lat)
        
        # Adjust lon/lat degrees based on ax aspect to fill the frame correctly
        if ax_aspect > 1.0: # Portrait
            lat_deg = lat_deg_base * ax_aspect
            lon_deg = lon_deg_base
        else: # Landscape
            lat_deg = lat_deg_base
            lon_deg = lon_deg_base / ax_aspect

    # Final Safety Check
    if not np.isfinite(lat_deg) or lat_deg <= 0: lat_deg = 0.5 # Fallback to 0.5 units
    if not np.isfinite(lon_deg) or lon_deg <= 0: lon_deg = 0.5
    
    # Initial bounds centered on point
    north, south = point[0] + lat_deg, point[0] - lat_deg
    east, west = point[1] + lon_deg, point[1] - lon_deg
    
    # Absolute safety for aspect ratio
    if not all(np.isfinite([north, south, east, west])):
        north, south, east, west = 1, -1, 1, -1 # Extreme fallback

    print(f"  v Rendering Frame: Center={point}, Span_Lat={2*lat_deg:.2f}, Span_Lon={2*lon_deg:.2f}")
    
    # --- Coastal Shift Logic ---
    # Shift center inland if water dominates one side
    # Skip for local/fictional maps
    if not is_local and water is not None and not water.empty:
        mid_lon = (west + east) / 2
        water_west = water.clip(box(west, south, mid_lon, north))
        water_east = water.clip(box(mid_lon, south, east, north))
        
        area_west = water_west.geometry.area.sum()
        area_east = water_east.geometry.area.sum()
        
        # Total span in degrees
        lon_span = east - west
        shift_deg = lon_span * 0.22 # Shift by ~22% of the frame width
        
        if area_east > area_west * 2:
            # Water on right (Chicago), shift West (Inland)
            print(f"Coastal Balance: Shifting West (Inland) by {shift_deg:.4f} deg")
            west -= shift_deg
            east -= shift_deg
        elif area_west > area_east * 2:
            # Water on left, shift East (Inland)
            print(f"Coastal Balance: Shifting East (Inland) by {shift_deg:.4f} deg")
            west += shift_deg
            east += shift_deg
            
    # CRITICAL: Set axis limits immediately to establish frame for all layers
    ax.set_xlim(west, east)
    ax.set_ylim(south, north)
    
    bbox = box(west, south, east, north)
    if water is not None and not water.empty:
        water_clipped = water.clip(bbox)
        if not water_clipped.empty:
            water_clipped = water_clipped.reset_index(drop=True)
            water_polys = water_clipped[water_clipped.geometry.type.isin(['Polygon', 'MultiPolygon'])]
            if not water_polys.empty:
                water_polys.plot(ax=ax, facecolor=theme['water'], edgecolor=theme['water'], linewidth=0.5, zorder=1)
    
    if parks is not None and not parks.empty:
        parks_clipped = parks.clip(bbox)
        if not parks_clipped.empty:
            parks_clipped = parks_clipped.reset_index(drop=True)
            parks_polys = parks_clipped[parks_clipped.geometry.type.isin(['Polygon', 'MultiPolygon'])]
            if not parks_polys.empty:
                parks_polys.plot(ax=ax, facecolor=theme['parks'], edgecolor=theme['parks'], linewidth=0.3, zorder=2)
            
    # 1.5 Plot Transport Base (Airports)
    if airports is not None and not airports.empty:
        airports_clipped = airports.clip(bbox)
        if not airports_clipped.empty:
            airports_clipped = airports_clipped.reset_index(drop=True)
            # Polygons (Terminals, Aprons)
            airport_polys = airports_clipped[airports_clipped.geometry.type.isin(['Polygon', 'MultiPolygon'])]
            # Lines (Runways, Taxiways)
            airport_lines = airports_clipped[airports_clipped.geometry.type.isin(['LineString', 'MultiLineString'])]
            
            if not airport_polys.empty:
                airport_polys.plot(ax=ax, facecolor=theme['airport'], edgecolor=theme['airport'], linewidth=0.2, zorder=3)
            if not airport_lines.empty:
                airport_lines.plot(ax=ax, color=theme['airport'], linewidth=1.2, alpha=0.8, zorder=4)

    # 1.6 Plot Railways
    if railways is not None and not railways.empty:
        railways_clipped = railways.clip(bbox)
        if not railways_clipped.empty:
            railways_clipped = railways_clipped.reset_index(drop=True)
            rail_lines = railways_clipped[railways_clipped.geometry.type.isin(['LineString', 'MultiLineString'])]
            if not rail_lines.empty:
                # Standard dashed line for railways
                rail_lines.plot(ax=ax, color=theme['railway'], linewidth=0.8, linestyle='dashed', zorder=4)

    # 1.7 Plot Contour Lines (Elevation/Topography)
    if contours is not None and not contours.empty:
        contours_clipped = contours.clip(bbox)
        if not contours_clipped.empty:
            contours_clipped = contours_clipped.reset_index(drop=True)
            contour_lines = contours_clipped[contours_clipped.geometry.type.isin(['LineString', 'MultiLineString'])]
            if not contour_lines.empty:
                # Subtle contour lines behind most features
                contour_color = theme.get('contour', '#D0D0D0')
                contour_lines.plot(ax=ax, color=contour_color, linewidth=0.3, alpha=0.5, zorder=1.5)

    # 2. Plot Roads (Robust GDF-based rendering)
    if G is not None and G.number_of_edges() > 0:
        get_edge_styles(G, theme)
        
        # Convert to GeoDataFrame for robust plotting
        nodes_gdf, edges_gdf = ox.graph_to_gdfs(G)
        
        # Clip roads to bbox
        edges_gdf = edges_gdf.clip(bbox)
        
        if not edges_gdf.empty:
            edges_gdf = edges_gdf.reset_index(drop=True)
            # 1. Explode MultiLineStrings into individual LineStrings.
            # This is CRITICAL when passing lists of colors/widths to .plot(), 
            # as Matplotlib needs a 1:1 mapping to segments.
            edges_gdf = edges_gdf.explode(index_parts=False)
            
            # 2. Ensure we only have line geometries 
            edges_gdf = edges_gdf[edges_gdf.geometry.type == 'LineString']
            
            if not edges_gdf.empty:
                # 3. Sort by width so major roads stay on top
                edges_gdf = edges_gdf.sort_values('linewidth')
                
                # 4. Plot with lists (guaranteed 1:1 match now)
                edges_gdf.plot(
                    ax=ax, 
                    color=edges_gdf['color'].tolist(), 
                    linewidth=edges_gdf['linewidth'].tolist(), 
                    capstyle='round',
                    zorder=5
                )
    
    # 3. Explicitly set axis limits and aspect
    try:
        ax.set_xlim(west, east)
        ax.set_ylim(south, north)
        ax.set_aspect('equal', adjustable='datalim')
    except Exception as e:
        print(f"  ⚠ Warning: Could not set frame limits/aspect: {e}")

    # 4. Add Layers & Text based on layout
    # Load fonts and resolve sizes
    size_main = theme.get('font_size_main', 60)
    size_sub = theme.get('font_size_sub', 22)
    size_coords = theme.get('font_size_coords', 14)
    size_attr = theme.get('font_size_attr', 8)

    if fonts:
        font_main = FontProperties(fname=fonts['bold'], size=size_main)
        font_sub = FontProperties(fname=fonts['light'], size=size_sub)
        font_coords = FontProperties(fname=fonts['regular'], size=size_coords)
        font_attr = FontProperties(fname=fonts['light'], size=size_attr)
    else:
        font_main = FontProperties(family='monospace', weight='bold', size=size_main)
        font_sub = FontProperties(family='monospace', weight='normal', size=size_sub)
        font_coords = FontProperties(family='monospace', size=size_coords)
        font_attr = FontProperties(family='monospace', size=size_attr)
        
    spaced_city = "  ".join(list(city.upper()))
    lat, lon = point
    if is_local:
        coords_str = f"X: {lon:.1f} / Y: {lat:.1f}"
    else:
        coords_str = f"{lat:.4f}° N / {lon:.4f}° E" if lat >= 0 else f"{abs(lat):.4f}° S / {lon:.4f}° E"
        if lon < 0: coords_str = coords_str.replace("E", "W")

    if layout == 'footer':
        # Add a bottom fade to the map itself
        create_gradient_fade(ax, theme['gradient_color'], location='bottom', zorder=10)
        create_gradient_fade(ax, theme['gradient_color'], location='top', zorder=10)
        
        # Create footer axes
        # Footer axes should also respect lateral margins
        footer_ax = fig.add_axes([map_left, 0, map_width, map_bottom])
        footer_ax.set_facecolor(theme['bg'])
        footer_ax.axis('off')
        
        # Smooth transition
        gradient_height = 0.4
        vals = np.linspace(0, 1, 256).reshape(-1, 1)
        rgb = mcolors.to_rgb(theme['bg'])
        my_colors = np.zeros((256, 4))
        my_colors[:, 0], my_colors[:, 1], my_colors[:, 2] = rgb
        my_colors[:, 3] = np.linspace(0, 1, 256)
        
        footer_ax.imshow(np.hstack((vals, vals)), extent=[0, 1, 1 - gradient_height, 1], 
                        aspect='auto', cmap=mcolors.ListedColormap(my_colors), zorder=1, origin='lower')
        footer_ax.fill_between([0, 1], 0, 1 - gradient_height, color=theme['bg'], zorder=0)
        
        # Text in footer
        y_center = 0.45
        footer_ax.text(0.5, y_center + 0.18, spaced_city, color=theme['text'], ha='center', fontproperties=font_main, zorder=2)
        footer_ax.text(0.5, y_center - 0.04, country.upper(), color=theme['text'], ha='center', fontproperties=font_sub, zorder=2)
        footer_ax.text(0.5, y_center - 0.18, coords_str, color=theme['text'], alpha=0.7, ha='center', fontproperties=font_coords, zorder=2)
        
        # Decorative Separator Line (Moved to bridge the gap without overlap)
        footer_ax.plot([0.42, 0.58], [y_center + 0.08, y_center + 0.08], color=theme['text'], linewidth=1, alpha=0.8, zorder=2)
        if attribution:
            footer_ax.text(0.98, 0.02, "© OpenStreetMap contributors", color=theme['text'], alpha=0.5, ha='right', va='bottom', fontproperties=font_attr, zorder=2)

    else: # overlay
        create_gradient_fade(ax, theme['gradient_color'], location='bottom', zorder=10, theme=theme)
        create_gradient_fade(ax, theme['gradient_color'], location='top', zorder=10, theme=theme)
        
        # Nudge text up slightly due to smaller fades
        ax.text(0.5, 0.11, spaced_city, transform=ax.transAxes, color=theme['text'], ha='center', fontproperties=font_main, zorder=11)
        ax.text(0.5, 0.05, country.upper(), transform=ax.transAxes, color=theme['text'], ha='center', fontproperties=font_sub, zorder=11)
        ax.text(0.5, 0.024, coords_str, transform=ax.transAxes, color=theme['text'], alpha=0.7, ha='center', fontproperties=font_coords, zorder=11)
        
        # Decorative Separator Line
        ax.plot([0.42, 0.58], [0.088, 0.088], transform=ax.transAxes, color=theme['text'], linewidth=1, alpha=0.8, zorder=11)

        # Draw Inner Frame (Optional)
        if 'inner_frame_color' in theme:
            frame_color = theme['inner_frame_color']
            frame_width = theme.get('inner_frame_width', 1.0)
            # Use data coordinates for consistent border
            from matplotlib.patches import Rectangle
            rect = Rectangle((0.01, 0.01), 0.98, 0.98, transform=ax.transAxes, 
                            fill=False, color=frame_color, linewidth=frame_width, zorder=12)
            ax.add_patch(rect)
            
        if attribution:
            ax.text(0.98, 0.01, "© OpenStreetMap contributors", transform=ax.transAxes, color=theme['text'], alpha=0.5, ha='right', va='bottom', fontproperties=font_attr, zorder=11)

    # 5. Draw Visual Markers (Test Mode Only)
    if show_markers:
        from matplotlib.patches import Rectangle
        
        # 0. Sheet Edge (Physical File Boundary)
        # Showing the absolute limit of the image file
        sheet_inset = 0.0005
        sheet_edge = Rectangle((sheet_inset, sheet_inset), 1.0 - (2*sheet_inset), 1.0 - (2*sheet_inset), 
                              transform=fig.transFigure, fill=False, color='white', 
                              linewidth=0.5, alpha=0.5, zorder=150)
        fig.patches.append(sheet_edge)
        fig.text(1.0 - sheet_inset - 0.005, 0.005, "SHEET EDGE", color='white', 
                 fontsize=6, alpha=0.4, transform=fig.transFigure, ha='right')

        # 1. Trim Boundary (Dashed - The actual cut line)
        # The trim area should represent the final poster dimensions
        # fig_width x (fig_height + footer_height_if_any)
        trim_w_rel = fig_width / fig_width_with_bleed
        trim_h_rel = (fig_height * (1 + footer_ratio)) / total_height
        
        trim_x = (fig_width_with_bleed - fig_width) / 2 / fig_width_with_bleed
        # Trim starts at bottom bleed, but we must account for the footer scale
        trim_y = (total_height - (fig_height * (1 + footer_ratio))) / 2 / total_height
        
        # Nudge inward slightly for visibility
        trim_inset = 0.001
        trim_rect = Rectangle((trim_x + trim_inset, trim_y + trim_inset), 
                            trim_w_rel - (2*trim_inset), trim_h_rel - (2*trim_inset), 
                            transform=fig.transFigure, fill=False, color='red', 
                            linewidth=1.5, linestyle='--', alpha=0.8, zorder=151)
        fig.patches.append(trim_rect)
        
        # 2. Margin Boundary (Solid - The "Safe Area" for content)
        # map_left etc are already correctly calculated absolute figure units
        margin_rect = Rectangle((map_left + trim_inset, map_bottom + trim_inset), 
                              map_width - (2*trim_inset), map_height - (2*trim_inset), 
                              transform=fig.transFigure, fill=False, color='cyan', 
                              linewidth=1.0, alpha=0.6, zorder=152)
        fig.patches.append(margin_rect)
        
        # Labels
        fig.text(trim_x + 0.005, trim_y + trim_h_rel - 0.02, "TRIM (Bleed Edge)", 
                 color='red', fontsize=8, weight='bold', alpha=0.9, transform=fig.transFigure)
        fig.text(map_left + 0.005, map_bottom + map_height - 0.02, "SAFE MARGIN", 
                 color='cyan', fontsize=8, weight='bold', alpha=0.8, transform=fig.transFigure)

    ax.axis('off')
    # Use the figure's facecolor and avoid bbox_inches='tight' which crops the margins
    plt.savefig(output_file, dpi=dpi, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close(fig)
