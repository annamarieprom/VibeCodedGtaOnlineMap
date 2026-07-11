"""
storage.py — loads/saves data/dealers.json

Structure:
{
  "1": {"x": 0.42, "y": 0.63, "active": false},
  "2": {"x": null, "y": null, "active": false},
  ...
  "50": {...}
}

x/y are FRACTIONS (0.0-1.0) of the map image's width/height, not raw pixels
and not in-game world coordinates. That makes pins line up correctly no
matter what resolution image you use, as long as it's the same map layout.

x/y start as null until you calibrate that dealer's spot once (see
calibrate mode in the app). Since the 50 spawn spots are fixed forever,
you only ever have to do this once.
"""

import json
import os

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DEALERS_PATH = os.path.join(DATA_DIR, "dealers.json")

NUM_DEALERS = 50


def _default_data():
    return {str(i): {"x": None, "y": None, "active": False, "note": ""} for i in range(1, NUM_DEALERS + 1)}


def load_dealers():
    if not os.path.exists(DEALERS_PATH):
        data = _default_data()
        save_dealers(data)
        return data
    with open(DEALERS_PATH, "r") as f:
        data = json.load(f)
    # Backfill in case the file is from an older/partial version
    defaults = _default_data()
    for k, v in defaults.items():
        data.setdefault(k, v)
    return data


def save_dealers(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(DEALERS_PATH, "w") as f:
        json.dump(data, f, indent=2)


def set_coords(dealer_num, x_frac, y_frac, note=None):
    data = load_dealers()
    data[str(dealer_num)]["x"] = x_frac
    data[str(dealer_num)]["y"] = y_frac
    if note is not None:
        data[str(dealer_num)]["note"] = note
    save_dealers(data)


def apply_active_status(active_map):
    """active_map: {1: True, 2: False, ...} from scraper.fetch_active_dealers()"""
    data = load_dealers()
    for num, is_active in active_map.items():
        key = str(num)
        if key in data:
            data[key]["active"] = is_active
        else:
            data[key] = {"x": None, "y": None, "active": is_active}
    save_dealers(data)
    return data


def calibrated_count(data=None):
    data = data or load_dealers()
    return sum(1 for v in data.values() if v["x"] is not None and v["y"] is not None)
