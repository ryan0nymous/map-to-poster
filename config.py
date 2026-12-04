"""
Configuration constants for MapToPoster.
"""
import os

MAX_TEST_RES = 1024  # Maximum pixels for the longest side in test mode
DEFAULT_MARGIN = 0.5  # Default margin inside trim in inches

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

THEMES_DIR = os.path.join(BASE_DIR, "themes")
FONTS_DIR = os.path.join(BASE_DIR, "fonts")
POSTERS_DIR = os.path.join(BASE_DIR, "posters")
CACHE_DIR = os.path.join(BASE_DIR, "cache")

# Print size presets: (width_inches, height_inches)
# Compiled from the provided POD Size Chart
PRINT_SIZES = {
    # 3:4 Ratio
    '9x12':    (9, 12),
    '12x16':   (12, 16),
    '15x20':   (15, 20),
    '18x24':   (18, 24),
    
    # 11x14 Series
    '11x14':   (11, 14),
    '22x28':   (22, 28),
    
    # 4:5 Ratio
    '8x10':    (8, 10),
    '12x15':   (12, 15),
    '16x20':   (16, 20),
    '20x25':   (20, 25),
    '24x30':   (24, 30),
    
    # 2:3 Ratio
    '8x12':    (8, 12),
    '12x18':   (12, 18),
    '16x24':   (16, 24),
    '20x30':   (20, 30),
    '24x36':   (24, 36),
    
    # International / ISO (5:7 Ratio Approx)
    'A4':      (8.3, 11.7),
    'A3':      (11.7, 16.5),
    'A2':      (16.5, 23.4),
    'A1':      (23.4, 33.1),

    # Legacy / Other
    '30x40cm': (11.81, 15.75),
    '50x70cm': (19.69, 27.56),
    '12x8':    (12, 8),
}

# POD Group presets (maps to keys in PRINT_SIZES)
POD_GROUPS = {
    'ratio_3_4': ['9x12', '12x16', '15x20', '18x24'],
    'ratio_11_14': ['11x14', '22x28'],
    'ratio_4_5': ['8x10', '12x15', '16x20', '20x25', '24x30'],
    'ratio_2_3': ['8x12', '12x18', '16x24', '20x30', '24x36'],
    'iso_a':     ['A4', 'A3', 'A2', 'A1'],
    'all_pod':   ['18x24', '22x28', '24x30', '24x36', 'A1'] # Largest of each ratio for high-res export
}

# Default theme configuration for fallback
DEFAULT_THEME = {
    "name": "Institutional Reference",
    "bg": "#F2F3F0",
    "text": "#2E2E2E",
    "gradient_color": "#F2F3F0",
    "water": "#2F4F4A",
    "parks": "#AEBFB4",
    "road_motorway": "#4B4F4D",
    "road_primary": "#5F6461",
    "road_secondary": "#7A807C",
    "road_tertiary": "#9FA6A1",
    "road_residential": "#C7CDC9",
    "road_default": "#7A807C",
    "railway": "#A0A0A0",
    "airport": "#D1D6D7",
    "linewidth_multiplier": 1.0
}

# City scale presets (distance in meters)
CITY_SCALES = {
    'town':   2000,   # Village or small town
    'small':  3500,   # Small city
    'medium': 5000,   # Medium city (default)
    'large':  8000,   # Major city
    'metro':  12000,  # Mega-city / metro area
}
DEFAULT_SCALE = 'medium'
