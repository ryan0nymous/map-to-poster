"""
Persistence utility for MapToPoster - handles caching of map layers.
"""
import os
import pickle
import hashlib
from config import CACHE_DIR

def get_cache_hash(city: str, point: tuple, dist: int) -> str:
    """Generate a stable hash for a specific location and radius."""
    key = f"{city}_{point[0]:.6f}_{point[1]:.6f}_{dist}"
    return hashlib.md5(key.encode()).hexdigest()

def save_layers(city: str, point: tuple, dist: int, layers: dict) -> bool:
    """Save map layers to disk."""
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)
        
    h = get_cache_hash(city, point, dist)
    cache_path = os.path.join(CACHE_DIR, f"mapdata_{h}.pkl")
    
    try:
        with open(cache_path, 'wb') as f:
            pickle.dump(layers, f)
        return True
    except Exception as e:
        print(f"  ⚠ Warning: Could not cache data: {e}")
        return False

def load_layers(city: str, point: tuple, dist: int) -> dict:
    """Load map layers from disk if they exist."""
    h = get_cache_hash(city, point, dist)
    cache_path = os.path.join(CACHE_DIR, f"mapdata_{h}.pkl")
    
    if os.path.exists(cache_path):
        try:
            with open(cache_path, 'rb') as f:
                return pickle.load(f)
        except Exception as e:
            print(f"  ⚠ Warning: Could not read cache: {e}")
            return None
    return None
