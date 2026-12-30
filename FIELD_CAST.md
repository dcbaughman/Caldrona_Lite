# Field cast and dialogue art

Run `Caldrona_Lite.py` in PyCharm. Start a journey to see the trail cast, or continue with Temur and enter the windmill on the northeast ridge at Windehus. Walk three tiles up the aisle. The reunion flag is set after the last page. Visiting alone leaves the reunion available. The flag is included the next time the player saves.

## Old Waterway crew

Vetch, the Dreg Bruiser and the Dreg Lookout guard the Cooperage. Human enemies share the party's scale. Their field sheets use 16 × 24 cells and the same eight walking frames per direction. A standing fighter occupies rows 2 through 27 of a 32 × 32 battle cell. Keep the boots on row 27, including on impact. Each fighter has a resting image, two idle poses and five action poses.

Edit the crew's faces, palettes and battle poses in `prepare_dregs.py`. Run that file to rebuild the six battle images. Run `prepare_field_cast.py` to propagate face and palette changes to the field sheets. The existing file names map Vetch to `vetch`, the Bruiser to `dreg0` and the Lookout to `dreg1`. The Lookout's battle atlas retains the name `dreg-thief`.

Ragwort (`drover`), Burr (`rustler0`) and Tick (`rustler1`) of the Drovers' Road are the same crew, in the same file: the crew's body, stance and eyes, scarlet where the men in town wear orange, and each with what his portrait has on his head. Run `prepare_drovers_cast.py` for their pictures. `prepare_dregs.lying` turns anybody in the crew on his back. **Anybody new starts from these parts**, not from a blank cell: `test_dregs` and `test_field_cast` check the height, the boots and the eyes.

Cobb of the Mill Road (`cobb`) is standing in for a picture still to come: Merren's sheet in other colors, by `prepare_mill_road.py foes`. See `assets/mill-road/ART.md`.

At the title screen press T, then Q, and cycle left to the Dregs. Use Up and Down to step through frames and Enter to replay. The Lookout demonstrates Drive Toad. In the tunnels before the barricade falls, a Lookout in a group brings a Drain Toad. Silence the Lookout or freeze the toad to break the command. The three-person Cooperage fight uses the Lookout's unassisted whip strike. Run `python -m unittest test_dregs test_waterway test_field_cast` with the project interpreter.

## Field sheets

Edit the party art and shared side-view limbs in `field_stride.py` and NPC art in `prepare_field_cast.py`. Run `prepare_field_cast.py` to rebuild the sheets it draws in `assets/field-cast`. Party clothing uses `prepare_party_profiles.CLOTH`. The unbound palette leaves hair and face colors fixed across outfits.

To rebuild only Bett's sheet, run the following in the project Python console.

```python
from prepare_field_cast import build
build(only=["neighbour"])
```

Each 144 × 96 sheet holds 16 × 24 cells facing down, left, right and up. Column 0 is standing. Columns 1 through 8 form one walk cycle. Side views have eight distinct drawings, mirrored for right. Front and rear hold each contact and passing pose for two beats. A character who stays at a story post has the same complete sheet.

Draw people at 2× and map tiles at 3×. This puts the complete 32 × 48 picture in one 48 × 48 tile, with eight pixels of space on either side. The boots touch the bottom of the tile. Keep the original 16 × 24 cells unchanged.

A tap walks the party to the next valid tile. They glide there, camera and followers with them, at 0.135 seconds a tile, and held input runs one tile into the next without a stop. The party counts as standing on the new tile from the first moment (`Caldrona_Lite._set_off`), but what is on it happens when they arrive (`_finish_field_step`), and so does whatever was pressed on the way. The feet keep the same four poses per step, alternating legs on successive steps. The map ahead is painted before it comes into view (`_paint_ahead`). Scripted walks keep their separate timing. Followers turn on their own tiles. In the opening, walk right past Branto, release the key and check that both feet come to rest. In the field, turn a corner with Temur following and check that each actor changes direction at the same spot.

`field_actors.py` draws whoever is further south in front, so call `_stack_actors` after moving somebody.

Retri and Temur use the same palette, hair and gold trim as their battle sprites. Everybody else follows their portrait. Eye colors come from `prepare_field_cast.EYES`. Keep the ivory whites separate. Theo has one-pixel deep blue eyes on row 8. In the front resting pose most adults have pupils on columns 6 and 9 of row 9. Check silhouettes at 3× against both the mine and daylight.

## Windehus and the Old Workings

Bett (`neighbour`) wears her loose sandy bun and gray shawl by the well. Old Tam (`elder`) carries a cane and wears a gray cap. Theo (`theo`) wears a stitched violet hood in the first cave. Hesk wears spectacles and carries the ledger. The three other miners have violet, rust and teal helmets.

Nessa (`shepherd`) tends the sheep-birds. Maud (`seamstress`) works on the ridge. Birk (`millhand`) is on the mill lane. Jory (`fiddler`) stands near the inn tables. Their dialogue follows the progress of the well and the road. `townsfolk.ROUTES` gives Bett, Birk and Nessa short walks. The field reserves both tiles during a step and a conversation stops the speaker on the tile addressed.

See [the town roster](assets/town/people/README.md) and [the portrait and stone prompts](assets/CAST_AND_STONES.md).

`fallen_poses.py` defines the party's fainted battle sprites and Temur's airborne and impact drawings.
`prepare_party_profiles.py` builds those two drawings into `assets/mine-polish/temur-fall.png`.
Once Temur settles, the scene and the rescue both use his battle frame, mirrored in `cave_story.py` to face Retri.

## Portraits

Use the PNGs in `assets/portraits/cast`. The full portrait is 128 × 128 with a solid #007E80 background. Keep the eyes around the upper third, the chin near three-fifths of the height and the shoulders cropped at the lower edge. Check the cast together for consistent outlines, light direction and warm skin shadows.

For party members, supply matching `-64.png` menu and reward art and a closer `-22.png` turn icon. Retri's, Temur's and Seren's, with their small versions, are made from `portraits/party-strip.png` by `prepare_party_portraits.py`. The UI falls back to the original subsampling method if a variant is missing. Review small portraits at their actual dimensions and compare the eyes, fringe and collar with the full portrait. The original artwork remains in its former locations.

## Checks

Run `python -m unittest test_field_cast test_mill_reunion` with the project interpreter. The tests check the field sheets against a temporary rebuild, motion frames, foot alignment, portrait dimensions and background samples, miniature selection, and the windmill visit and save paths. Use visual review for likeness, contrast and readability.
