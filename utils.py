"""
Utility functions for MapToPoster.
"""
import os
from datetime import datetime
from config import FONTS_DIR, POSTERS_DIR

def load_fonts() -> dict:
    """
    Load Roboto fonts from the fonts directory.
    Returns:
        dict: Font paths for different weights ('bold', 'regular', 'light')
    """
    fonts = {
        'bold': os.path.join(FONTS_DIR, 'Roboto-Bold.ttf'),
        'regular': os.path.join(FONTS_DIR, 'Roboto-Regular.ttf'),
        'light': os.path.join(FONTS_DIR, 'Roboto-Light.ttf')
    }
    
    # Verify fonts exist
    for weight, path in fonts.items():
        if not os.path.exists(path):
            return None
    
    return fonts

def generate_output_filename(city: str, theme_name: str, size: str = None) -> str:
    """
    Generate unique output filename with city, theme, size (optional), and datetime.
    """
    if not os.path.exists(POSTERS_DIR):
        os.makedirs(POSTERS_DIR)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    city_slug = city.lower().replace(' ', '_')
    
    if size:
        filename = f"{city_slug}_{theme_name}_{size}_{timestamp}.png"
    else:
        filename = f"{city_slug}_{theme_name}_{timestamp}.png"
        
    return os.path.join(POSTERS_DIR, filename)
