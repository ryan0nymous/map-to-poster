"""
Main entry point for MapToPoster - High-performance modularized version.
"""
import os
import sys
import json
import matplotlib
matplotlib.use('Agg') # Set backend before importing renderer

from cli import parse_args
from geocoding import get_coordinates
from utils import generate_output_filename, load_fonts
from themes import load_theme
from renderer import create_poster
from config import POD_GROUPS, PRINT_SIZES, MAX_TEST_RES, CITY_SCALES
from print_safety import validate_image, process_image
from persistence import save_layers, load_layers
from data_fetcher import fetch_streets, fetch_water, fetch_parks, fetch_railways, fetch_airports, fetch_contours
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm

def calculate_test_dpi(size_key, layout, bleed):
    """Calculate DPI to cap the longest side at MAX_TEST_RES pixels."""
    if size_key in PRINT_SIZES:
        w, h = PRINT_SIZES[size_key]
    else:
        w, h = PRINT_SIZES['12x16']
        
    w_total = w + (2 * bleed)
    footer_ratio = 0.18 if layout == 'footer' else 0
    h_total = (h + (2 * bleed)) * (1 + footer_ratio)
    
    longest_side = max(w_total, h_total)
    return int(MAX_TEST_RES / longest_side)

def resolve_sizes(size_str, single_size):
    """Resolve sizes and POD groups into a distinct set of size keys."""
    if not size_str:
        return [single_size]
    
    requested = [s.strip() for s in size_str.split(',')]
    resolved = set()
    
    for item in requested:
        if item in POD_GROUPS:
            resolved.update(POD_GROUPS[item])
        elif item in PRINT_SIZES:
            resolved.add(item)
        else:
            print(f"⚠ Warning: Unknown size/group '{item}', skipping.")
            
    return sorted(list(resolved))

def main():
    """Main execution flow."""
    args = parse_args()
    
    print("=" * 50)
    print("City Map Poster Generator")
    print("=" * 50)
    
    # Load assets once
    fonts = load_fonts()
    
    # Build job list
    jobs = []
    if args.batch:
        if not os.path.exists(args.batch):
            print(f"x Error: Batch file '{args.batch}' not found.")
            sys.exit(1)
        with open(args.batch, 'r') as f:
            jobs = json.load(f)
            if not isinstance(jobs, list):
                jobs = [jobs]
    else:
        # Single job from CLI
        jobs = [{
            "city": args.city,
            "country": args.country,
            "theme": args.theme,
            "distance": args.distance,
            "lat": args.lat,
            "lon": args.lon,
            "layout": args.layout,
            "bleed": args.bleed,
            "margin": args.margin,
            "attribution": args.attribution,
            # If --sizes is passed, it overrides the job's size
            "sizes": args.sizes if args.sizes else [args.size]
        }]

    total_jobs = len(jobs)
    is_batch = total_jobs > 1 or args.batch
    
    if is_batch:
        print(f"Batch Processing: {total_jobs} locations identified.\n")

    for i, job in enumerate(jobs, 1):
        city = job.get('city') or ''
        country = job.get('country') or ''
        theme_name = job.get('theme', args.theme)
        
        # Distance: CLI --distance overrides scale preset
        if args.distance is not None:
            dist = args.distance
        else:
            scale = job.get('scale', args.scale)
            dist = CITY_SCALES.get(scale, CITY_SCALES['medium'])
        
        lat = job.get('lat')
        lon = job.get('lon')
        layout = job.get('layout', args.layout)
        bleed = job.get('bleed', args.bleed)
        margin = job.get('margin', args.margin)
        attribution = job.get('attribution', args.attribution)
        
        # Determine sizes for this job
        job_sizes_input = job.get('sizes', args.sizes)
        if isinstance(job_sizes_input, list):
            sizes_to_render = job_sizes_input
        else:
            sizes_to_render = resolve_sizes(job_sizes_input, args.size)

        if is_batch:
            print(f"[Job {i}/{total_jobs}] {city} ({len(sizes_to_render)} sizes)...")
        else:
            print(f"Generating {city} ({len(sizes_to_render)} sizes)...")
        
        try:
            # 1. Resolve Location and Layers
            G = water = parks = railways = airports = contours = None
            
            if getattr(args, 'geojson', None):
                from geojson_loader import load_from_geojson
                print(f"  v Loading fictional data: {args.geojson}")
                data = load_from_geojson(args.geojson)
                
                G = data['G']
                water = data['water']
                parks = data['parks']
                railways = data['railways']
                airports = data['airports']
                contours = data['contours']
                coords = data['center']
                dist = data['dist']
                
                # Use filename as city if not provided
                if not city:
                    city = os.path.basename(args.geojson).split('.')[0].replace('_', ' ').title()
                if not country:
                    country = "FICTIONAL"
            
            elif lat is not None and lon is not None:
                coords = (float(lat), float(lon))
                print(f"  v Using coordinates: {lat}, {lon}")
                dist = args.distance if args.distance else CITY_SCALES.get(args.scale, 5000)
            else:
                coords, resolved_city, resolved_country = get_coordinates(city, country)
                # Use resolved names for labels if originals were empty
                if not city and resolved_city:
                    city = resolved_city
                if not country and resolved_country:
                    country = resolved_country
                print(f"  v Resolved: {city}, {country}")
                dist = args.distance if args.distance else CITY_SCALES.get(args.scale, 5000)
            
            theme = load_theme(theme_name)
            
            # 1.5 Shared Data Fetching (Move out of size loop for efficiency)
            if not G: # If not already loaded via GeoJSON
                layers = load_layers(city, coords, dist)
                # A cache entry without a street graph is a failed download: fetch again.
                if layers and layers.get('G') is not None:
                    print(f"  v Loaded cached map data for {city}")
                else:
                    fetch_dist = dist * 2.0
                    print(f"  - Fetching map data (parallel, {fetch_dist}m)...")
                    layers = {}
                    with ThreadPoolExecutor(max_workers=6) as executor:
                        futures = {
                            executor.submit(fetch_streets, coords, fetch_dist): 'G',
                            executor.submit(fetch_water, coords, fetch_dist): 'water',
                            executor.submit(fetch_parks, coords, fetch_dist): 'parks',
                            executor.submit(fetch_railways, coords, fetch_dist): 'railways',
                            executor.submit(fetch_airports, coords, fetch_dist): 'airports',
                            executor.submit(fetch_contours, coords, fetch_dist): 'contours'
                        }
                        
                        with tqdm(total=6, desc="  Downloading", unit="layer", bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt}') as pbar:
                            for future in as_completed(futures):
                                layer_name = futures[future]
                                try:
                                    layers[layer_name] = future.result()
                                except Exception as e:
                                    print(f"\n    ! Warning: Failed to fetch {layer_name}: {e}")
                                    layers[layer_name] = None
                                pbar.update(1)
                    
                    if layers.get('G') is not None:
                        save_layers(city, coords, dist, layers)
                
                G = layers.get('G')
                water = layers.get('water')
                parks = layers.get('parks')
                railways = layers.get('railways')
                airports = layers.get('airports')
                contours = layers.get('contours')
            
            # Render each size
            for sz in sizes_to_render:
                output_file = generate_output_filename(city, theme_name, sz)
                
                if args.test:
                    dpi = calculate_test_dpi(sz, layout, bleed)
                    print(f"  -> Testing {sz} (1024px cap, DPI: {dpi})...")
                else:
                    dpi = 150 if args.preview else args.dpi
                    print(f"  -> Rendering {sz}...")
                
                create_poster(
                    city, country, coords, dist, 
                    output_file, theme, fonts, sz, dpi, 
                    layout, bleed, margin, attribution,
                    show_markers=args.test,
                    G=G, water=water, parks=parks,
                    railways=railways, airports=airports,
                    contours=contours
                )
                
                # Print Safety Post-Processing (ICC Embedding etc)
                process_image(output_file)
                
                # Print Safety Validation
                report = validate_image(output_file)
                if report.get('overall_pass'):
                    print(f"    v Saved & Validated: {os.path.basename(output_file)}")
                else:
                    print(f"    ! Saved with Print Warnings: {os.path.basename(output_file)}")
                    for warning in report.get('warnings', []):
                        print(f"      - {warning}")
                
        except Exception as e:
            if is_batch:
                print(f"  x Error processing {city}: {e}")
                continue
            else:
                raise e

    print("\n" + "=" * 50)
    print("v Done!")
    print("=" * 50)

if __name__ == "__main__":
    main()
