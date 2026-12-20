"""
features/locating.py — Pins and sockets that put one part in the same place on another every time.

LocatingPin       a short pin that drops into a hole: round (fixes position) or diamond (fixes only rotation about a
                  round pin elsewhere, so the two holes' spacing need not match exactly).
DropInSocket      a ring that holds a round instrument (a microscope, a camera barrel) by a part of its body that gets
                  wider: the narrow end passes through the seat, the widening body comes to rest on the seat's edge,
                  which also centres it; a guide above keeps it upright. Nothing to clamp: it drops in and lifts out.
                  Optional SpringFingers in the guide take up any play, whatever the instrument's exact diameter.
"""

from __future__ import annotations
from dataclasses import dataclass
import math
import cadquery as cq
from component_framework.base import Component
from .flexures import SpringFinger, add_spring_finger


class LocatingPin(Component):
    """
    A pin standing on z = 0 and pointing down (-z) into a hole, its tip chamfered so it finds the hole.

    diamond_width: None for a round pin. For a diamond pin, the pin is cut to this width across `free_axis`
    ("x" or "y"), the direction joining it to the round pin: it then touches its hole only across that line, so it
    stops rotation without fighting a spacing error of up to (hole diameter - diamond_width) / 2.
    Ports: "base" (z = 0, normal +z: where it joins its part), "tip" (normal -z).
    """

    def __init__(self, diameter: float, length: float, chamfer: float = 0.5, diamond_width: float | None = None,
                 free_axis: str = "y", name: str = "locatingPin") -> None:
        super().__init__(name)
        self.diameter, self.length, self.chamfer = diameter, length, chamfer
        self.diamond_width, self.free_axis = diamond_width, free_axis

    def _build(self) -> cq.Workplane:
        pin = (cq.Workplane("XY").circle(self.diameter / 2).extrude(-self.length)
               .faces("<Z").chamfer(self.chamfer))
        if self.diamond_width is not None:
            w, d = self.diamond_width, self.diameter + 1
            size = (d, w) if self.free_axis == "y" else (w, d)
            pin = pin.intersect(cq.Workplane("XY").box(*size, self.length + 1, centered=(True, True, False))
                                .translate((0, 0, -self.length - 0.5)))
        self.add_port("base", origin=(0, 0, 0), normal=(0, 0, 1))
        self.add_port("tip", origin=(0, 0, -self.length), normal=(0, 0, -1))
        return pin


@dataclass(frozen=True)
class SpringFingers:
    """
    How a DropInSocket arranges its spring fingers (features.flexures.SpringFinger): `count` of them around the guide
    at its top (entry) end, fixed at their lower ends, their pads reaching in to `contact_diameter`, smaller than the
    instrument, so the instrument bends them out a little and they centre it and hold it upright without play.
    """
    count: int = 3
    contact_diameter: float = 29.8   # the circle the pads reach in to, unloaded
    length: float = 12.0             # from the root to the free (top) end
    width: float = 7.0               # along the wall
    thickness: float = 1.2           # radial
    gap: float = 0.8                 # free space behind each finger, so it can bend outwards
    slit: float = 1.0                # the cut either side of each finger
    pad_length: float = 3.0          # the pad's height, at the finger's free end
    first_angle: float = 30.0        # degrees from +x of the first finger; the rest are spaced evenly

    def strain(self, instrument_diameter: float) -> float:
        deflection = (instrument_diameter - self.contact_diameter) / 2
        return 3 * self.thickness * deflection / (2 * self.length ** 2)


class DropInSocket(Component):
    """
    A socket ring on the z axis, from z = 0 (its bottom) up to `height`.

    seat_diameter: the seat's bore, at the bottom, `seat_thickness` tall: wider than the instrument's narrow end, so that
        end passes, and narrower than its body, so the body stops on the seat's top edge.
    guide_diameter: the bore above the seat, a little wider than the body: keeps the instrument upright.
    wall: the ring's wall around the guide.
    fingers: optional SpringFingers at the top of the guide.
    Ports: "seat" (top of the seat, where the body rests; normal +z), "bottom", "top".
    """

    def __init__(self, seat_diameter: float, guide_diameter: float, seat_thickness: float, height: float,
                 wall: float, fingers: SpringFingers | None = None, name: str = "dropInSocket") -> None:
        super().__init__(name)
        if not seat_diameter < guide_diameter:
            raise ValueError("DropInSocket: the seat must be narrower than the guide, or nothing rests on it")
        if fingers and (fingers.thickness + fingers.gap >= wall - 1.0 or fingers.length > height - seat_thickness
                        or fingers.contact_diameter >= guide_diameter):
            raise ValueError("DropInSocket: the fingers must fit inside the wall and above the seat, and reach in")
        self.seat_diameter, self.guide_diameter = seat_diameter, guide_diameter
        self.seat_thickness, self.height, self.wall, self.fingers = seat_thickness, height, wall, fingers

    @property
    def outer_diameter(self) -> float:
        return self.guide_diameter + 2 * self.wall

    def _build(self) -> cq.Workplane:
        ring = (cq.Workplane("XY").circle(self.outer_diameter / 2).extrude(self.height)
                .cut(cq.Workplane("XY").circle(self.seat_diameter / 2).extrude(self.height))
                .cut(cq.Workplane("XY").workplane(offset=self.seat_thickness)
                     .circle(self.guide_diameter / 2).extrude(self.height)))
        f = self.fingers
        if f:                                          # the library's generic finger, at a frame on the bore's surface
            rg = self.guide_diameter / 2
            finger = SpringFinger(length=f.length, width=f.width, thickness=f.thickness, gap=f.gap, slit=f.slit,
                                  reach=rg - f.contact_diameter / 2, pad_length=f.pad_length)
            for k in range(f.count):
                a = math.radians(f.first_angle + k * 360 / f.count)
                inward = cq.Vector(-math.cos(a), -math.sin(a), 0)                # out of the wall, into the bore
                at = cq.Location(cq.Plane(origin=(rg * math.cos(a), rg * math.sin(a), self.height - f.length / 2),
                                          xDir=(0, 0, 1), normal=inward))       # root below, free end at the top
                ring = add_spring_finger(at, part=ring, finger=finger)
        self.add_port("bottom", origin=(0, 0, 0), normal=(0, 0, -1))
        self.add_port("seat", origin=(0, 0, self.seat_thickness), normal=(0, 0, 1))
        self.add_port("top", origin=(0, 0, self.height), normal=(0, 0, 1))
        return ring
