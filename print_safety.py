import os
import json
from PIL import Image, ImageCms
import io

# Print Safety Constraints for Matte Paper
PRINT_CONFIG = {
    "BLACK_CLAMP_HEX": "#181818",  # RGB (24, 24, 24)
    "BLACK_THRESHOLD": 24,
    "WHITE_CLAMP_HEX": "#F5F5F5",  # RGB (245, 245, 245)
    "WHITE_THRESHOLD": 245,
    "MIN_CONTRAST_DELTA": 10,
    "SAFE_MARGIN_INCHES": 0.5,
    "COLOR_PROFILE": "sRGB IEC61966-2.1"
}

def hex_to_rgb(hex_str: str) -> tuple:
    """Convert hex string to RGB tuple."""
    hex_str = hex_str.lstrip('#')
    return tuple(int(hex_str[i:i+2], 16) for i in (0, 2, 4))

def rgb_to_hex(rgb: tuple) -> str:
    """Convert RGB tuple to hex string."""
    return '#{:02x}{:02x}{:02x}'.format(*rgb)

def clamp_color(hex_str: str) -> str:
    """
    Clamp a hex color to the safe range for matte paper.
    Prevents muddy blacks and clipped highlights.
    """
    rgb = list(hex_to_rgb(hex_str))
    
    # Clamp Blacks
    rgb = [max(c, PRINT_CONFIG["BLACK_THRESHOLD"]) for c in rgb]
    
    # Clamp Whites
    rgb = [min(c, PRINT_CONFIG["WHITE_THRESHOLD"]) for c in rgb]
    
    return rgb_to_hex(tuple(rgb))

def process_image(filepath: str):
    """
    Apply print-ready optimizations to an exported image:
    1. Embed sRGB IEC61966-2.1 ICC profile.
    2. Ensure DPI metadata is preserved.
    """
    if not os.path.exists(filepath):
        return

    try:
        with Image.open(filepath) as img:
            # Create sRGB profile
            profile = ImageCms.createProfile("sRGB")
            # Wrap in ImageCmsProfile to get the tobytes() method
            profile_bytes = ImageCms.ImageCmsProfile(profile).tobytes()
            
            # Save again with profile and preserve DPI
            dpi = img.info.get('dpi', (300, 300))
            img.save(filepath, icc_profile=profile_bytes, dpi=dpi)
    except Exception as e:
        print(f"    ! Failed to embed color profile: {e}")

def validate_image(filepath: str) -> dict:
    """
    Scan pixel data and metadata for print safety violations.
    Returns a report dictionary.
    """
    if not os.path.exists(filepath):
        return {"error": f"File not found: {filepath}"}

    report = {
        "filename": os.path.basename(filepath),
        "format_ok": filepath.lower().endswith('.png'),
        "pixel_violations": {
            "under_black": 0,
            "over_white": 0
        },
        "overall_pass": True,
        "warnings": []
    }

    try:
        with Image.open(filepath) as img:
            # Check format
            if img.format != 'PNG':
                report["format_ok"] = False
                report["overall_pass"] = False

            # Check profile (basic check, more complex check would need icc_profile)
            if 'icc_profile' not in img.info:
                report["warnings"].append("Missing embedded ICC profile")
                report["overall_pass"] = False

            # Pixel Data Scan (sample for performance if needed, but here we scan all)
            # Thresholds
            BLACK_LIMIT = 5 # Guidelines say RGB <= (5,5,5) is a fail above 0.5% area
            WHITE_LIMIT = 250
            
            # Load and scan
            pixels = img.convert('RGB').getdata()
            total_pixels = len(pixels)
            
            under_black_count = 0
            over_white_count = 0
            
            for r, g, b in pixels:
                if r <= BLACK_LIMIT and g <= BLACK_LIMIT and b <= BLACK_LIMIT:
                    under_black_count += 1
                if r >= WHITE_LIMIT and g >= WHITE_LIMIT and b >= WHITE_LIMIT:
                    over_white_count += 1
            
            report["pixel_violations"]["under_black_perc"] = (under_black_count / total_pixels) * 100
            report["pixel_violations"]["over_white_perc"] = (over_white_count / total_pixels) * 100
            
            if report["pixel_violations"]["under_black_perc"] > 0.5:
                report["warnings"].append("Excessive deep blacks (>0.5% area)")
                report["overall_pass"] = False
            
            if report["pixel_violations"]["over_white_perc"] > 0.5:
                report["warnings"].append("Excessive clipped highlights (>0.5% area)")
                report["overall_pass"] = False
                
    except Exception as e:
        return {"error": f"Scanning failed: {str(e)}"}

    return report
