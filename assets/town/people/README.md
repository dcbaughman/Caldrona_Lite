# People for Windehus

13 people have a place in town or on the road out of it, a reason to be there and things to say. Nobody appears until their picture is in the game, so they can come one at a time, in any order. Those marked *in the game* already have a sprite.

1. In your generator, attach `style-reference.png` from this folder and paste a sprite prompt from below.
2. Save the result in this folder under the name given, such as `smith.png`.
3. From the project folder, run `.venv-py312\Scripts\python.exe import_townsfolk.py`, then look at `preview.png` here. It says in plain words if a picture can't be used, and why.
4. Close and reopen the game.

Portraits are optional: without one, they talk with no picture. For a portrait, attach `assets/portraits/cast/merren.png` or `korward.png` as the reference, and save it as `smith-portrait.png`.

A transparent background works as well as magenta. If a generator prefers whole walking sheets, those work too: four rows (down, left, right, up) of 3, 4 or 9 poses.

| Save as | Who | Where they stand | Sprite |
|---|---|---|---|
| `innkeep.png` | Odile | by the stairs in the inn | in the game |
| `bartender.png` | Bram | behind the bar in the inn | in the game |
| `smith.png` | Harl | behind the counter at the weaponsmith's | wanted (a stand-in serves until then) |
| `shopkeeper_f.png` | Brisa | behind the counter at the armourer's | in the game |
| `shopkeeper_m.png` | Pell | behind the counter in General Goods | in the game |
| `quest_giver.png` | Orrin | on the square, by the well | in the game |
| `greengrocer.png` | Corin | by the red stall | wanted |
| `cheesemonger.png` | Sela | by the blue stall | wanted |
| `neighbour.png` | Bett | at the well | wanted |
| `elder.png` | Old Tam | beside the bench on the square | wanted |
| `baker.png` | Hanne | by her flour sacks, on the bakery's step | wanted |
| `child.png` | Wick | watching the sheep-birds through the fence | wanted |
| `fenn.png` | Fenn | at his bench on the towpath, across from the port's steam crane | in the game |

## Harl

Sprite, `smith.png`:

```text
Create one sprite sheet of a single character for an existing 16-bit JRPG. The attached image is the STYLE REFERENCE only: match its pixel size, chibi proportions (the head is about half of the height), near-black outline one pixel thick, small square colour clusters and limited palette, but draw a new person. Show the SAME character exactly three times in one row, evenly spaced, all the same height, standing still with arms at their sides: first facing the viewer, then in full profile facing LEFT, then seen from behind. The character is a heavy-shouldered man of about forty, cropped black hair, thick black beard, bare forearms, a scorched brown leather apron over a dark grey shirt. Design it as a native sprite 16 pixels wide and 24 pixels tall, enlarged with nearest-neighbour. No gradients, no anti-aliasing, no ground, no shadow, no text, no extra poses. Flat plain magenta #FF00FF background, with clear empty space round each figure.
```

Portrait, `smith-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a heavy-shouldered man of about forty, cropped black hair, thick black beard, bare forearms, a scorched brown leather apron over a dark grey shirt. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Corin

Sprite, `greengrocer.png`:

```text
Create one sprite sheet of a single character for an existing 16-bit JRPG. The attached image is the STYLE REFERENCE only: match its pixel size, chibi proportions (the head is about half of the height), near-black outline one pixel thick, small square colour clusters and limited palette, but draw a new person. Show the SAME character exactly three times in one row, evenly spaced, all the same height, standing still with arms at their sides: first facing the viewer, then in full profile facing LEFT, then seen from behind. The character is a cheerful young man of about twenty-five, curly brown hair, freckles, a straw hat pushed back, a leaf-green shirt and a tan apron. Design it as a native sprite 16 pixels wide and 24 pixels tall, enlarged with nearest-neighbour. No gradients, no anti-aliasing, no ground, no shadow, no text, no extra poses. Flat plain magenta #FF00FF background, with clear empty space round each figure.
```

Portrait, `greengrocer-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a cheerful young man of about twenty-five, curly brown hair, freckles, a straw hat pushed back, a leaf-green shirt and a tan apron. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Sela

Sprite, `cheesemonger.png`:

```text
Create one sprite sheet of a single character for an existing 16-bit JRPG. The attached image is the STYLE REFERENCE only: match its pixel size, chibi proportions (the head is about half of the height), near-black outline one pixel thick, small square colour clusters and limited palette, but draw a new person. Show the SAME character exactly three times in one row, evenly spaced, all the same height, standing still with arms at their sides: first facing the viewer, then in full profile facing LEFT, then seen from behind. The character is a dark-skinned woman of about thirty, black hair in a long braid, a sky-blue headscarf and dress, a white apron, gold hoop earrings. Design it as a native sprite 16 pixels wide and 24 pixels tall, enlarged with nearest-neighbour. No gradients, no anti-aliasing, no ground, no shadow, no text, no extra poses. Flat plain magenta #FF00FF background, with clear empty space round each figure.
```

Portrait, `cheesemonger-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a dark-skinned woman of about thirty, black hair in a long braid, a sky-blue headscarf and dress, a white apron, gold hoop earrings. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Bett

Sprite, `neighbour.png`:

```text
Create one sprite sheet of a single character for an existing 16-bit JRPG. The attached image is the STYLE REFERENCE only: match its pixel size, chibi proportions (the head is about half of the height), near-black outline one pixel thick, small square colour clusters and limited palette, but draw a new person. Show the SAME character exactly three times in one row, evenly spaced, all the same height, standing still with arms at their sides: first facing the viewer, then in full profile facing LEFT, then seen from behind. The character is a tired, kind woman of about forty, sandy hair in a loose bun, a faded lavender dress, a grey shawl. Design it as a native sprite 16 pixels wide and 24 pixels tall, enlarged with nearest-neighbour. No gradients, no anti-aliasing, no ground, no shadow, no text, no extra poses. Flat plain magenta #FF00FF background, with clear empty space round each figure.
```

Portrait, `neighbour-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a tired, kind woman of about forty, sandy hair in a loose bun, a faded lavender dress, a grey shawl. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Old Tam

Sprite, `elder.png`:

```text
Create one sprite sheet of a single character for an existing 16-bit JRPG. The attached image is the STYLE REFERENCE only: match its pixel size, chibi proportions (the head is about half of the height), near-black outline one pixel thick, small square colour clusters and limited palette, but draw a new person. Show the SAME character exactly three times in one row, evenly spaced, all the same height, standing still with arms at their sides: first facing the viewer, then in full profile facing LEFT, then seen from behind. The character is a very old, stooped man, long white moustache, a flat grey cap, a patched moss-green coat, a wooden walking stick. Design it as a native sprite 16 pixels wide and 24 pixels tall, enlarged with nearest-neighbour. No gradients, no anti-aliasing, no ground, no shadow, no text, no extra poses. Flat plain magenta #FF00FF background, with clear empty space round each figure.
```

Portrait, `elder-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a very old, stooped man, long white moustache, a flat grey cap, a patched moss-green coat, a wooden walking stick. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Hanne

Sprite, `baker.png`:

```text
Create one sprite sheet of a single character for an existing 16-bit JRPG. The attached image is the STYLE REFERENCE only: match its pixel size, chibi proportions (the head is about half of the height), near-black outline one pixel thick, small square colour clusters and limited palette, but draw a new person. Show the SAME character exactly three times in one row, evenly spaced, all the same height, standing still with arms at their sides: first facing the viewer, then in full profile facing LEFT, then seen from behind. The character is a round, rosy woman of about forty-five, blonde hair under a white baker's cap, flour on her cheeks, a white smock over a terracotta skirt. Design it as a native sprite 16 pixels wide and 24 pixels tall, enlarged with nearest-neighbour. No gradients, no anti-aliasing, no ground, no shadow, no text, no extra poses. Flat plain magenta #FF00FF background, with clear empty space round each figure.
```

Portrait, `baker-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a round, rosy woman of about forty-five, blonde hair under a white baker's cap, flour on her cheeks, a white smock over a terracotta skirt. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Wick

Sprite, `child.png`:

```text
Create one sprite sheet of a single character for an existing 16-bit JRPG. The attached image is the STYLE REFERENCE only: match its pixel size, chibi proportions (the head is about half of the height), near-black outline one pixel thick, small square colour clusters and limited palette, but draw a new person. Show the SAME character exactly three times in one row, evenly spaced, all the same height, standing still with arms at their sides: first facing the viewer, then in full profile facing LEFT, then seen from behind. The character is a child of about eight, messy ginger hair, scabbed knees, a too-big mustard jumper with rolled sleeves, brown short trousers. Design it as a native sprite 16 pixels wide and 24 pixels tall, enlarged with nearest-neighbour. No gradients, no anti-aliasing, no ground, no shadow, no text, no extra poses. Flat plain magenta #FF00FF background, with clear empty space round each figure.
```

Portrait, `child-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a child of about eight, messy ginger hair, scabbed knees, a too-big mustard jumper with rolled sleeves, brown short trousers. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Odile

Portrait, `innkeep-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a warm woman of about forty, long auburn hair under a cream headscarf, blue eyes, a teal robe with a dark red sash. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Bram

Portrait, `bartender-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a solid man of about forty-five, swept-back dark brown hair, a heavy dark moustache, a cream apron over a brown shirt with rolled sleeves. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Brisa

Portrait, `shopkeeper_f-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a sharp-eyed woman of about thirty-five, long copper-red hair under a gold headband, a plum shirt and a golden-yellow leather apron. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Pell

Portrait, `shopkeeper_m-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a neat man of about fifty, thick brown hair, a brown moustache, green eyes, a bottle-green coat with gold buttons over a white shirt. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Orrin

Portrait, `quest_giver-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a weathered old man with silver hair, golden-brown eyes and a short beard, a wide blue hat with a gold band, a deep blue travelling cloak. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

## Fenn

Portrait, `fenn-portrait.png`:

```text
Create a single square dialogue portrait for an existing retro JRPG. The attached portrait is the approved ART STYLE reference only: match its pixel size, confident dark outline, crisp stepped pixel clusters, rich controlled 16-bit shading, shoulder framing and three-quarter face flow, but draw a new person. The character is a wiry man of about thirty, sandy hair and a day's beard, a blue wool cap with brass goggles pushed up on it, a charcoal coat with a broad blue collar edged in brass. Head and shoulders fill the frame, facing toward the viewer's right. Native 128x128 pixel-art look enlarged with nearest-neighbour, no watercolour or photoreal shading. Solid teal #007E80 background, no text, no frame, one portrait only.
```

What they say, and where they stand, is in `townsfolk.py`. This file is written from it by `python import_townsfolk.py --brief`.
