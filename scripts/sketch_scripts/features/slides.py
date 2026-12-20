"""
features/slides.py — A clamped slide: a carriage that slides along a wall and is locked there by bolts.

The wall gets one long slot (`add_clamp_slot`); the carriage gets a bolt hole with a nut dropped into a pocket for each
bolt (`add_captive_nut_hole`). The bolts go through the slot from the wall's far side into the nuts: loose, the two
bolts in the one slot keep the carriage level and let it slide; tightened, they pull its face flat against the wall.
A `ClampBar` under the bolt heads spreads their load along the slot's edges (a printed long washer: a bolt head alone
bears on two ledges about 1 mm wide, which resin crushes and cracks).

    wall = wall.faces(">Y").add_clamp_slot(length=90, fastener="M3", depth=6)
    carriage = add_captive_nut_hole(carriage_front_face, part=carriage, depth=14, nut_at=10, entry=12)
"""

from __future__ import annotations
import cadquery as cq

from component_framework import Component
from component_framework.surface_features import surface_feature
from hardware.standards import get_fastener


@surface_feature
def add_clamp_slot(part, frame, length: float, fastener: str = "M3", depth: float = 10.0):
    """
    A slot for a slide's clamping bolts: centred on the place, its round ends' centres `length` apart along x (the
    bolts' travel plus their spacing), the bolt's clearance wide, `depth` into the part (more than the wall, so it cuts
    clean through).
    """
    width = get_fastener(fastener).clearance_hole
    slot = cq.Workplane("XY").slot2D(length + width, width).extrude(depth).translate((0, 0, -depth))
    return part.cut(cq.Workplane(obj=slot.val().moved(frame)))


@surface_feature
def add_captive_nut_hole(part, frame, fastener: str = "M3", depth: float = 14.0, nut_at: float = 8.0,
                         entry: float = 10.0, allowance: float = 0.3, hole: float | None = None):
    """
    A bolt's clearance hole from the place `depth` into the part, with a hex nut pocket whose near face is `nut_at`
    deep, reached by a slot running `entry` along the frame's y direction (to the face the nut is dropped in from).
    The pocket's flats face the slot's walls, so the nut slides in and cannot turn. `allowance` is added to the nut's
    size and thickness (resin prints pockets small). `hole`: the hole's diameter (default the bolt's clearance); a
    close fit makes the bolt, not the loose nut, set where the parts sit.
    """
    f = get_fastener(fastener)
    flats, thick = f.nut_width + allowance, f.nut_thickness + allowance
    hole = cq.Workplane("XY").circle((hole or f.clearance_hole) / 2).extrude(depth).translate((0, 0, -depth))
    nut = (cq.Workplane("XY").polygon(6, flats / 0.8660254).extrude(thick)           # corners on +-y: flats on +-x
           .rotate((0, 0, 0), (0, 0, 1), 90).translate((0, 0, -nut_at - thick)))
    chute = cq.Workplane("XY").box(flats, entry, thick, centered=(True, False, False)).translate((0, 0, -nut_at - thick))
    cutter = hole.union(nut).union(chute)
    return part.cut(cq.Workplane(obj=cutter.val().moved(frame)))


class ClampBar(Component):
    """
    A printed long washer for a slide's bolt heads: `spacing` between its two holes, wide enough to bear well clear of
    the slot on both sides. Local frame: origin at the middle of the face that lies on the wall, +z out of the wall.
    Ports: "wall_face" (that face, normal -z), "bolt_1", "bolt_2" (the head side).
    """

    def __init__(self, spacing: float, fastener: str = "M3", thickness: float = 3.0, width: float = 9.0,
                 end_margin: float = 5.0, name: str = "clampBar") -> None:
        super().__init__(name)
        self.spacing, self.fastener, self.thickness, self.width = spacing, fastener, thickness, width
        self.length = spacing + 2 * end_margin

    def _build(self) -> cq.Workplane:
        f = get_fastener(self.fastener)
        bar = (cq.Workplane("XY").placeSketch(cq.Sketch().rect(self.length, self.width)
                                              .push([(-self.spacing / 2, 0), (self.spacing / 2, 0)])
                                              .circle(f.clearance_hole / 2, mode="s")).extrude(self.thickness))
        self.add_port("wall_face", origin=(0, 0, 0), normal=(0, 0, -1), x_dir=(1, 0, 0))
        for n, x in enumerate((-self.spacing / 2, self.spacing / 2), 1):
            self.add_port(f"bolt_{n}", origin=(x, 0, self.thickness), normal=(0, 0, 1), x_dir=(1, 0, 0))
        return bar
