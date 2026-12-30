"""Persisted display choices and nearest-neighbor scaling for Caldrona Lite."""
from __future__ import annotations

import json
from math import gcd
import os
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path

LOGICAL_WIDTH = 960
LOGICAL_HEIGHT = 540
WINDOW_SIZES = (
    (640, 480), (800, 600), (960, 720), (1024, 768),
    (1152, 864), (1280, 960), (1600, 1200), (1920, 1440),
)
DEFAULT_WINDOW = (960, 720)


@dataclass(frozen=True)
class DisplayConfig:
    mode: str = "windowed"
    width: int = DEFAULT_WINDOW[0]
    height: int = DEFAULT_WINDOW[1]
    monitor_id: str = ""


@dataclass(frozen=True)
class Monitor:
    identifier: str
    name: str
    x: int
    y: int
    width: int
    height: int
    primary: bool = False


def available_monitors(screen_width: int, screen_height: int) -> tuple[Monitor, ...]:
    try:
        monitors = _windows_monitors() if os.name == "nt" else ()
    except (AttributeError, OSError, TypeError):
        monitors = ()
    return monitors or (Monitor("primary", "DISPLAY 1", 0, 0,
                                 screen_width, screen_height, True),)


def _windows_monitors() -> tuple[Monitor, ...]:
    import ctypes
    from ctypes import wintypes

    class Rect(ctypes.Structure):
        _fields_ = (("left", wintypes.LONG), ("top", wintypes.LONG),
                    ("right", wintypes.LONG), ("bottom", wintypes.LONG))

    class MonitorInfo(ctypes.Structure):
        _fields_ = (("cbSize", wintypes.DWORD), ("rcMonitor", Rect),
                    ("rcWork", Rect), ("dwFlags", wintypes.DWORD),
                    ("szDevice", wintypes.WCHAR * 32))

    callback_type = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
        ctypes.POINTER(Rect), wintypes.LPARAM,
    )
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetMonitorInfoW.argtypes = (wintypes.HMONITOR, ctypes.POINTER(MonitorInfo))
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    found = []

    def collect(handle, _dc, _rect, _data):
        info = MonitorInfo()
        info.cbSize = ctypes.sizeof(info)
        if user32.GetMonitorInfoW(handle, ctypes.byref(info)):
            bounds = info.rcMonitor
            found.append((bool(info.dwFlags & 1), info.szDevice,
                          bounds.left, bounds.top,
                          bounds.right - bounds.left, bounds.bottom - bounds.top))
        return True

    callback = callback_type(collect)
    user32.EnumDisplayMonitors.argtypes = (
        wintypes.HDC, ctypes.POINTER(Rect), callback_type, wintypes.LPARAM,
    )
    user32.EnumDisplayMonitors.restype = wintypes.BOOL
    if not user32.EnumDisplayMonitors(None, None, callback, 0):
        return ()
    found.sort(key=lambda monitor: (not monitor[0], monitor[2], monitor[3]))
    return tuple(
        Monitor(identifier, f"DISPLAY {index + 1}", x, y, width, height, primary)
        for index, (primary, identifier, x, y, width, height) in enumerate(found)
    )


def _move_window(root: tk.Tk, monitor: Monitor, width: int, height: int) -> None:
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        try:
            root.update_idletasks()
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            user32.SetWindowPos.argtypes = (
                wintypes.HWND, wintypes.HWND, wintypes.INT, wintypes.INT,
                wintypes.INT, wintypes.INT, wintypes.UINT,
            )
            user32.SetWindowPos.restype = wintypes.BOOL
            user32.GetAncestor.argtypes = (wintypes.HWND, wintypes.UINT)
            user32.GetAncestor.restype = wintypes.HWND
            child = root.winfo_id()
            window = user32.GetAncestor(child, 2) or child
            if user32.SetWindowPos(window, None, monitor.x, monitor.y,
                                   width, height, 0x0014):
                return
        except (AttributeError, OSError):
            pass
    x_offset = (f"+{monitor.x}" if monitor.x >= 0 else
                f"-{root.winfo_screenwidth() - monitor.x - width}")
    y_offset = (f"+{monitor.y}" if monitor.y >= 0 else
                f"-{root.winfo_screenheight() - monitor.y - height}")
    root.geometry(f"{width}x{height}{x_offset}{y_offset}")


def position_window(root: tk.Tk, monitor: Monitor, width: int, height: int) -> None:
    root.geometry(f"{width}x{height}")
    _move_window(root, monitor, width, height)


def configure_display_window(root: tk.Tk, monitor: Monitor, width: int, height: int,
                             fullscreen: bool = False) -> None:
    position_window(root, monitor, width, height)
    if fullscreen:
        root.attributes("-fullscreen", True)
        root.update_idletasks()
        _move_window(root, monitor, width, height)


def available_sizes(screen_width: int, screen_height: int) -> tuple[tuple[int, int], ...]:
    # Leave room for a window border and the desktop taskbar.
    sizes = tuple(size for size in WINDOW_SIZES
                  if size[0] <= screen_width - 32 and size[1] <= screen_height - 72)
    return sizes or (WINDOW_SIZES[0],)


def load_display(path: Path, sizes: tuple[tuple[int, int], ...],
                 monitors: tuple[Monitor, ...] = ()) -> DisplayConfig:
    monitor_id = ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        mode = data["mode"]
        size = (data["width"], data["height"])
        monitor_id = data.get("monitor_id", "")
        if monitors:
            selected = next((monitor for monitor in monitors
                             if monitor.identifier == monitor_id), None)
            if selected is None:
                selected = next((monitor for monitor in monitors if monitor.primary), monitors[0])
            monitor_id = selected.identifier
            valid_sizes = available_sizes(selected.width, selected.height)
        else:
            valid_sizes = sizes
        if mode in ("windowed", "fullscreen") and size in valid_sizes:
            return DisplayConfig(mode, *size, monitor_id)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    if monitors:
        selected = next((monitor for monitor in monitors if monitor.identifier == monitor_id), None)
        if selected is None:
            selected = next((monitor for monitor in monitors if monitor.primary), monitors[0])
        valid_sizes = available_sizes(selected.width, selected.height)
        monitor_id = selected.identifier
    else:
        valid_sizes = sizes
    preferred = DEFAULT_WINDOW if DEFAULT_WINDOW in valid_sizes else valid_sizes[-1]
    return DisplayConfig("windowed", *preferred, monitor_id)


def save_display(path: Path, config: DisplayConfig) -> None:
    payload = {"mode": config.mode, "width": config.width, "height": config.height,
               "monitor_id": config.monitor_id}
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def pixel_scale(outer_width: int, outer_height: int) -> int:
    """Return the largest 1/12 step that fits the internal 16:9 picture."""
    return max(1, min(outer_width * 12 // LOGICAL_WIDTH,
                      outer_height * 12 // LOGICAL_HEIGHT))


ART_GRID = 3                                    # logical pixels to one pixel of the field's art


class ChunkCache(dict):
    """The painted blocks of the map in hand. Clearing them lets their scaled copies go too."""

    def __init__(self, canvas: "ScaledCanvas") -> None:
        super().__init__()
        self.canvas = canvas

    def __setitem__(self, key: object, photo: tk.PhotoImage) -> None:
        self.canvas.on_grid(photo)              # every block of map is art drawn at three to one
        super().__setitem__(key, photo)

    def clear(self) -> None:
        for photo in self.values():
            self.canvas.forget_image(photo)
        super().clear()


class ScaledCanvas(tk.Canvas):
    """Canvas accepting 960×540 logical coordinates, including pixel images."""

    def __init__(self, master: tk.Misc, scale_units: int, **kwargs: object) -> None:
        self.scale_units = scale_units
        self._images: dict[str, tk.PhotoImage] = {}
        self._whole: set[str] = set()
        self._grid: set[str] = set()
        kwargs["width"] = LOGICAL_WIDTH * scale_units // 12
        kwargs["height"] = LOGICAL_HEIGHT * scale_units // 12
        super().__init__(master, **kwargs)

    def logical_x(self, physical: float) -> float:
        return physical * 12 / self.scale_units

    def logical_y(self, physical: float) -> float:
        return physical * 12 / self.scale_units

    def _value(self, number: float) -> int:
        return round(number * self.scale_units / 12)

    def keep_whole(self, source: tk.PhotoImage) -> None:
        """Enlarge this image by whole numbers only: a tiny icon can't spare a row at an in-between size."""
        self._whole.add(str(source))

    def on_grid(self, source: tk.PhotoImage) -> tk.PhotoImage:
        """Say that this picture is art already enlarged by three, all of it on one grid. Such a picture
        goes to the window's size in one step, several times faster than an odd size takes otherwise."""
        self._grid.add(str(source))
        return source

    def at_size(self, source: tk.PhotoImage) -> tk.PhotoImage:
        """Say that this picture was made at the window's own size, and is to be shown as it is (till forget_image)."""
        self._images[str(source)] = source
        return source

    def _image(self, source: tk.PhotoImage) -> tk.PhotoImage:
        if self.scale_units == 12:
            return source
        key = str(source)
        if key not in self._images and key in self._whole:
            self._images[key] = source.zoom(max(1, int(self.scale_units / 12 + .4)))
        if key not in self._images:
            image = tk.PhotoImage(
                master=self.master,
                width=self._value(source.width()),
                height=self._value(source.height()),
            )
            self._copy_scaled_image(source, image)
            self._images[key] = image
        return self._images[key]

    def prepare_image(self, source: tk.PhotoImage) -> None:
        """Make the scaled copy now, ahead of the moment it is shown."""
        self._image(source)

    def forget_image(self, source: tk.PhotoImage) -> None:
        """Let go of the scaled copy of a picture that won't be shown again."""
        self._images.pop(str(source), None)
        self._grid.discard(str(source))

    def refresh_image(self, source: tk.PhotoImage) -> None:
        """Refresh the scaled copy after a live photo changes its pixels."""
        cached = self._images.get(str(source))
        if cached is not None:
            self._copy_scaled_image(source, cached)

    def _copy_scaled_image(self, source, image):
        if self.scale_units % (12 // ART_GRID) == 0 and str(source) in self._grid:
            image.tk.call(image, "copy", source, "-subsample", ART_GRID, "-zoom", self.scale_units * ART_GRID // 12,
                          "-compositingrule", "set")
            return
        divisor = gcd(self.scale_units, 12)
        numerator, denominator = self.scale_units // divisor, 12 // divisor
        if denominator == 1:
            resized = source.zoom(numerator)
        elif numerator == 1:
            resized = source.subsample(denominator)
        else:
            # Preserve nearest-neighbor sampling without enlarging both axes at
            # once. A fractional fullscreen scale can have a large numerator.
            horizontal = source.zoom(numerator, 1).subsample(denominator, 1)
            resized = horizontal.zoom(1, numerator).subsample(1, denominator)
        image.tk.call(image, "copy", resized, "-from", 0, 0, image.width(), image.height(),
                      "-compositingrule", "set")

    def delete(self, *items):
        result = super().delete(*items)
        if items == ("all",):
            self._images.clear()
        return result

    def _scale_options(self, options: dict[str, object]) -> dict[str, object]:
        scaled = options.copy()
        if "image" in scaled and isinstance(scaled["image"], tk.PhotoImage):
            scaled["image"] = self._image(scaled["image"])
        if "font" in scaled and isinstance(scaled["font"], tuple):
            family, size, *rest = scaled["font"]
            # Negative sizes are pixel sizes, so a pixel font stays on its grid.
            if size < 0:
                scaled["font"] = (family, min(-8, self._value(size)), *rest)
            else:
                scaled["font"] = (family, max(8, self._value(size)), *rest)
        if "width" in scaled and isinstance(scaled["width"], (int, float)):
            scaled["width"] = max(1, self._value(scaled["width"]))
        return scaled

    def create_rectangle(self, x1, y1, x2, y2, **kwargs):
        return super().create_rectangle(*(self._value(v) for v in (x1, y1, x2, y2)),
                                        **self._scale_options(kwargs))

    def create_oval(self, x1, y1, x2, y2, **kwargs):
        return super().create_oval(*(self._value(v) for v in (x1, y1, x2, y2)),
                                   **self._scale_options(kwargs))

    def create_line(self, *coords, **kwargs):
        return super().create_line(*(self._value(v) for v in coords),
                                   **self._scale_options(kwargs))

    def create_polygon(self, *coords, **kwargs):
        return super().create_polygon(*(self._value(v) for v in coords),
                                      **self._scale_options(kwargs))

    def create_text(self, x, y, **kwargs):
        return super().create_text(self._value(x), self._value(y),
                                   **self._scale_options(kwargs))

    def create_image(self, x, y, **kwargs):
        return super().create_image(self._value(x), self._value(y),
                                    **self._scale_options(kwargs))

    def coords(self, item, *coords):
        if coords:
            return super().coords(item, *(self._value(v) for v in coords))
        return super().coords(item)

    def scroll_layer(self, item, old, new, scale):
        """Round camera endpoints, so sub-tile moves cannot accumulate display rounding error."""
        if old != new:
            dx = self._value(old[0]*scale) - self._value(new[0]*scale)
            dy = self._value(old[1]*scale) - self._value(new[1]*scale)
            super().move(item, dx, dy)

    def move(self, item, dx, dy):
        return super().move(item, self._value(dx), self._value(dy))

    def itemconfigure(self, item, cnf=None, **kwargs):
        return super().itemconfigure(item, cnf, **self._scale_options(kwargs))
