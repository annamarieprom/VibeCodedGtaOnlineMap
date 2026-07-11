"""
GTA Online Street Dealers Map — Kivy app

Two modes:
  VIEW mode  — shows your map image with a pin at every calibrated dealer
               spot. Green = active today, gray = not active.
  CALIBRATE  — pick a dealer number, tap its spot on the map once, done
               forever (the 50 spots are fixed in-game locations).

"Refresh" button scrapes GTALens for which dealer numbers are active today
and recolors the pins. Requires internet + INTERNET permission (already in
buildozer.spec).

Drop your own map image at: data/map.jpg (or change MAP_IMAGE below).
"""

import json
import os
import threading

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Quad
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.spinner import Spinner
from kivy.uix.widget import Widget

import storage
import scraper

MAP_IMAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "map.jpg")
REFERENCE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "reference_spots.json")
PIN_SIZE = 26


class Pin(Widget):
    """A small circular marker. Green = active, gray = inactive, tap = info."""

    def __init__(self, dealer_num, active, note="", **kwargs):
        super().__init__(**kwargs)
        self.dealer_num = dealer_num
        self.note = note
        self.size = (PIN_SIZE, PIN_SIZE)
        self.size_hint = (None, None)
        self.set_active(active, draw=False)
        self.bind(pos=self._redraw, size=self._redraw)
        self._redraw()

    def set_active(self, active, draw=True):
        self.active = active
        if draw:
            self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        color = (0.15, 0.85, 0.25, 1) if self.active else (0.55, 0.55, 0.55, 0.85)
        with self.canvas:
            Color(0, 0, 0, 0.6)
            Ellipse(pos=(self.x - 1, self.y - 1), size=(self.size[0] + 2, self.size[1] + 2))
            Color(*color)
            Ellipse(pos=self.pos, size=self.size)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            status = "ACTIVE today" if self.active else "not active today"
            extra = f" — {self.note}" if self.note else ""
            App.get_running_app().set_status(f"Dealer #{self.dealer_num} — {status}{extra}")
            return True
        return super().on_touch_down(touch)


class ReferencePin(Widget):
    """
    Blue diamond marker for approximate, zone-level community-guide locations.
    NOT tied to live active/inactive status (see README for why) — just a
    reference layer to help you find real spots in-game so you can calibrate
    the numbered pins accurately.
    """

    def __init__(self, name, note, **kwargs):
        super().__init__(**kwargs)
        self.name = name
        self.note = note
        self.size = (PIN_SIZE, PIN_SIZE)
        self.size_hint = (None, None)
        self.bind(pos=self._redraw, size=self._redraw)
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        cx, cy = self.center
        r = self.size[0] / 2
        diamond = [cx, cy + r, cx + r, cy, cx, cy - r, cx - r, cy]
        with self.canvas:
            Color(0, 0, 0, 0.6)
            Ellipse(pos=(self.x - 1, self.y - 1), size=(self.size[0] + 2, self.size[1] + 2))
            Color(0.25, 0.55, 0.95, 1)
            Quad(points=diamond)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            App.get_running_app().set_status(f"[ref] {self.name} — {self.note}")
            return True
        return super().on_touch_down(touch)


class MapWidget(FloatLayout):
    """Holds the map image + all pins, and handles calibration taps."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.pins = {}  # dealer_num (int) -> Pin
        self._pin_updaters = {}  # widget id -> bound update callback, so we can unbind on refresh

        if os.path.exists(MAP_IMAGE):
            self.map_image = Image(source=MAP_IMAGE, allow_stretch=True, keep_ratio=False,
                                    size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        else:
            self.map_image = Label(
                text=(f"Map image not found.\nPut your map file at:\n{MAP_IMAGE}"),
                size_hint=(1, 1), halign="center"
            )
        self.add_widget(self.map_image)
        self.refresh_pins()
        self.load_reference_pins()

    def load_reference_pins(self):
        if not os.path.exists(REFERENCE_PATH):
            return
        with open(REFERENCE_PATH, "r") as f:
            spots = json.load(f)
        for spot in spots:
            pin = ReferencePin(spot["name"], spot.get("note", ""))
            self._position_pin(pin, spot["x"], spot["y"])
            self.add_widget(pin)

    def refresh_pins(self):
        for pin in list(self.pins.values()):
            self._unbind_pin(pin)
            self.remove_widget(pin)
        self.pins = {}

        data = storage.load_dealers()
        for num_str, info in data.items():
            if info["x"] is None or info["y"] is None:
                continue
            num = int(num_str)
            pin = Pin(num, info["active"], note=info.get("note", ""))
            self._position_pin(pin, info["x"], info["y"])
            self.add_widget(pin)
            self.pins[num] = pin

    def _position_pin(self, pin, x_frac, y_frac):
        # Position using absolute coords relative to this widget, recalculated on resize.
        def update(*_):
            pin.pos = (self.x + x_frac * self.width - PIN_SIZE / 2,
                       self.y + y_frac * self.height - PIN_SIZE / 2)
        self.bind(pos=update, size=update)
        self._pin_updaters[id(pin)] = update
        update()

    def _unbind_pin(self, pin):
        update = self._pin_updaters.pop(id(pin), None)
        if update:
            self.unbind(pos=update, size=update)

    def update_active_colors(self):
        data = storage.load_dealers()
        for num, pin in self.pins.items():
            info = data.get(str(num))
            if info:
                pin.set_active(info["active"])

    def on_touch_down(self, touch):
        app = App.get_running_app()
        if app.calibrate_mode and self.collide_point(*touch.pos):
            x_frac = (touch.x - self.x) / self.width
            y_frac = (touch.y - self.y) / self.height
            num = app.selected_dealer_num
            storage.set_coords(num, x_frac, y_frac)
            app.set_status(f"Saved dealer #{num} at ({x_frac:.3f}, {y_frac:.3f})")
            self.refresh_pins()
            return True
        return super().on_touch_down(touch)


class GTADealersApp(App):
    calibrate_mode = False
    selected_dealer_num = 1

    def build(self):
        self.title = "GTA Online Street Dealers Map"
        root = BoxLayout(orientation="vertical")

        toolbar = BoxLayout(size_hint=(1, None), height=52, spacing=6, padding=6)

        self.refresh_btn = Button(text="Refresh from GTALens")
        self.refresh_btn.bind(on_release=lambda *_: self.do_refresh())
        toolbar.add_widget(self.refresh_btn)

        self.calibrate_btn = Button(text="Calibrate: OFF")
        self.calibrate_btn.bind(on_release=lambda *_: self.toggle_calibrate())
        toolbar.add_widget(self.calibrate_btn)

        self.spinner = Spinner(text="1", values=[str(i) for i in range(1, 51)],
                                size_hint=(None, 1), width=70)
        self.spinner.bind(text=lambda spinner, val: setattr(self, "selected_dealer_num", int(val)))
        toolbar.add_widget(self.spinner)

        root.add_widget(toolbar)

        self.map_widget = MapWidget()
        root.add_widget(self.map_widget)

        self.status_label = Label(text=self._status_text(), size_hint=(1, None), height=30)
        root.add_widget(self.status_label)

        return root

    def _status_text(self):
        n = storage.calibrated_count()
        return f"Calibrated {n}/50 spots. Tap a pin to see its status."

    def set_status(self, text):
        self.status_label.text = text

    def toggle_calibrate(self):
        self.calibrate_mode = not self.calibrate_mode
        self.calibrate_btn.text = f"Calibrate: {'ON' if self.calibrate_mode else 'OFF'}"
        self.spinner.disabled = not self.calibrate_mode
        if self.calibrate_mode:
            self.set_status(f"Calibrate mode ON — pick a number, tap its spot on the map.")
        else:
            self.set_status(self._status_text())

    def do_refresh(self):
        self.refresh_btn.disabled = True
        self.set_status("Refreshing from GTALens...")
        threading.Thread(target=self._refresh_worker, daemon=True).start()

    def _refresh_worker(self):
        try:
            active_map = scraper.fetch_active_dealers()
            storage.apply_active_status(active_map)
            active_nums = sorted(n for n, v in active_map.items() if v)
            msg = f"Active today: {active_nums}"
        except Exception as e:
            msg = f"Refresh failed: {e}"
        Clock.schedule_once(lambda dt: self._refresh_done(msg))

    def _refresh_done(self, msg):
        self.map_widget.update_active_colors()
        self.set_status(msg)
        self.refresh_btn.disabled = False


if __name__ == "__main__":
    GTADealersApp().run()
