# Windehus portraits and Astral Sync artwork

The four new character portraits and four transparent stone masters were made with the built-in ImageGen tool. For each image, the shared prompt is followed by its subject. The character walk cycles are drawn separately, on the native grid in `prepare_field_cast.py`.

## Windehus portraits

The game loads each 128 × 128 portrait from `assets/portraits/cast/`. Use `import_townsfolk.py` to bring a new master into this palette and size. The reference filenames below use the same folder.

### Shared portrait prompt

> Use case: style-transfer. Adapt these original Windehus dialogue portraits for a new NPC in the SAME original retro JRPG. Reference images are the exact portrait template, art style, resolution and inking to match. Replace the character and clothing entirely with the person described below. The final image is ONE square full bleed game portrait. Preserve the flat uniform #007E80 teal background, absolutely plain teal up to the outer edges. Same tightly cropped head and shoulders, three-quarter view toward the viewer's RIGHT, crown near the TOP edge, chin at about 65% height, both shoulders run off bottom edge, readable eyes on the upper third. Big expressive face. Leave a little clean teal space on either side of the head. Use native 128 by 128 chunky detailed 16-bit pixel art enlarged by nearest neighbour, dark plum-black 1px silhouette and crisp, stair-stepped internal ink lines, warm peach and brick shadows, upper left light, bold grouped pixels, old fantasy RPG character design. Strictly match the reference portraits' scale, rich warm colours, shapes and graphic rendering. No gradient, no soft shadows on background, no large margins, no frame, text, letters, labels, logos, other people or UI.

### Nessa · `shepherd.png`

The style references were `cheesemonger.png`, `innkeep.png`, `sentry.png`.

> New character: Nessa, the sheep-bird keeper, a broad-shouldered woman of 32 with warm brown skin, intense hazel eyes, black wavy hair held up in a high ponytail with a red ribbon. A few windswept curls. Cream curly fleece mantle on her shoulders, deep spruce green wool tunic with a vermilion neckerchief. An alert, amused and knowing half smile, one eyebrow raised.

### Birk · `millhand.png`

The style references were `greengrocer.png`, `sentry.png`, `child.png`.

> New character: Birk, a lanky, earnest young mill hand aged 21 with a long nose, tan freckled skin and short tousled flax-blond hair sticking out beneath a floppy, folded, dusty indigo-blue work cap, with two stray wisps of wheat tucked into the side. A flour smudge on the cheek, blue-grey eyes looking to the right, curious, cheerful slightly crooked grin. Rolled ivory linen work shirt and broad ochre-brown apron straps with brass rivets.

### Maud · `seamstress.png`

The style references were `neighbour.png`, `elder.png`, `baker.png`.

> New character: Maud, an elderly female seamstress, lean and very alert, warm olive skin with expressive wrinkles, steel grey hair in a high tidy bun secured with two golden pins, round brass wire-rim spectacles worn low on her nose. Rose pink blouse, aubergine wool shawl embroidered on the hem with coral and gold stitches. With a wry, sharp-eyed smile she looks over her spectacles to the right.

### Jory · `fiddler.png`

The style references were `sentry.png`, `cheesemonger.png`, `greengrocer.png`.

> New character: Jory, a cheerful roving fiddler aged 40, dark chestnut brown skin, high cheekbones and a wide mischievous grin, a small pointed black goatee and tight short black curls under a soft tilted garnet red beret with a small upright ochre feather. Wearing a mustard gold scarf and dark mulberry doublet with gold trim and lacing. Keep the doublet and its gold lacing visible. No instrument or hands.

## Astral Sync

The transparent sources in `assets/astral/sources/` are used only during the build. Run `python prepare_sync.py` with the project interpreter to build the cards, silhouettes and three lighting frames per stone in `assets/astral/`. Each card uses its native 64 × 64 canvas. The visible art is 52–56 pixels high including the one-pixel outline. The two broader stones are a little shorter to balance their visual weight.

### Shared stone prompt

> Use case: stylized-concept. One standalone crystalline relic ITEM ICON for the Sync menu of the original fantasy pixel JRPG Caldrona. Make it beautiful and instantly legible at 56 pixels tall. TRANSPARENT BACKGROUND. Square canvas. EXACTLY ONE floating stone. Draw an expressive shape with confident exaggerated planes like a masterfully hand-pixelled legendary 16-bit inventory icon. Clean chunky hard-edged pixel clusters, rich deep shadows, luminous saturated midtones, selective one-pixel glints, thin deep midnight near-black silhouette outline and occasional sharp pale rim light inside. A single distinct luminous focal motif in the center of the body. Top left light. Full frontal slight three quarter view of the facets. Almost fills a square: between 80 and 95% as wide as tall. The entire stone is fully in frame surrounded by transparent space, centered, no base and no background. Authentic low-resolution pixel art enlarged with nearest neighbour. All effects stay attached to the jewel. No external rays, no floating particles, no words, no texture on background, no shadow, no glow outside the outline, no landscape scene, no UI frame, no stand, no hands or character. Avoid soft rendering, 3D render, realism, thick outlines, noisy dithering, distracting fine detail. This is a magical gemstone, no jewelry loops or pendant clasp.

### Ondastela · `ondastela.png`

> ONDASTELA, THE WAVE STAR. Body of this sacred single gemstone is a plump sapphire-blue faceted water droplet with a gently swept tall tip curving to the right, a rounded broad lower body tapering to a very small point below. A dazzling four-point silver white star shines through the deep cobalt center of the glass. A crest of clear vivid turquoise water curls around its lower left flank into a wave, partly in front of the lower third of the stone, with ivory seafoam tips and two fine antique gold sea-scroll accents. Luminous azure blue, sapphire and ocean teal, pale aqua facets. The blue jewel is the unmistakable main mass. The wave and star belong to the stone, keep this one compact icon.

### Noktakoro · `noktakoro.png`

> NOKTAKORO, THE HEART OF NIGHT. An ominous nearly black obsidian heart of night crystal with two sharp uneven gothic spires, one short left and one tall right, cut into a single broad compact jagged shard with a pointed lower tip. Velvet black flat gleaming facets inside a vivid violet and lilac rim of light. Within it, a tiny black eclipse with a brilliantly luminous magenta-violet crescent of light hugging its edge, and two splitting bright fine violet veins within the gem. A few thin opalescent lavender spider silk strands fixed to the two peaks sag between them, sweep across its lower third and bridge the side facets, one tiny pearl of dew. Haunted, dark, beautiful. Very strong readable purple highlights and crisp reflections on this black glass so it really stands out on a navy in-game menu. No spider, no face.

### Senbranka · `senbranka.png`

> SENBRANKA, WITHOUT FRACTURE. A perfectly unbroken, mirrored tall WHITE crystal of pure alabaster light, carved as a hexagonal double terminated crystal prism with pointed pyramidal top and bottom, broad central flat faces. Pure snow-white and iridescent pearl, shadow planes in ice blue, lilac and steel, and luminous pale gold reflections. The center holds a fine vertical beam and a single brilliant gold four-point star like a narrow upright sword of light. One beautifully beveled POLISHED GOLD HALO ORBIT like an unbroken elliptical ring, seen in perspective around the middle of the gem. The ring passes BEHIND the stone on top, sweeping IN FRONT of the gem at the lower third. The halo has a thin darker amber undersurface and bright glint on the left. The whole ring visible. Serene, radiant. White jewel should be massive, broad, clear silhouette. No wings, absolutely no cracks, damage, extra rings or stray pieces.

### Granina · `granina.png`

> GRANINA, THE RED CALL STONE. One forbidden, deep blood-red faceted glass crystal orb, compact near-round octagonal ruby body with a slightly raised asymmetrical top and an angular base. A vision trapped INSIDE the transparent red glass, the very clear iconic silhouette of a single BLACK jagged basalt mountain peak with smaller ridges silhouetted against a fiery glowing red-orange core, like a tiny mountain in a red storm. Intense red refracted light from inside the mountain. A few molten orange veins branch from the core into the very thick red outer facets. Selective sharp pink and warm ivory glints. Dark garnet and saturated crimson cardinal red outer glass contrasts strongly with the amber heart. Two very small dark wrought iron clamps with gold rivets hug opposite lower corners. Keep the central mountain bold, prominent and readable at icon scale. No open top, no flames outside the glass, no smoke, no stand, no scene around the jewel.
