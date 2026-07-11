"""
scraper.py — pulls today's ACTIVE street dealer numbers from GTALens.

GTALens shows entries like:
    Street dealer #5 [active]
    Street dealer #8 [active]
    Street dealer #1 [not active]

...directly in the page HTML (no login needed for this part — only exact
coordinates are gated behind login/Patreon, which is why this app uses its
own locally-calibrated coordinate list instead, see calibrate.py / dealers.json).

NOTE: gtalens.com may render some content via JavaScript. If this regex
finds zero matches, open the URL in a normal browser, use "View Page Source"
(not DevTools Inspector, which shows the JS-rendered DOM), and check whether
the "Street dealer #N [active]" text is present in the raw HTML. If it's
missing from raw HTML, we'd need Selenium/Playwright instead of plain
requests — let me know and I'll swap this module out.
"""

import re
import requests

URL = "https://gtalens.com/map/street-dealers"

HEADERS = {
    # A normal browser UA avoids some basic bot-blocking.
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )
}

DEALER_PATTERN = re.compile(r"Street dealer #(\d+)\s*\[(active|not active)\]", re.IGNORECASE)


def fetch_active_dealers(timeout=15):
    """
    Returns a dict like {1: False, 2: False, 5: True, 8: True, ...}
    covering all 50 dealer numbers found on the page.

    Raises requests.RequestException on network failure, or
    ValueError if the page structure didn't match what we expect
    (e.g. site changed, or content is JS-rendered and requests can't see it).
    """
    resp = requests.get(URL, headers=HEADERS, timeout=timeout)
    resp.raise_for_status()

    matches = DEALER_PATTERN.findall(resp.text)
    if not matches:
        raise ValueError(
            "No 'Street dealer #N [active]' entries found in page HTML. "
            "The site may have changed or content may be JS-rendered. "
            "See the note at the top of scraper.py."
        )

    result = {}
    for num_str, status in matches:
        result[int(num_str)] = status.lower() == "active"
    return result


if __name__ == "__main__":
    # Quick manual test: run `python scraper.py` on your PC/Termux to verify
    # scraping works before wiring it into the app.
    try:
        data = fetch_active_dealers()
        active = sorted(n for n, is_active in data.items() if is_active)
        print(f"Found {len(data)} dealer entries. Active today: {active}")
    except Exception as e:
        print(f"Scrape failed: {e}")
