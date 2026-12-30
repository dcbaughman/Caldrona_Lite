"""Every picture in the game is whole. One wrong byte in a PNG stops Tk from loading it, and whatever was
being drawn stops halfway: onyx.png had one, so the Equip page broke for anybody wearing the Broodguard Seal."""
from pathlib import Path
import struct
import unittest
import zlib

from test_story_scenes import StoryCase

ASSETS = Path(__file__).resolve().parent / "assets"
CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def fault(data):
    """What is wrong with this PNG, or None."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return "not a PNG"
    at, pixels, kind = 8, b"", None
    while kind != b"IEND":
        if at + 12 > len(data):
            return "cut short"
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        body, check = data[at + 8:at + 8 + size], data[at + 8 + size:at + 12 + size]
        if len(check) < 4 or struct.unpack(">I", check)[0] != zlib.crc32(kind + body):
            return f"damaged {kind.decode('latin1')}"
        if kind == b"IHDR":
            width, height, depth, colour, _, _, interlaced = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            pixels += body
        at += 12 + size
    try:
        raw = zlib.decompress(pixels)
    except zlib.error as error:
        return str(error)
    row = (width * depth * CHANNELS[colour] + 7) // 8 + 1
    return None if interlaced or len(raw) == row * height else "wrong amount of picture"


class PictureTests(unittest.TestCase):
    def test_every_picture_is_whole(self):
        found = sorted(ASSETS.rglob("*.png"))
        self.assertGreater(len(found), 2000)
        self.assertEqual({str(path.relative_to(ASSETS)): why for path in found if (why := fault(path.read_bytes()))}, {})

    def test_one_wrong_byte_is_noticed(self):
        data = bytearray((ASSETS / "items" / "goods" / "onyx.png").read_bytes())
        self.assertIsNone(fault(bytes(data)))
        data[len(data) // 2] ^= 3
        self.assertIsNotNone(fault(bytes(data)))


class GearPageTests(StoryCase):
    def test_the_equip_page_draws_with_each_thing_worn(self):
        from equipment import CATALOG, SLOTS
        a, menu = self.a, self.a.game_menu
        a._toggle_game_menu()
        menu.detail = 2
        for item in CATALOG.values():
            with self.subTest(item=item.id):
                a.party[0]["equipment"] = {item.slot: item.id}
                a.gear_inventory = {item.id: 1}
                menu.equip_slot, menu.equip_focus = SLOTS.index(item.slot), "items"
                menu.equip_index = 1
                menu.draw()
                self.assertIsNotNone(menu._gear_photo(item))
                self.assertTrue(any("UP/DOWN MOVE" in a.canvas.itemcget(i, "text") for i in a.canvas.find_withtag(menu.TAG)
                                    if a.canvas.type(i) == "text"))              # the last thing on the page


if __name__ == "__main__":
    unittest.main()
