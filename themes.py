"""
Theme management for MapToPoster.
"""
import os
import json
from config import THEMES_DIR, DEFAULT_THEME
from print_safety import clamp_color

def get_available_themes() -> list:
    """
    Scans the themes directory and returns a list of available theme names.
    Returns:
        list: Names of available themes
    """
    if not os.path.exists(THEMES_DIR):
        os.makedirs(THEMES_DIR)
        return []
    
    themes = []
    for file in sorted(os.listdir(THEMES_DIR)):
        if file.endswith('.json'):
            theme_name = file[:-5]  # Remove .json extension
            themes.append(theme_name)
    return themes

def load_theme(theme_name: str = "feature_based") -> dict:
    """
    Load theme from JSON file in themes directory.
    Args:
        theme_name: Name of the theme to load
    Returns:
        dict: Theme color configuration
    """
    theme_file = os.path.join(THEMES_DIR, f"{theme_name}.json")
    
    if not os.path.exists(theme_file):
        # Fallback to embedded default theme
        return DEFAULT_THEME
    
    with open(theme_file, 'r') as f:
        theme_data = json.load(f)
        
    # Merge with default theme to ensure all keys exist for new features
    theme = DEFAULT_THEME.copy()
    theme.update(theme_data)
        
    # Apply print safety clamping to all color keys
    for key, value in theme.items():
        if isinstance(value, str) and value.startswith('#'):
            theme[key] = clamp_color(value)
            
    return theme
