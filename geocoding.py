"""
Geocoding and coordinate caching for MapToPoster.
"""
import os
import json
import time
from geopy.geocoders import Nominatim
from config import CACHE_DIR

COORDS_CACHE_FILE = os.path.join(CACHE_DIR, "coordinates.json")

def load_coords_cache() -> dict:
    """Load the coordinates cache from disk."""
    if os.path.exists(COORDS_CACHE_FILE):
        try:
            with open(COORDS_CACHE_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_coords_cache(cache: dict) -> None:
    """Save the coordinates cache to disk."""
    os.makedirs(os.path.dirname(COORDS_CACHE_FILE), exist_ok=True)
    with open(COORDS_CACHE_FILE, 'w') as f:
        json.dump(cache, f, indent=2)

def get_coordinates(city: str, country: str, use_cache: bool = True) -> tuple:
    """
    Get (lat, lon) coordinates for a city and country using Geopy.
    Uses a local JSON cache to avoid redundant API calls.
    Args:
        city: City name
        country: Country name
        use_cache: Whether to use the local coordinate cache
    Returns:
        tuple: ( (latitude, longitude), resolved_city, resolved_country )
    """
    cache_key = f"{city.lower().strip()}_{country.lower().strip()}"
    
    # Try cache first
    if use_cache:
        cache = load_coords_cache()
        if cache_key in cache:
            entry = cache[cache_key]
            # Only use cache if it's the new dict format AND has country data
            if isinstance(entry, dict) and entry.get('coords') and entry.get('country'):
                return tuple(entry['coords']), entry.get('city'), entry.get('country')
            # Otherwise, fall through and re-fetch to get missing details
    
    # Fetch from API
    geolocator = Nominatim(user_agent="city_map_poster")
    
    # Add a small delay to respect Nominatim's usage policy
    time.sleep(1)
    
    location = geolocator.geocode(f"{city}, {country}", addressdetails=True, language='en')
    
    if location:
        coords = (location.latitude, location.longitude)
        address = location.raw.get('address', {})
        resolved_city = address.get('city') or address.get('town') or address.get('village') or address.get('suburb') or city
        resolved_country = address.get('country') or country
        
        # Save to cache
        if use_cache:
            cache = load_coords_cache()
            cache[cache_key] = {
                'coords': coords,
                'city': resolved_city,
                'country': resolved_country
            }
            save_coords_cache(cache)
        
        return coords, resolved_city, resolved_country
    else:
        raise ValueError(f"Could not find coordinates for {city}, {country}")
