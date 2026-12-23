"""Approved base item icons: 11 missing and loot-upgrade pictures."""
import hashlib
import struct
import unittest
import zlib
from pathlib import Path

from equipment import CATALOG
from items import ANALECT_ICONS, ITEMS_DIR, MATERIAL_ICONS, analect_icon, gear_icon, item_icon, material_icon

ROOT = Path(__file__).resolve().parent

# Byte-for-byte hashes from the verified 2026-12-21 pack.
BASE_ICON_SHA256 = {
    "goods/toadstone.png": "09586c90d107d7f1d1ae6a71840ac7ab26711d9c48cf690a9382766fe8d953ca",
    "goods/quarry_analect.png": "cc1b24459f7e384539744db8f02f69b53ec53bb4439bc3449116733acf69ef1a",
    "goods/echo_analect.png": "7e8aac53db2996e1152f7ebfb87af08b5ba497a854290c0c63a05086982e9c34",
    "goods/selvar_analect.png": "43854429b4cb0521a3d432a1ca50d2bc73004f938e1ce37d1af97fa1feb6a344",
    "armor/field_guard.png": "5eadd1173f9bdc064c0d447fca40a4cf2725258f1c2670d7568da9a6e165cec6",
    "weapons/pickpocket_dirk.png": "ec30b602b1881fa1edfc653a4660b0321bdce29bc958942083d8e44c03bf2d54",
    "weapons/spellbook.png": "073dd13927349800c843a6ff20332ab595d30ac27c65d9a13d5725a83c98765f",
    "goods/spider_silk.png": "4c62b0e0f59ae38efa3a16fccff73e15d3c52c412cafebf4036d14bd4b101ce4",
    "goods/brood_silk.png": "e94a5fec9a4adc281e6d10f2195f9ce874af8674979a48f72422451f1cc73cab",
    "goods/echo_wing.png": "de33d2945e6a34e659215129404f51ba1bda86da97c170ac2ad23dc44b1dc319",
    "goods/shale_chip.png": "e341aba45b49a2593bc2376306bf67489e1c9561be6a3bf838c279a3bd68ed29",
}


def _png_size(path):
    data = Path(path).read_bytes()
    if data[1:4] != b"PNG":
        raise AssertionError(path)
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def _rgba_rows(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a png")
    pos = 8
    width = height = None
    idat = b""
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, bit, color, comp, filt, inter = struct.unpack(">IIBBBBB", chunk)
            if (bit, color, comp, filt, inter) != (8, 6, 0, 0, 0):
                raise ValueError(f"unexpected png header {(bit, color, comp, filt, inter)}")
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
    raw = zlib.decompress(idat)
    stride = width * 4
    rows = []
    index = 0
    prev = bytearray(stride)

    def _paeth(left, up, up_left):
        estimate = left + up - up_left
        da, db, dc = abs(estimate - left), abs(estimate - up), abs(estimate - up_left)
        if da <= db and da <= dc:
            return left
        return up if db <= dc else up_left

    for _y in range(height):
        filter_type = raw[index]
        index += 1
        row = bytearray(raw[index:index + stride])
        index += stride
        for x in range(stride):
            left = row[x - 4] if x >= 4 else 0
            up = prev[x]
            up_left = prev[x - 4] if x >= 4 else 0
            if filter_type == 1:
                row[x] = (row[x] + left) & 255
            elif filter_type == 2:
                row[x] = (row[x] + up) & 255
            elif filter_type == 3:
                row[x] = (row[x] + ((left + up) // 2)) & 255
            elif filter_type == 4:
                row[x] = (row[x] + _paeth(left, up, up_left)) & 255
            elif filter_type != 0:
                raise ValueError(f"bad png filter {filter_type}")
        rows.append(row)
        prev = row
    return width, height, rows


def _outer_border_alpha(rows):
    height = len(rows)
    width = len(rows[0]) // 4
    found = []
    for y in range(height):
        for x in range(width):
            if x == 0 or y == 0 or x == width - 1 or y == height - 1:
                found.append(rows[y][x * 4 + 3])
    return found


class BaseIcon20261221Tests(unittest.TestCase):
    def test_eleven_icons_are_32x32_rgba_with_clear_borders(self):
        self.assertEqual(len(BASE_ICON_SHA256), 11)
        for relative, digest in BASE_ICON_SHA256.items():
            path = ITEMS_DIR / relative
            self.assertTrue(path.is_file(), relative)
            data = path.read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n", relative)
            self.assertEqual(_png_size(path), (32, 32), relative)
            self.assertEqual(data[24], 8, relative)
            self.assertEqual(data[25], 6, relative)
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, relative)
            width, height, rows = _rgba_rows(data)
            self.assertEqual((width, height), (32, 32), relative)
            border = _outer_border_alpha(rows)
            self.assertEqual(len(border), 32 * 4 - 4, relative)
            self.assertEqual(sum(alpha != 0 for alpha in border), 0, relative)

    def test_icons_are_wired_in_items_and_equipment(self):
        self.assertEqual(MATERIAL_ICONS["Toadstone"], "goods/toadstone.png")
        self.assertEqual(material_icon("Toadstone"), ITEMS_DIR / "goods/toadstone.png")
        self.assertEqual(item_icon("Toadstone"), ITEMS_DIR / "goods/toadstone.png")
        self.assertEqual(MATERIAL_ICONS["Spider Silk"], "goods/spider_silk.png")
        self.assertEqual(MATERIAL_ICONS["Brood Silk"], "goods/brood_silk.png")
        self.assertEqual(MATERIAL_ICONS["Echo Wing"], "goods/echo_wing.png")
        self.assertEqual(MATERIAL_ICONS["Shale Chip"], "goods/shale_chip.png")
        for name, relative in (
            ("Spider Silk", "goods/spider_silk.png"),
            ("Brood Silk", "goods/brood_silk.png"),
            ("Echo Wing", "goods/echo_wing.png"),
            ("Shale Chip", "goods/shale_chip.png"),
        ):
            self.assertEqual(material_icon(name), ITEMS_DIR / relative, name)
            self.assertEqual(item_icon(name), ITEMS_DIR / relative, name)
        self.assertEqual(ANALECT_ICONS["Quarry Analect"], "goods/quarry_analect.png")
        self.assertEqual(ANALECT_ICONS["Echo Analect"], "goods/echo_analect.png")
        self.assertEqual(ANALECT_ICONS["Selvar Analect"], "goods/selvar_analect.png")
        for name, relative in ANALECT_ICONS.items():
            self.assertEqual(analect_icon(name), ITEMS_DIR / relative, name)
            self.assertEqual(item_icon(name), ITEMS_DIR / relative, name)
        self.assertEqual(CATALOG["field_guard"].icon, "armor/field_guard.png")
        self.assertEqual(gear_icon(CATALOG["field_guard"]), ITEMS_DIR / "armor/field_guard.png")
        self.assertEqual(CATALOG["pickpocket_dirk"].icon, "weapons/pickpocket_dirk.png")
        self.assertEqual(gear_icon(CATALOG["pickpocket_dirk"]), ITEMS_DIR / "weapons/pickpocket_dirk.png")
        self.assertEqual(CATALOG["spellbook"].icon, "weapons/spellbook.png")
        self.assertEqual(gear_icon(CATALOG["spellbook"]), ITEMS_DIR / "weapons/spellbook.png")


if __name__ == "__main__":
    unittest.main()
