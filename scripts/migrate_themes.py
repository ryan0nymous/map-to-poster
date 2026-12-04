import os
import json
import sys

# Add parent directory to path to import print_safety
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from print_safety import clamp_color

THEMES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "themes")

def migrate():
    print(f"Starting theme migration in: {THEMES_DIR}")
    
    if not os.path.exists(THEMES_DIR):
        print("Error: Themes directory not found.")
        return

    files = [f for f in os.listdir(THEMES_DIR) if f.endswith('.json')]
    
    for filename in files:
        filepath = os.path.join(THEMES_DIR, filename)
        print(f"  Migrating {filename}...")
        
        with open(filepath, 'r') as f:
            try:
                theme = json.load(f)
            except Exception as e:
                print(f"    x Error parsing {filename}: {e}")
                continue
        
        updated = False
        for key, value in theme.items():
            if isinstance(value, str) and value.startswith('#'):
                new_val = clamp_color(value)
                if new_val.lower() != value.lower():
                    theme[key] = new_val
                    updated = True
                    print(f"    - {key}: {value} -> {new_val}")
        
        if updated:
            with open(filepath, 'w') as f:
                json.dump(theme, f, indent=2)
            print(f"    v Updated.")
        else:
            print(f"    - Already safe.")

if __name__ == "__main__":
    migrate()
