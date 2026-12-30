"""Polished v27-v45 item icons synced into assets/items."""
import hashlib
import unittest
from pathlib import Path

from equipment import CATALOG
from items import ITEMS_DIR, MATERIAL_ICONS, SUPPLY_ICONS, gear_icon, item_icon, material_icon, supply_icon
from loot import BAZAAR_MATERIALS

# Byte-for-byte hashes from the verified polished pack.
POLISHED_SHA256 = {
    "armor/blue_robe.png": "275f261a93a1a32bbcc6348b308fa67169dff32a7034dca2dffa4dbcf48de03d",
    "armor/chainmail.png": "976a144ec6782bb43bc915d776d5a855f4eb86031037485df9fd3e59fa21a31c",
    "armor/leather_jerkin.png": "9c915ec45261ff5bc82f40be0a399300c833170849e369bad86ad52a68655fb8",
    "armor/linen_vest.png": "5ae67335f744102e6089afca71e0412194966d6078c799634806515061f9e676",
    "armor/padded_gambeson.png": "b4cfc6a78069c09ddaf28fcdb21abfa263c905d5bf23b95e13d7e76b951117a2",
    "armor/red_robe.png": "eeb31aced0b789b3de96afa985d626d8264390ca04f80df11c59424982be00fc",
    "armor/steel_cuirass.png": "efccb2bf827e3769c4708b63aa16c00ca1fd32c45d200eac9150baea351c10f7",
    "armor/sunsteel_plate.png": "042006dae438d93f03de7086c2d2a6279dbba10eef4395c3c979abf3cfad9b95",
    "armor/tiger_garb.png": "cf7b6c9bb011a695954163ea1924521271967d1d84b52ae8ec8ee9fe9a3dba98",
    "armor/traveler_tunic.png": "617fa50104e39448ac7d86a77b195811302013a67b9a91f783c9c343986ae107",
    "food/blueberries.png": "3b9aca792dc8e20653b69a2ca515d6677144189c14359ad2a3a7f2118583d3bd",
    "food/cabbage.png": "bb18f0407a01d5212ffcdbc1db395b8124477c16b32b8ba31f9b45b378903e8e",
    "food/carrot.png": "746e3a31d5de428090b2b42eb9b796c75b57d7b8740b42c2b6ca9c5cfa4c76fd",
    "food/citrus_juice.png": "c238cd42e3cbfddc8f31674c20e9cace72ae6bb21edbc2cc2d5d8b4ad74a9c43",
    "food/corn.png": "cf0c99e67cc4c3b5e5c6a5e4d65ec4e12b33023b36a09959eafa5d95ac6700de",
    "food/grapes.png": "ffaac9fbe1d1f2df9e8873818661582acab2eb77a86d279e6d9d5da3afb05d1e",
    "food/green_apple.png": "aa8efe20442cfdfe55b6be6b0678ef24f0d244532d0c5c6c47af765f9a3e1ebc",
    "food/herbal_tea.png": "cfc827f97be57adb150f7aee0919125f1599605d79315b3b4b0c9d30f49a96d1",
    "food/honey_jar.png": "67b25bb0a2cd1bb1347300808e75d5037317e34b3e14c47ae8aae8adada74a55",
    "food/lemon.png": "8982d26ede7358805bc9584140fbbf02f78425c19b2073e2e82bfff4d1cded8a",
    "food/milk_bottle.png": "0ab2e5f093baeffabcc45266156f1723413de83ddadcb29382202177c09b7560",
    "food/mug_of_ale.png": "b55ab4842c5aa3bacb45b40d4d3dbf3d9a806ec6a86138871e89e43f9488831d",
    "food/pear.png": "ffcbe9804aaf1e5d2a08edc48ca67f5d110f120610b562e15ce95f5ce7d01535",
    "food/pumpkin.png": "1f51da89cdb8a8dee5a407adf54155d58173b5be0bd6d463b9aed0d4ce1cadab",
    "food/red_apple.png": "907f054a2057b83c68b83dae1cf323deb9058f127ba233cedd2e05223e809809",
    "food/red_wine.png": "bb3deca91986852b62b1dd95afcf28fbe1025c313e55e2b39fc539783d464bb0",
    "food/strawberries.png": "0c5bbdc69eb64dd02551c221cb93102812e255801c836e47bfe75fbb035be8e5",
    "goods/autumn_oak_wood.png": "81dcf8f8967e0944b6bde490d722d8d513dec3880daa18582c8264569cc1f2a3",
    "goods/birch_wood.png": "210937fc328238782e141b6de9043b5eb5583d37c535b3892204f8f3fba8b3fd",
    "goods/bone.png": "c83927ec0e4cd29b78ac1bdfb26fdfd987b794fe1284b03a7c57ac75d7206d22",
    "goods/brass_key.png": "b2a7537f2051b1c32536f98a0dd8a7bd15820d7258dc5d5b41adb2ea9a1ea6eb",
    "goods/candle.png": "bfa12b60570087af5ebe7118af47f66a7b680783968abe76398197d164e6216e",
    "goods/cloth_sack.png": "81a568f031f192f1fae5bf5e8ca9cf3c0c900cdbf0d1a3a90e850fbe38a10664",
    "goods/coal.png": "eb4365d1e1687fecbf100b71308f732b549af6d68ff0122f171dae08b5f9a49a",
    "goods/compass.png": "9784aed409778f4c781ceaea7d8d016bbd355c96a7013531adf30c11ee4190e9",
    "goods/copper_ingot.png": "0ea43f97fee60db83a451aba7df620e85947f4751b1e6474c5859d1e1a655d3d",
    "goods/copper_ore.png": "8ce1dffac71c30693feb3df5727c51d7a630256870605ee317d6c085caf33a7c",
    "goods/crystal_shard.png": "84fcf8c43b9ca5981631fcc020dbce49e830799ad0a0f3287ad84381c702d1eb",
    "goods/ember_core.png": "55b0db8293d389eb2d10721b1cf7798266d371266e4f39123c485e9efaddc3be",
    "goods/feather.png": "e8a7329173080fc510a733fbcf54ef9fcabf56a38dc42213a0fedf902b804e53",
    "goods/field_bandages.png": "9db669a161d92f3b099a06240ca421b95886bce427ae98f3b89f411cff94ce68",
    "goods/fishing_bait.png": "b932087bc98db9dd45c5ff6b99e8f76cfbfd2ed048afc561d9592ce60b6a3046",
    "goods/fishing_rod.png": "02664d34eec09ca6968b28b0439a33dbc86293ae11b074c1771487519ef573be",
    "goods/glass_vial_empty.png": "f068489dd145ba833f2859488efaff47f86e2c96643cb671d971ec04345dcd28",
    "goods/gold_ingot.png": "f58c4d22d9a49b9656961712fe438eb913a1dcddc9064ed916c10ff27b066e8c",
    "goods/gold_key.png": "ddbfce5de0888292bd10049f888829f348a3df6a9d194ed7b758a7b507df262a",
    "goods/gold_ore.png": "f09bf84e4512c71c16258cc7b0f82a2c63952acbeb1c31102965a5ca5fbe0e98",
    "goods/herb_bundle.png": "1773dce5130ffb8dfa42027312d2a81875e5d8abef642754fbf0febeef385473",
    "goods/hourglass.png": "49be5eb57d9d2faa51e1dc755d0daadc62ab75c5f024cf4e3d0b49dbbe1dc8a7",
    "goods/iron_ingot.png": "d214d2ef1507a9be562623298069824448d9a7e829df40fd363abcf5df7fc8e7",
    "goods/iron_key.png": "b321e4d4d2341a62f60a1fd6534fdb98b54de07a28279a232bf518a579e5a696",
    "goods/iron_ore.png": "c739d4da48a216bf849f976cddafbccc3c02f9c8e799e88032daaf510b5253ae",
    "goods/iron_rivets.png": "f57a4b632d7c60ca08778f8dfbe4341ace89738e82bd79dbff8535b65cecd507",
    "goods/lantern.png": "141207a3514284637594db2579d6df698b8cccd2810207176745b7d7cab3f216",
    "goods/leather_pack.png": "f653059cc11983f512fa1f8cb47606c01559b09d65b647e37e63c36e8de97478",
    "goods/leather_strips.png": "aa7ab2b7f9a2c19832e9df7b8be358c2046eecca559f2d162b95fb358df78c5e",
    "goods/linen_thread.png": "5f8a3e2e5fc9d3fc8bf6964278197efc682c889f68378344284634775a496f3d",
    "goods/monster_fang.png": "4e3b41fa3d7559133567e956e258defbf93a18df5de38aa1b86ef0c611de330a",
    "goods/moonpetal.png": "515c471e8fe5bfafcf8fbf565d89f4167e126dc35a0ecdeec6119705201933d8",
    "goods/music_box.png": "d2f5c7cad18f089be07009b7117d8b5b7aecaccacdfa3ab978f2ef343ccb868e",
    "goods/oak_wood.png": "99c748b454a4883ff400a5d0c79037c4790fc3c2ce567652c8defe498e84e680",
    "goods/pickaxe.png": "db61c4cbebb570fb24bf48235fb08ce36cdeb92cee69b8640466c19a0931c609",
    "goods/pine_wood.png": "7634fa6869cec52b176443af81dcaae46891f7d54d1acdeb1949cf246a8f6ac7",
    "goods/rope_coil.png": "fc1c09d824cd8e8c3bcfa3cfbfe04c0e7d29611884a8827dff05306715fe0b1c",
    "goods/rune_key.png": "691ff5fe385b2dd6e90ffcc9ac6f4f29ffd8ebb32061692fd3274084dfbbef70",
    "goods/seed_pouch.png": "6af73dd962c4eb8263c04137e6d84978aa071e5e9cb02cd1310366269054a058",
    "goods/silver_ingot.png": "ad418176b2459a309fc89bb980a37c27bcc24758f17c0cfe36b2983212bfb8bf",
    "goods/silver_ore.png": "367393527d90643cb517f9c3807cd756cbd521f9e733e1975abe7589872f9ca7",
    "goods/slime_gel.png": "78ea8c2aa447c04d9f5389e128314546a786c68b641749001e1276ab697dcedf",
    "goods/sunsteel_ingot.png": "6c97ad7707707f3dbe90bee5bb5b7a8414ffe9ac12f38d1cc480b07f12d1df86",
    "goods/sunstone_ore.png": "640f41e175991578f39b6e17e4f610dfbacd975f5f6b6f51a038be7d022c82cd",
    "goods/torch.png": "d538c8af937fda13c2791201d7b078ac8a1c19900ed1f532089b0b900c32b90b",
    "goods/waterskin.png": "41c0e27d234042590507db98962a78840a9fd2361ad3071df94a69fdcf6acaa3",
    "goods/wolf_pelt.png": "e51b71755da2420d863d9c39fb8c8ab08755b7825cc070119ea201acb244f9d8",
    "goods/world_map.png": "1075141b16507b9523d3084149ec988be8eb1b2d7093d9b9a3b204d6f45ee7f8",
    "potions/antidote_potion.png": "79097aa31654b3fc63e25b67a810af5e0f654840825519ebf6976f5c15f5cb21",
    "potions/charm_potion.png": "bcc924b05d47123fb63450a12702075fc9b670724322438c9e00225409404cc7",
    "potions/clarity_potion.png": "178c7227c4d51980a467d151e48a75bf0615e7f40e270bf146f41bdcbff0ae77",
    "potions/elixir_antidote.png": "a626be241725193b29324a85909cc9ae6d187190663083d569d18374a3445d99",
    "potions/elixir_charm.png": "c2c0012d70f235d5c4d0fe73243173ed7f6bf0ffe8ca96679451ff2fe8e51576",
    "potions/elixir_clarity.png": "d836b497cf8f3e3bef0a4e270fb2fd3b8c66e8449c1a0ac7bf43406cb3fac2c0",
    "potions/elixir_ember.png": "05f354ecc0b2cab2db9d2050b4c0729a4f0b4b25a00bb890044490c98153f677",
    "potions/elixir_health.png": "7df0ff93799246aec991792ff91086ad1001a9ed084e7080123482f9b4dec940",
    "potions/elixir_mana.png": "b2ded30f7599cbb83af2c83941923c45974de216d280575ecebfcd6acdb069d9",
    "potions/elixir_night_ward.png": "d02dc6ff8ec3263969f7e75b0484d8e70b6ba920be2318ac58258ac9da37f1bf",
    "potions/elixir_vigor.png": "c387570d2ec1727cbc574a220fd3dcf79d9825c97a8038a920c68212223f3309",
    "potions/ember_potion.png": "d472f137912d0028dd4d4e171c0065f20f8daa5ad7f7a67d09fc6560798f21f3",
    "potions/greater_antidote_potion.png": "c320bacc5f3f9dace85a18e60a4364c56cc91453dd735dd733f25e4c3945f78d",
    "potions/greater_charm_potion.png": "468e16ec7ab72bc9309370fefd3aab6e5b00b66dace837e53741f53597cf83ed",
    "potions/greater_clarity_potion.png": "203685cca496456df5727ca2759f273a56c823507522d06dc4db3d82eee0f45c",
    "potions/greater_ember_potion.png": "5413d0d7953cb8b942697ebc81210a26be44c7eaed71d381efc1ddb3d76f5a71",
    "potions/greater_health_potion.png": "7f7d4c5c8944db7892a263070b6c672aa6c7cc89ffa678b836f2f78e9b5829ba",
    "potions/greater_mana_potion.png": "262e556751b062cdbe930994b663823391a7fd38a5ac4e95a4a596e7d5f8e000",
    "potions/greater_night_ward_potion.png": "63698c9c36241ee1bc5ac32eb65f9c4e0de5c2bdc80b2528cbd8f42448617d2d",
    "potions/greater_vigor_potion.png": "c854b6ffeeaebefd4eb4f6f8cd9df9d20fac6b1d8867efd6e1549c3455db1855",
    "potions/health_potion.png": "6f04b5a5ae5931bbf0d8fe67e0ab1c000126df74bd2410c480b8bf4dd9170f71",
    "potions/mana_potion.png": "e1cf90eeb7378c8703499163edc4b036cc9cfb0d557e1034041f56f27f41274a",
    "potions/minor_antidote_potion.png": "e5f375608eb1c182b73bd5744dd6a667fc088c569354fc28e4638c52635dd11d",
    "potions/minor_charm_potion.png": "2e4df38ae9fc08165a59738481894ea2a0ede0d0e84b304957002578d67aab0a",
    "potions/minor_clarity_potion.png": "0288414bc244134a0000b7e84fd265d2de4924a3e0db9637e8b2f4e7795f5168",
    "potions/minor_ember_potion.png": "96d878d67b0214a4855f01806664d71da65b1294ddedbbcbdcd09e357b7a97ae",
    "potions/minor_health_potion.png": "9ecb512d41d488382f2508cba3ba4a2d9ddadbcb3f625cc383cfe5415ae9cdaf",
    "potions/minor_mana_potion.png": "f5a83a0d96daf7fde29453352af089aedc01b09fa5b2e5921713c523d6d6d241",
    "potions/minor_night_ward_potion.png": "26c411bdc52cfaa52f18a8cc82ce46eb3c7e3d25cdf8a5d8008c81a886c958e0",
    "potions/minor_vigor_potion.png": "b3e81c12064783490adf573935a094769c80d1ffdccf7fb99d923abb4c6c7806",
    "potions/night_ward_potion.png": "89bd13e8d3885acc290d13868faf16047a586520d91b17cc5f9b2fa0c479a394",
    "potions/vigor_potion.png": "c44666a4cb669385811634264f26fc01241afe9b1bcfc7e9dfd10709b3b2e410",
}


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _png_size(path):
    data = Path(path).read_bytes()
    if data[1:4] != b"PNG":
        raise AssertionError(path)
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


class PolishedItemIconTests(unittest.TestCase):
    def test_pack_icons_are_copied_byte_for_byte(self):
        self.assertEqual(len(POLISHED_SHA256), 107)
        for relative, digest in POLISHED_SHA256.items():
            path = ITEMS_DIR / relative
            self.assertTrue(path.is_file(), relative)
            self.assertEqual(_png_size(path), (32, 32), relative)
            self.assertEqual(_sha256(path), digest, relative)

    def test_wired_supplies_materials_and_quarry_mantle(self):
        self.assertEqual(supply_icon("Potion"), ITEMS_DIR / "potions/health_potion.png")
        self.assertEqual(supply_icon("Ether"), ITEMS_DIR / "potions/mana_potion.png")
        self.assertEqual(supply_icon("Remedy"), ITEMS_DIR / "potions/antidote_potion.png")
        self.assertEqual(supply_icon("Pitch Torch"), ITEMS_DIR / "goods/torch.png")
        self.assertEqual(_sha256(supply_icon("Potion")), POLISHED_SHA256["potions/health_potion.png"])
        self.assertEqual(_sha256(supply_icon("Ether")), POLISHED_SHA256["potions/mana_potion.png"])
        self.assertEqual(_sha256(supply_icon("Remedy")), POLISHED_SHA256["potions/antidote_potion.png"])
        self.assertEqual(_sha256(supply_icon("Pitch Torch")), POLISHED_SHA256["goods/torch.png"])
        self.assertTrue(set(BAZAAR_MATERIALS) <= set(MATERIAL_ICONS))
        self.assertEqual(MATERIAL_ICONS["Spider Silk"], "goods/spider_silk.png")
        self.assertEqual(MATERIAL_ICONS["Echo Wing"], "goods/echo_wing.png")
        self.assertEqual(MATERIAL_ICONS["Shale Chip"], "goods/shale_chip.png")
        self.assertEqual(MATERIAL_ICONS["Brood Silk"], "goods/brood_silk.png")
        for name in BAZAAR_MATERIALS:
            path = material_icon(name)
            self.assertIsNotNone(path, name)
            self.assertEqual(_png_size(path), (32, 32), name)
            self.assertEqual(item_icon(name), path)
        mantle = CATALOG["quarry_mantle"]
        self.assertEqual(mantle.icon, "armor/quarry_mantle.png")
        self.assertEqual(_sha256(gear_icon(mantle)), "435251439791ec61d403112beafae759ca486766d72fd8c8d1bea60e2f5809d8")
        silk = CATALOG["silkweave_coat"]
        self.assertEqual(silk.icon, "armor/silkweave_coat.png")
        self.assertEqual(_sha256(gear_icon(silk)), "a8b75b9c21bfd6837c18960067c7004728b82e1cb76b6b928d95aa7feb2f5005")
        # Starting-gear pictures stay the approved files; the pack has no replacements.
        self.assertEqual(CATALOG["leather_vest"].icon, "armor/leather_vest.png")
        self.assertEqual(CATALOG["quarry_coat"].icon, "armor/quarry_coat.png")
        self.assertNotIn("leather_vest.png", {Path(k).name for k in POLISHED_SHA256})

    def test_stored_only_icons_stay_out_of_supply_and_material_tables(self):
        wired = set(SUPPLY_ICONS.values()) | set(MATERIAL_ICONS.values()) | {
            CATALOG["quarry_mantle"].icon, CATALOG["silkweave_coat"].icon,
        }
        stored = [rel for rel in POLISHED_SHA256 if rel not in wired]
        self.assertGreater(len(stored), 50)
        for relative in stored:
            self.assertTrue((ITEMS_DIR / relative).is_file(), relative)


if __name__ == "__main__":
    unittest.main()
