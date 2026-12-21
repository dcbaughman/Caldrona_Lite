# Field cast and dialogue art

Run `Caldrona_Lite.py` in PyCharm. Start a journey to see the trail cast, or continue with Temur and enter the windmill on the northeast ridge at Windehus. Walk three tiles up the aisle. The reunion flag is set after the last page. Visiting alone leaves the reunion available. The flag is included the next time the player saves.

## Field sheets

Edit the party art and shared side-view limbs in `field_stride.py`, and NPC art in `prepare_field_cast.py`. Run `prepare_field_cast.py` to rebuild all 25 sheets in `assets/field-cast`. Party clothing uses `prepare_party_profiles.CLOTH`. The unbound palette leaves hair and face colors fixed across outfits.

Each 144 × 96 sheet holds 16 × 24 cells facing down, left, right and up. Column 0 is standing. Columns 1 through 8 form one walk cycle. Side views have eight distinct drawings, mirrored for right. Front and rear hold each contact and passing pose for two beats. A character who stays at a story post has the same complete sheet.

Draw people at 2× and map tiles at 3×. This puts the complete 32 × 48 picture in one 48 × 48 tile, with eight pixels of space on either side. The boots touch the bottom of the tile. Keep the original 16 × 24 cells unchanged.

`field_actors.walk_frame` starts on a passing pose. Each accepted input moves exactly one tile in 0.32 seconds. The grounded boot travels four display pixels in reverse per pose, so a tile takes twelve beats. Holding a direction carries the cycle through the tile boundary on the opposite foot. Followers turn on their own tiles. Tile events still fire once per accepted step. In the opening, walk right past Branto, release the key and check that both feet come to rest. In the field, turn a corner with Temur following and check that each actor changes direction at the same spot.

`field_actors.py` draws whoever is further south in front, so call `_stack_actors` after moving somebody.

Retri and Temur follow their battle sprites: the same palette, hair, eyes and gold trim. Everybody else follows their portrait. Keep the pupils on columns 6 and 9 of row 9, the shoulders below the jaw and the boots close together. Check silhouettes at 3Ã— against both the mine and daylight. Branto wears a gold patterned headband. Merren wears a wide hat. Korward has one shoulder plate. Hesk has glasses. Theo wears a hood. Rando's art is ready for a future appearance.

Temur's fallen pose in the rescue scene is drawn in `cave_story.py`, in `rescue_temur`.

## Portraits

Use the PNGs in `assets/portraits/cast`. The full portrait is 128 Ã— 128 with a solid #007E80 background. Keep the eyes around the upper third, the chin near three-fifths of the height and the shoulders cropped at the lower edge. Check the cast together for consistent outlines, light direction and warm skin shadows.

For party members, supply matching `-64.png` menu and reward art and a closer `-22.png` turn icon. The UI falls back to the original subsampling method if a variant is missing. Review small portraits at their actual dimensions and compare the eyes, fringe and collar with the full portrait. The original artwork remains in its former locations.

## Checks

Run `python -m unittest test_field_cast test_mill_reunion` with the project interpreter. The tests check the field sheets against a temporary rebuild, motion frames, foot alignment, portrait dimensions and background samples, miniature selection, and the windmill visit and save paths. Use visual review for likeness, contrast and readability.
