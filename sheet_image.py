"""A picture on a Tk canvas that is painted small, in memory, and enlarged by Windows as it is drawn.

Tk keeps an ordinary picture at the size it is shown at, and filling one the size of the screen takes longer than a frame.
This one is a pygame surface at the art's own size. The canvas asks for it when it draws, and one call to Windows puts it
there, every dot a whole block of pixels, however big the window is.

    sheet = Sheet(canvas, surface, dot)         dot: the window's pixels to one of the surface's, and they may be odd
    canvas.create_image(x, y, anchor="nw", image=sheet)
    sheet.changed()                             after painting on the surface

A sheet can have holes in it: give it a mask as well, black where the surface shows and white where it doesn't, with the
surface itself black there.

Only Windows has it. available() says whether this is somewhere it works; anywhere else, use a PhotoImage.
"""

import ctypes
from itertools import count
import sys

_types = {}                                             # interpreter: what it was given. Tk calls these for as long as it runs
_sheets = {}
_numbers = count(1)


class _ImageType(ctypes.Structure):
    _fields_ = [(name, ctypes.c_void_p) for name in ("name", "create", "get", "display", "free", "delete", "postscript", "next", "reserved")]


class _DCState(ctypes.Structure):
    _fields_ = [("palette", ctypes.c_void_p), ("mode", ctypes.c_int)]


class _BitmapHeader(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("width", ctypes.c_int32), ("height", ctypes.c_int32), ("planes", ctypes.c_uint16),
                ("bits", ctypes.c_uint16), ("compression", ctypes.c_uint32), ("bytes", ctypes.c_uint32), ("x", ctypes.c_int32),
                ("y", ctypes.c_int32), ("used", ctypes.c_uint32), ("important", ctypes.c_uint32), ("masks", ctypes.c_uint32 * 3)]


_P, _I = ctypes.c_void_p, ctypes.c_int
_CREATE = ctypes.CFUNCTYPE(_I, _P, ctypes.c_char_p, _I, _P, _P, _P, ctypes.POINTER(_P))
_GET = ctypes.CFUNCTYPE(_P, _P, _P)
_DISPLAY = ctypes.CFUNCTYPE(None, _P, _P, _P, _I, _I, _I, _I, _I, _I)
_FREE = ctypes.CFUNCTYPE(None, _P, _P)
_DELETE = ctypes.CFUNCTYPE(None, _P)


class _Tk:
    """What we need of Tk and of Windows, with its types."""

    def __init__(self):
        kernel = ctypes.WinDLL("kernel32")
        kernel.GetModuleHandleW.restype, kernel.GetModuleHandleW.argtypes = _P, [ctypes.c_wchar_p]
        handle = next(h for h in map(kernel.GetModuleHandleW, ("tk86t.dll", "tk86.dll")) if h)
        # Tk may call back into Python from inside these, so Python must stay locked: PyDLL, not WinDLL.
        tk = ctypes.PyDLL("tk86t.dll", handle=handle)
        self.create_type, self.image_changed = tk.Tk_CreateImageType, tk.Tk_ImageChanged
        self.create_type.restype, self.create_type.argtypes = None, [_P]
        self.image_changed.restype, self.image_changed.argtypes = None, [_P] + [_I] * 6
        self.get_dc, self.release_dc = tk.TkWinGetDrawableDC, tk.TkWinReleaseDrawableDC
        self.get_dc.restype, self.get_dc.argtypes = _P, [_P, _P, ctypes.POINTER(_DCState)]
        self.release_dc.restype, self.release_dc.argtypes = None, [_P, _P, ctypes.POINTER(_DCState)]
        gdi = ctypes.WinDLL("gdi32")
        self.mode, self.stretch = gdi.SetStretchBltMode, gdi.StretchDIBits
        self.mode.argtypes = [_P, _I]
        self.stretch.argtypes = [_P] + [_I] * 8 + [_P, _P, ctypes.c_uint, ctypes.c_uint32]
        self.stretch.restype = _I


_tk = None


def _library():
    global _tk
    if _tk is None:
        try:
            _tk = _Tk() if sys.platform == "win32" else False
        except (AttributeError, OSError, StopIteration):
            _tk = False
    return _tk


def available():
    return bool(_library())


def _create(interp, name, objc, objv, kind, master, data):
    sheet = _sheets.get(name.decode())
    if sheet is None:
        return 1
    sheet.master = master
    data[0] = sheet.number
    return 0


def _get(window, number):
    return number


def _display(number, display, drawable, image_x, image_y, width, height, x, y):
    sheet = _sheets.get(number)
    if sheet is not None and sheet.surface is not None:
        sheet._draw(display, drawable, x - image_x, y - image_y)


def _delete(number):
    """Tk has let go of it, because it was closed or because its window was."""
    sheet = _sheets.pop(number, None)
    if sheet is not None:
        _sheets.pop(sheet.name, None)
        sheet.surface = sheet.mask = sheet.master = None


_calls = (_CREATE(_create), _GET(_get), _DISPLAY(_display), _FREE(lambda number, display: None), _DELETE(_delete))


def _register(tkapp):
    address = tkapp.interpaddr()
    if address not in _types:
        kind = _ImageType(None, *(ctypes.cast(call, _P) for call in _calls), None, None, None)
        name = ctypes.create_string_buffer(b"caldronasheet")
        kind.name = ctypes.addressof(name)
        _library().create_type(ctypes.addressof(kind))
        _types[address] = kind, name


class Sheet:
    def __init__(self, canvas, surface, dot, mask=None):
        if surface.get_bitsize() != 32 or mask and (mask.get_bitsize(), mask.get_size()) != (32, surface.get_size()):
            raise ValueError("a sheet is painted at 32 bits a dot")
        self.tk, self.surface, self.mask, self.dot, self.master = canvas.tk, surface, mask, dot, None
        self.number = next(_numbers)
        self.name = f"caldronasheet{self.number}"
        w, h = surface.get_size()
        self.size = round(w * dot), round(h * dot)
        self.header = _BitmapHeader(40, surface.get_pitch() // 4, -h, 1, 32, 3, 0, 0, 0, 0, 0,
                                    (ctypes.c_uint32 * 3)(*surface.get_masks()[:3]))
        _register(self.tk)
        _sheets[self.number] = _sheets[self.name] = self
        self.tk.call("image", "create", "caldronasheet", self.name)
        self.changed()

    def __str__(self):
        return self.name

    def width(self):
        return self.size[0]

    def height(self):
        return self.size[1]

    def changed(self):
        """It has been painted on: the canvas draws it again when it next draws."""
        if self.master:
            _library().image_changed(self.master, 0, 0, *self.size, *self.size)

    def _draw(self, display, drawable, x, y):
        lib, state = _library(), _DCState()
        dc = lib.get_dc(display, drawable, ctypes.byref(state))
        lib.mode(dc, 3)                                 # whole dots, no blending
        if self.mask:
            self._put(dc, x, y, self.mask, 0x008800C6)  # cut the shape out of what is there (SRCAND)
            self._put(dc, x, y, self.surface, 0x00EE0086)       # and fill it (SRCPAINT)
        else:
            self._put(dc, x, y, self.surface, 0x00CC0020)       # SRCCOPY
        lib.release_dc(drawable, dc, ctypes.byref(state))

    def _put(self, dc, x, y, surface, how):
        buffer = surface.get_buffer()
        bits = ctypes.addressof(ctypes.c_char.from_buffer(buffer))
        _library().stretch(dc, x, y, *self.size, 0, 0, *surface.get_size(), bits, ctypes.byref(self.header), 0, how)

    def close(self):
        if self.master:
            self.tk.call("image", "delete", self.name)
