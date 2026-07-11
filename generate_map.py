"""
generate_map.py — builds a simple, original schematic map of Los Santos /
Blaine County (rough shapes only, not a copy of Rockstar's actual map art)
and saves it to data/map.jpg.

Run this once: `python generate_map.py`
"""

from PIL import Image, ImageDraw, ImageFont
import os

W, H = 1200, 1000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "map.jpg")

OCEAN = (58, 102, 138)
LAND = (73, 94, 64)
LAND_LIGHT = (92, 116, 80)
ROAD = (150, 140, 100)
TEXT = (235, 235, 225)
ZONE_TEXT = (200, 210, 195)


def draw_map():
    img = Image.new("RGB", (W, H), OCEAN)
    d = ImageDraw.Draw(img)

    # Rough landmass silhouette (very approximate — south city peninsula,
    # north desert/mountain mass, connected by a narrow band), original shape.
    landmass = [
        (330, 40), (520, 30), (650, 60), (780, 130), (860, 230),
        (880, 340), (830, 430), (760, 470), (700, 520), (680, 610),
        (720, 690), (760, 760), (740, 850), (650, 920), (520, 960),
        (400, 940), (330, 870), (300, 780), (340, 700), (300, 640),
        (240, 600), (200, 520), (230, 430), (200, 350), (230, 260),
        (200, 180), (250, 100),
    ]
    d.polygon(landmass, fill=LAND)

    # A few lighter patches for "city" vs "desert" feel
    d.ellipse([420, 620, 760, 900], fill=LAND_LIGHT)   # southern city mass
    d.ellipse([280, 120, 720, 420], fill=(120, 108, 70))  # northern desert mass

    # Simple road grid lines (decorative only)
    for x in range(350, 750, 60):
        d.line([(x, 600), (x, 920)], fill=ROAD, width=2)
    for y in range(640, 900, 60):
        d.line([(360, y), (740, y)], fill=ROAD, width=2)

    try:
        font = ImageFont.load_default()
    except Exception:
        font = None

    zones = [
        ("LOS SANTOS", 560, 780),
        ("VESPUCCI", 460, 850),
        ("CHAMBERLAIN HILLS", 480, 720),
        ("VINEWOOD", 600, 700),
        ("EL BURRO HGTS", 700, 760),
        ("SANDY SHORES", 420, 260),
        ("GRAND SENORA DESERT", 480, 180),
        ("HARMONY", 350, 300),
        ("GRAPESEED", 600, 90),
        ("PALETO BAY", 480, 60),
        ("NORTH CHUMASH", 250, 420),
    ]
    for label, x, y in zones:
        d.text((x, y), label, fill=ZONE_TEXT, font=font, anchor="mm")

    d.text((W / 2, 20), "SIMPLE SCHEMATIC MAP (not official game art) — Los Santos / Blaine County",
           fill=TEXT, font=font, anchor="mm")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, quality=90)
    print(f"Saved schematic map to {OUT}")


if __name__ == "__main__":
    draw_map()
