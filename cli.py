"""
Command-line interface and argument parsing for MapToPoster.
"""
import argparse
import os
from config import PRINT_SIZES, CITY_SCALES, DEFAULT_SCALE
from themes import get_available_themes

def print_examples():
    """Print usage examples for the CLI."""
    print("\nExamples:")
    print("-" * 50)
    print("  # Basic poster (will geocode coordinates)")
    print("  python main.py -c \"Calgary\" -C \"Canada\" -t forest")
    print("\n  # Professional print size (18x24 inches) with bleed")
    print("  python main.py -c \"Paris\" -C \"France\" -t noir -s 18x24 --bleed 0.125")
    print("\n  # Quick preview (150 DPI) with manual coordinates")
    print("  python main.py --lat 51.04 --lon -114.05 -c \"YYC\" -C \"Canada\" --preview")
    print("\n  # Batch mode from JSON file")
    print("  python main.py --batch jobs.json")
    print("\n  # Generate multiple specific sizes for one city")
    print("  python main.py -c \"London\" -C \"UK\" --sizes 8x10,12x16,24x36")
    print("\n  # Generate all sizes for a 4:5 ratio in one go")
    print("  python main.py -c \"New York\" -C \"USA\" --sizes ratio_4_5")

def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description='Generate beautiful city map posters.')
    
    # Required/Core arguments
    parser.add_argument('--city', '-c', type=str, help='City name for the poster')
    parser.add_argument('--country', '-C', type=str, help='Country name for the poster')
    parser.add_argument('--theme', '-t', type=str, default='harbor_slate', help='Theme name')
    parser.add_argument('--distance', '-d', type=int, help='Map radius in meters (overrides --scale)')
    parser.add_argument('--scale', type=str, default=DEFAULT_SCALE, choices=list(CITY_SCALES.keys()),
                        help=f'City size preset: {list(CITY_SCALES.keys())} (default: {DEFAULT_SCALE})')
    parser.add_argument('--size', '-s', type=str, default='12x16', help='Print size (single)')
    parser.add_argument('--sizes', type=str, help='Comma-separated list of sizes or POD groups (e.g., 8x10,ratio_4_5)')
    parser.add_argument('--test', action='store_true', default=True, help='Test mode (default): cap resolution at 1024px while keeping ratio')
    parser.add_argument('--full-res', action='store_false', dest='test', help='Generate full resolution poster (300 DPI or as specified by --dpi)')
    parser.add_argument('--list-scales', action='store_true', help='List all available city scale presets')
    
    # Advanced / Layout arguments
    parser.add_argument('--geojson', type=str, help='Path to a local GeoJSON file for fictional locations')
    parser.add_argument('--batch', '-b', type=str, help='Path to a JSON batch file')
    parser.add_argument('--list-themes', action='store_true', help='List all available themes')
    parser.add_argument('--list-sizes', action='store_true', help='List all available print sizes and groups')
    parser.add_argument('--preview', '-p', action='store_true', help='Quick preview mode at 150 DPI')
    parser.add_argument('--dpi', type=int, default=300, help='Output DPI (default: 300)')
    parser.add_argument('--lat', type=float, help='Manual latitude')
    parser.add_argument('--lon', type=float, help='Manual longitude')
    parser.add_argument('--layout', '-l', type=str, default='overlay', choices=['overlay', 'footer'], help='Layout style')
    parser.add_argument('--bleed', type=float, default=0, help='Bleed margin in inches (default: 0)')
    parser.add_argument('--margin', type=float, default=0.5, help='Inner margin in inches (default: 0.5)')
    parser.add_argument('--no-attribution', action='store_true', help=argparse.SUPPRESS) # Deprecated
    parser.add_argument('--attribution', action='store_true', help='Add OpenStreetMap attribution watermark (default: False)')
    
    args = parser.parse_args()
    
    # Handle list flags
    if args.list_themes:
        themes = get_available_themes()
        print("\nAvailable Themes:")
        print("-" * 20)
        for t in themes: print(f"  - {t}")
        os._exit(0)
        
    if args.list_sizes:
        from config import PRINT_SIZES, POD_GROUPS
        print("\nAvailable Print Sizes:")
        print("-" * 60)
        for name, (w, h) in PRINT_SIZES.items():
            print(f"  {name:10} -> {w:5.2f} x {h:5.2f} inches")
            
        print("\nAvailable POD Groups (Batch Ratios):")
        print("-" * 60)
        for group, size_list in POD_GROUPS.items():
            print(f"  {group:15} -> {', '.join(size_list)}")
        os._exit(0)
        
    if args.list_scales:
        print("\nCity Scale Presets:")
        print("-" * 40)
        for scale, dist in CITY_SCALES.items():
            print(f"  {scale:8} -> {dist:5}m radius")
        print(f"\nDefault: {DEFAULT_SCALE}")
        os._exit(0)
        
    if not args.city and not args.batch and not args.geojson:
        parser.print_help()
        print_examples()
        os._exit(1)
            
    return args
