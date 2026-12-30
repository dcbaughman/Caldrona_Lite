"""Stage and play the same Crescendo cues in battle and in the title lab."""

from math import cos, sin

from battle_lighting import muted_battlefield, tinted_battlefield
from classes import BLUE_STONE, HOME_STONES, NOKTAKORO, SENBRANKA, current_job
from crescendo_art import Art, CUES, clamp, ease, offset
from crescendo_textures import caster_halo
from player_motion import PROJECTILE_OFFSETS


# Call Stone visual palettes: blue (Ondastela), black (Noktakoro), white (Senbranka), red (Granina).
STONE_GLINT_PALETTES = {
    BLUE_STONE: ("#5ec6ff", "#e8fbff", "#88dcff", "#2e7cd6", "#102d5c"),
    NOKTAKORO: ("#8b60d0", "#efe4ff", "#b48cf0", "#4d2f7a", "#140d24"),
    SENBRANKA: ("#fff8e6", "#ffffff", "#fff9e0", "#c8d6ee", "#5c6c86"),
    "granina": ("#ff5640", "#fff0ea", "#ff9070", "#d42b28", "#4d0e14"),
}


def resolve_stone_key(member):
    stone = member.get("attuned_stone")
    if stone in STONE_GLINT_PALETTES:
        return stone
    return HOME_STONES.get(current_job(member), BLUE_STONE)


class CrescendoFX:
    TAG = "crescendo_fx"
    TAG_BACK = "crescendo_bg"
    TAG_SKY = "crescendo_sky"

    def __init__(self, canvas):
        self.canvas = canvas
        self.move = None
        self.cue = None
        self.gray_frames = {}
        self.textures = {}
        self.backdrop = None

    @property
    def duration_ms(self):
        return self.cue.duration_ms if self.cue else 0

    def cast(self, scene, move):
        model = scene.model
        hp = tuple(member["hp"] for member in model.party)
        mp = tuple(member.get("mp", 0) for member in model.party)
        enemies = tuple(model.health)
        active_enemies = tuple(i for i, health in enumerate(enemies) if health > 0)
        if not model.command("Crescendo", ability_id=move.id):
            return False
        self.move, self.cue = move, CUES[move.id]
        self.stone_key = resolve_stone_key(model.party[model.actor])
        self._saved_cast_frame = None
        self.starting_hp = hp
        self.starting_mp = mp
        self.starting_enemy_hp = enemies
        self.starting_enemies = active_enemies
        self.impact_shown = False
        self.outcome = getattr(model, "plunder_outcome", None) if move.rider == "plunder_deep" else None
        self.plunder_hits = dict(getattr(model, "plunder_hits", {}) or {}) if move.rider == "plunder_deep" else {}
        self.enemy_targets = active_enemies
        self.mp_gains = {i: member.get("mp", 0) - mp[i] for i, member in enumerate(model.party)
                         if member.get("mp", 0) > mp[i]}
        if move.target == "single enemy":
            self.targets = (model.target,)
        elif move.target == "all enemies":
            self.targets = active_enemies
        elif move.effect == "revive":
            self.targets = tuple(model.healed)
        elif move.effect == "self_restore":
            self.targets = (model.actor,)
        else:
            self.targets = tuple(i for i, health in enumerate(hp) if health > 0)
        return True

    def clear(self, scene):
        self.canvas.delete(self.TAG)
        for item in getattr(scene, "party_items", ()):
            self.canvas.itemconfigure(item, state="normal")
        if getattr(self, "_saved_cast_frame", None) is not None and getattr(scene, "model", None) is not None:
            actor = scene.model.actor
            if actor < len(scene.party_items):
                scene.canvas.itemconfigure(scene.party_items[actor], image=scene.party_image(actor))
        self._saved_cast_frame = None
        if self.cue and self.backdrop is not None:
            self.canvas.itemconfigure(scene.backdrop_item, image=scene.glow_frames[scene.glow_index])
        self.backdrop = None
        self.move = self.cue = None

    def draw(self, scene, elapsed_ms):
        c, cue = self.canvas, self.cue
        c.delete(self.TAG)
        tags = (scene.TAG, self.TAG)
        back_tags = (scene.TAG, self.TAG, self.TAG_BACK)
        sky_tags = (scene.TAG, self.TAG, self.TAG_SKY)
        windup = clamp(elapsed_ms / cue.contact_ms)
        hit_ms = elapsed_ms - cue.contact_ms
        release = clamp(hit_ms / (cue.duration_ms - cue.contact_ms))
        landed = hit_ms >= 0

        normal = scene.glow_frames[scene.glow_index]
        remaining = cue.duration_ms - elapsed_ms
        gray = elapsed_ms >= 160 and remaining > 170
        if gray:
            if cue.tint is not None:
                tint_color, shade = cue.tint
                backdrop = tinted_battlefield(c, scene.glow_frames[0], self.gray_frames, tint_color, shade)
            else:
                backdrop = muted_battlefield(c, scene.glow_frames[0], self.gray_frames)
        else:
            backdrop = normal
        if backdrop is not self.backdrop:
            c.itemconfigure(scene.backdrop_item, image=backdrop)
            self.backdrop = backdrop

        recoil = cue.shake * (1-clamp(hit_ms/315)) if landed else 0
        pan_x = pan_y = 0
        if cue.camera is not None and elapsed_ms < cue.duration_ms:
            pan_x, pan_y = cue.camera(windup, release, landed)
        dx = round(sin(hit_ms*.081)*recoil + pan_x)
        dy = round(cos(hit_ms*.099)*recoil*.48 + pan_y)
        scene._sync_party_sprites(self.starting_hp if not landed else None)
        scene._position_battlefield(dx, dy)
        for i in self.starting_enemies:
            visible = hit_ms < 390 or scene.model.health[i] > 0
            c.itemconfigure(scene.enemy_items[i], state="normal" if visible else "hidden")

        actor = scene.model.actor
        # Phase out non-casting party members during the show so the MC owns the spotlight!
        solo_spotlight = elapsed_ms >= 120 and remaining > 170
        for i, item in enumerate(scene.party_items):
            if i != actor:
                c.itemconfigure(item, state="hidden" if solo_spotlight else "normal")
            else:
                c.itemconfigure(item, state="normal")
        home = offset(scene._party_position(actor), dx, dy)
        points = scene.enemy_positions if self.move.target != "party" else [
            scene._party_position(i) for i in range(len(scene.model.party))
        ]
        targets = [offset(points[i], dx, dy) for i in self.targets]
        enemy_pts = [offset(scene.enemy_positions[i], dx, dy) for i in self.starting_enemies]
        if self.outcome == "kraken" and self.plunder_hits:
            hit_i = next(iter(self.plunder_hits))
            if 0 <= hit_i < len(scene.enemy_positions):
                enemy_pts = [offset(scene.enemy_positions[hit_i], dx, dy)]
        if cue.caster_pos is not None and elapsed_ms < cue.duration_ms:
            caster = cue.caster_pos(home, targets, windup, release, landed)
            c.coords(scene.party_items[actor], *caster)
        else:
            step = cue.lunge * (ease((windup-.68)/.32) * (1-ease(release*2.1)))
            caster = offset(home, -step, 0)
            if cue.lunge:
                c.coords(scene.party_items[actor], *caster)

        curtain = min(ease(elapsed_ms/175), ease(remaining/235))
        border = round(13 * curtain)
        if 0 <= hit_ms < 70:
            c.create_rectangle(0, border, 960, 321-border, fill=cue.palette[2],
                               outline="", stipple="gray25", tags=tags)

        if release < cue.end_release:
            sky_art = Art(c, sky_tags, cue.palette, caster, targets, windup, release, landed,
                          textures=self.textures, clamp_y=(0, 321), caster_home=home,
                          outcome=self.outcome, enemies=enemy_pts, stone=self.stone_key)
            bg_art = Art(c, back_tags, cue.palette, caster, targets, windup, release, landed,
                         textures=self.textures, clamp_y=(0, 321), caster_home=home,
                         outcome=self.outcome, enemies=enemy_pts, stone=self.stone_key)
            art = Art(c, tags, cue.palette, caster, targets, windup, release, landed,
                      sky=sky_art, bg=bg_art, textures=self.textures,
                      clamp_y=(13, 308) if cue.curtain_trim else (16, 303),
                      caster_home=home, outcome=self.outcome, enemies=enemy_pts, stone=self.stone_key)
            cue.draw(art)
            if c.find_withtag(self.TAG_BACK):
                c.tag_raise(self.TAG_BACK, scene.backdrop_item)
            if c.find_withtag(self.TAG_SKY):
                c.tag_lower(self.TAG_SKY, scene.backdrop_item)

        # Global opening free-hand cast pose + Call Stone colored hand glint on EVERY Crescendo!
        cast_ms = 460
        member = scene.model.party[actor]
        if (elapsed_ms < cast_ms and scene.party_sprites[actor] is not None
                and hasattr(scene, "player_art")):
            col = min(4, int(elapsed_ms / cast_ms * 5))
            pose_img = scene.player_art.frame(member, "cast_hand", col)
            if pose_img is not None:
                c.itemconfigure(scene.party_items[actor], image=pose_img)
                self._saved_cast_frame = pose_img
            if 40 <= elapsed_ms < cast_ms:
                glow_hex, c0, c1, c2, c3 = STONE_GLINT_PALETTES[self.stone_key]
                ox, oy = PROJECTILE_OFFSETS["cast_hand"]
                hand = offset(caster, ox, oy)
                age = clamp((elapsed_ms - 40) / (cast_ms - 40))
                halo_r = 26 if age < 0.45 else 38 if age < 0.72 else 20
                c.create_image(2 * round(hand[0] / 2), 2 * round(hand[1] / 2),
                               image=caster_halo(c, self.textures, glow_hex, halo_r), tags=tags)
                glint = Art(c, tags, (c3, c2, c1, c0), caster, targets, windup, release, landed,
                            textures=self.textures, clamp_y=(13, 308), caster_home=home, stone=self.stone_key)
                glint.spark(hand, 4 if age < 0.35 else 6 if age < 0.65 else 3, c1)
                glint.pixel_burst(hand, age, 42, 10, gravity=-12, seed=3, palette=(c0, c1, c2, c3))
        elif getattr(self, "_saved_cast_frame", None) is not None:
            c.itemconfigure(scene.party_items[actor], image=scene.party_image(actor))
            self._saved_cast_frame = None

        if border:
            c.create_rectangle(0, 0, 960, border, fill="#0e0e18", outline="", tags=tags)
            c.create_rectangle(0, 321-border, 960, 321, fill="#0e0e18", outline="", tags=tags)
            if cue.curtain_trim and border >= 5:
                c.create_line(0, border, 960, border, fill=cue.curtain_trim, width=2, tags=tags)
                c.create_line(0, 321-border, 960, 321-border, fill=cue.curtain_trim, width=2, tags=tags)
        if 105 <= elapsed_ms and release < .62:
            self._title(scene, tags)
        if landed:
            scene._draw_healing(hit_ms / 1000)
            self._impact_numbers(scene, hit_ms, tags)
        else:
            c.delete("battle_healing")
        c.tag_raise("battle_ui")

    def _title(self, scene, tags):
        c = self.canvas
        color, highlight = self.cue.palette[1:3]
        width = max(116, len(self.move.name) * 8)
        left, right = 480-width, 480+width
        c.create_rectangle(left, 20, right, 47, fill="#151420", outline=color, tags=tags)
        c.create_line(left+18, 47, right-18, 47, fill=highlight, tags=tags)
        for x in (left+10, right-10):
            c.create_polygon(x-3, 34, x, 30, x+3, 34, x, 38, fill=highlight, tags=tags)
        c.create_text(480, 33, text=self.move.name.upper(), fill=self.cue.palette[3],
                      font=scene.font(18, True), tags=tags)

    def _impact_numbers(self, scene, hit_ms, tags):
        if hit_ms >= 700:
            return
        dx, dy = scene._camera_offset
        lift = int(hit_ms * .027)
        hits = scene.model.crescendo_hits or self.plunder_hits
        for i, amount in hits.items():
            x, y = scene.enemy_positions[i]
            self.canvas.create_text(x+dx, y+dy-64-lift, text=str(amount), fill="#ffe78b",
                                    font=scene.font(28, True), tags=tags)
        for i, gain in self.mp_gains.items():
            x, y = scene._party_position(i)
            self.canvas.create_text(x+dx, y+dy-74-lift, text=f"+{gain} MP", fill="#91e6ff",
                                    font=scene.font(21, True), tags=tags)
