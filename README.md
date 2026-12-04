# Map-to-Poster

> Based on **[City Map Poster Generator](https://github.com/originalankur/maptoposter)** by
> [originalankur](https://github.com/originalankur), used under the MIT License (see [LICENSE](LICENSE)).
> Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors.

A Python command-line tool that turns any city into a print-ready, minimalist map poster using
OpenStreetMap data. This fork adds what I needed to sell posters through print-on-demand:

- **Print-on-demand sizes.** Render one size or a whole aspect-ratio family in one go
  (`--sizes ratio_3_4`), with optional bleed and inner margin.
- **Print-safety checks.** Every output gets an sRGB ICC profile and is validated. Theme colours
  are clamped to a printable range (`scripts/migrate_themes.py`).
- **Saved map layers.** Streets, water, parks, railways and airports are downloaded once per
  location and radius, then cached, so re-rendering in another theme or size is fast and offline.
- **Custom GeoJSON maps.** `--geojson` renders local or fictional datasets with the same themes.
- **40 themes**, two layouts (`overlay` and `footer`) and an optional OpenStreetMap credit
  (`--attribution`).

## Examples

| Amsterdam · `japanese_ink` | Amsterdam · `midnight_apricot` |
|:---:|:---:|
| <img src="examples/amsterdam_japanese_ink.jpg" width="340" alt="Amsterdam poster, japanese_ink theme"> | <img src="examples/amsterdam_midnight_apricot.jpg" width="340" alt="Amsterdam poster, midnight_apricot theme"> |
| **La Paz · `aged_sienna`** | **La Paz · `vibrant_prism`** |
| <img src="examples/la_paz_aged_sienna.jpg" width="340" alt="La Paz poster, aged_sienna theme"> | <img src="examples/la_paz_vibrant_prism.jpg" width="340" alt="La Paz poster, vibrant_prism theme"> |

Made with:

```bash
python main.py -c "Amsterdam" -C "Netherlands" -t japanese_ink -d 6000 -s 12x16 --attribution --full-res --preview
```

Map data © OpenStreetMap contributors, available under the
[Open Database License](https://www.openstreetmap.org/copyright).

## How to run it

Python 3.10 or newer.

```bash
pip install -r requirements.txt

# Quick low-resolution test (default: capped at 1024 px, with trim and safe-margin guides)
python main.py --city "Lisbon" --country "Portugal" --theme aged_sienna

# 150 DPI preview without guides
python main.py -c "Lisbon" -C "Portugal" -t aged_sienna --full-res --preview

# Full 300 DPI print files for every 3:4 size, with 0.125" bleed and the OSM credit
python main.py -c "Lisbon" -C "Portugal" -t aged_sienna --full-res --sizes ratio_3_4 --bleed 0.125 --attribution
```

Posters are written to `posters/`. The first run for a location downloads its map data from
OpenStreetMap, which can take a few minutes; later runs read it from `cache/`.

### Useful options

| Option | What it does |
|---|---|
| `-t`, `--theme` | Theme name (`--list-themes` shows all 40) |
| `-d`, `--distance` / `--scale` | Map radius in metres, or a preset: `town`, `small`, `medium`, `large`, `metro` |
| `-s`, `--size` / `--sizes` | One print size (`12x16`), or a comma-separated list or POD group (`ratio_4_5`). `--list-sizes` shows them |
| `--full-res`, `--preview`, `--dpi` | Full resolution (300 DPI by default), or a 150 DPI preview |
| `-l`, `--layout` | `overlay` (title over the map) or `footer` (title band below) |
| `--bleed`, `--margin` | Bleed and inner margin in inches |
| `--lat`, `--lon` | Use exact coordinates instead of looking up the city |
| `--geojson` | Render a local GeoJSON file instead of OpenStreetMap data |
| `-b`, `--batch` | Render many posters from a JSON batch file |
| `--attribution` | Add "© OpenStreetMap contributors" to the poster |

### Adding a theme

Add a JSON file to `themes/` with colours for the background, text, water, parks and each road
class (copy any existing theme), then run `python scripts/migrate_themes.py` to clamp its colours
to a print-safe range.

## Project layout

| File | Purpose |
|---|---|
| `main.py`, `cli.py` | Command-line entry point and options |
| `data_fetcher.py` | Downloads OpenStreetMap layers with OSMnx |
| `persistence.py` | Caches downloaded layers per location and radius |
| `renderer.py` | Draws the poster with matplotlib |
| `print_safety.py` | ICC profile embedding, colour clamping and output validation |
| `geocoding.py`, `geojson_loader.py` | City lookup and custom GeoJSON input |
| `config.py`, `themes.py` | Print sizes, scale presets and theme loading |
| `create_map_poster.py` | The original single-file generator from upstream |

## Credits and licence

- Original project: [originalankur/maptoposter](https://github.com/originalankur/maptoposter),
  MIT License, © 2026 Ankur Gupta. This fork is released under the same [MIT License](LICENSE).
- Map data: © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright).
- Font: Roboto, by Google (open-source font licence).
