"""Paint every sprite and write the PNG sheets + manifest to assets/.

Run from the project root:  python3 -m generator.export

Each sheet holds one animation per row. assets/manifest.json says,
for every sheet, its frame size, anchor point and animations.
"""

import json
from pathlib import Path

import pygame

from display.characters.roster import ROSTER
from generator.building_painter import Building, BuildingPainter
from generator.character_painter import CharacterPainter
from generator.ground_painter import GroundPainter
from generator.poses import Pose, PoseLibrary

Row = tuple[str, list[pygame.Surface], float, bool, int | None]

ASSETS = Path(__file__).resolve().parent.parent / "assets"


class SheetWriter:
    """Packs frames into sheets and records them in the manifest."""

    def __init__(self, root: Path) -> None:
        """Write everything under `root`."""
        self.__root: Path = root
        self.__manifest: dict[str, object] = {}

    def add(self, name: str, path: str, rows: list[Row],
            anchor: tuple[int, int]) -> None:
        """Save one sheet.

        Args:
            name: Manifest key, like "character/ice_mage".
            path: PNG path relative to the assets folder.
            rows: (animation, frames, fps, loop, event frame) per row.
            anchor: Point of a frame placed on the target position.
        """
        fw, fh = rows[0][1][0].get_size()
        width = max(len(r[1]) for r in rows) * fw
        sheet = pygame.Surface((width, len(rows) * fh), pygame.SRCALPHA)
        anims: dict[str, object] = {}
        for i, (anim, frames, fps, loop, event) in enumerate(rows):
            for j, frame in enumerate(frames):
                sheet.blit(frame, (j * fw, i * fh))
            info: dict[str, object] = {
                "row": i, "frames": len(frames), "fps": fps, "loop": loop,
            }
            if event is not None:
                info["event"] = event
            anims[anim] = info
        target = self.__root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(sheet, str(target))
        self.__manifest[name] = {
            "file": path, "frame": [fw, fh], "anchor": list(anchor),
            "anims": anims,
        }

    def save(self) -> None:
        """Write manifest.json."""
        with open(self.__root / "manifest.json", "w",
                  encoding="utf-8") as fd:
            json.dump(self.__manifest, fd, indent=2, sort_keys=True)
            fd.write("\n")


def export_characters(out: SheetWriter) -> None:
    """One sheet per character: idle, walk, run, attack."""
    for spec in ROSTER:
        painter = CharacterPainter(spec)
        poses = PoseLibrary(spec)
        attack = poses.attack()

        def paint(pose_list: list[Pose]) -> list[pygame.Surface]:
            return [painter.paint(p) for p in pose_list]

        out.add(f"character/{spec.key}", f"characters/{spec.key}.png", [
            ("idle", paint(poses.idle()), 7.0, True, None),
            ("walk", paint(poses.walk()), 10.0, True, None),
            ("run", paint(poses.run()), 15.0, True, None),
            ("attack", paint(attack.poses), attack.fps, False, attack.event),
        ], CharacterPainter.ANCHOR)


def export_buildings(out: SheetWriter) -> None:
    """Buildings, the tintable plate and the start/end overlays."""
    bp = BuildingPainter()
    frames = range(BuildingPainter.FRAMES)
    anchor = BuildingPainter.ANCHOR
    for kind in Building:
        out.add(f"building/{kind.value}", f"buildings/{kind.value}.png", [
            ("idle", [bp.building(kind, f) for f in frames], 4.0, True,
             None),
        ], anchor)
    out.add("building/plate", "buildings/plate.png",
            [("idle", [bp.plate()], 0.0, True, None)], anchor)
    for end, role in ((False, "start"), (True, "end")):
        out.add(f"building/ring_{role}", f"buildings/ring_{role}.png", [
            ("idle", [bp.ring(end, f) for f in frames], 4.0, True, None),
        ], anchor)
        out.add(f"building/flag_{role}", f"buildings/flag_{role}.png", [
            ("idle", [bp.flag(end, f) for f in frames], 6.0, True, None),
        ], anchor)


def export_ground(out: SheetWriter) -> None:
    """Grass tiles, path textures, scenery and ambient animations."""
    gp = GroundPainter()
    four = range(4)
    out.add("ground/grass", "ground/grass.png", [
        ("variants", [gp.grass(v) for v in range(6)], 0.0, True, None),
    ], (0, 0))
    out.add("ground/dirt", "ground/dirt.png",
            [("idle", [gp.dirt()], 0.0, True, None)], (0, 0))
    out.add("ground/cobble", "ground/cobble.png",
            [("idle", [gp.cobble()], 0.0, True, None)], (0, 0))
    out.add("scenery/deco", "scenery/deco.png", [
        (name, [gp.deco(name)], 0.0, True, None)
        for name in GroundPainter.DECO_NAMES
    ], (8, 13))
    out.add("ambient/tuft", "ambient/tuft.png", [
        ("sway", [gp.tuft(f) for f in four], 4.0, True, None),
    ], (8, 13))
    flowers = (("pink", (255, 140, 190)), ("yellow", (250, 215, 80)),
               ("white", (245, 245, 250)))
    out.add("ambient/flower", "ambient/flower.png", [
        (n, [gp.flower(c, f) for f in four], 4.0, True, None)
        for n, c in flowers
    ], (8, 13))
    wings = (("white", (245, 245, 240)), ("orange", (250, 150, 50)),
             ("blue", (110, 170, 255)))
    out.add("ambient/butterfly", "ambient/butterfly.png", [
        (n, [gp.butterfly(c, f) for f in four], 12.0, True, None)
        for n, c in wings
    ], (4, 4))
    out.add("ambient/bird", "ambient/bird.png", [
        ("fly", [gp.bird(f) for f in four], 8.0, True, None),
    ], (8, 6))
    leaves = (("autumn", (220, 140, 60)), ("green", (110, 180, 80)),
              ("petal", (255, 180, 210)))
    out.add("ambient/leaf", "ambient/leaf.png", [
        (n, [gp.leaf(c, f) for f in four], 8.0, True, None)
        for n, c in leaves
    ], (4, 4))
    out.add("ambient/cloud", "ambient/cloud.png",
            [("idle", [gp.cloud()], 0.0, True, None)], (32, 16))
    out.add("ambient/sparkle", "ambient/sparkle.png", [
        ("twinkle", [gp.sparkle(f) for f in four], 10.0, True, None),
    ], (3, 3))
    out.add("ambient/firefly", "ambient/firefly.png", [
        ("glow", [gp.firefly(f) for f in four], 6.0, True, None),
    ], (2, 2))


def main() -> None:
    """Export every asset."""
    pygame.init()
    out = SheetWriter(ASSETS)
    export_characters(out)
    export_buildings(out)
    export_ground(out)
    out.save()
    print(f"assets written to {ASSETS}")


if __name__ == "__main__":
    main()
