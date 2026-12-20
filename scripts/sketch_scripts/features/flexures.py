"""
features/flexures.py — Springs made from the part itself.

SpringFinger        a thin strip cut free in a part's surface, fixed at one end, with a pad near its free end that
                    stands out of the surface: whatever is pressed against the surface bends it back a little, so the
                    pad holds it without play. Works on any surface: add_spring_finger(part, at=<anything>).
add_spring_finger   a surface feature: part.faces(">Z").add_spring_finger(), or add_spring_finger(place, part=part)
                    with any face, Port, Plane or Location (component_framework.surface_features).
"""

from __future__ import annotations
import cadquery as cq
from component_framework.base import Component
from component_framework.surface_features import surface_feature


class SpringFinger(Component):
    """
    Local frame: the surface is z = 0 with free space at +z; the finger runs along x, its root at x = -length/2 and
    its free end at x = +length/2; it is `thickness` thick below the surface, with `gap` of free space behind it and
    `slit` cut either side. The pad near the free end stands `reach` out of the surface.
    Bending strain at the root is 3 * thickness * deflection / (2 * length^2): keep it under about 1 % for resin.
    Ports: "root", "tip" (on the surface), "pad" (the pad's face, normal +z).
    """

    def __init__(self, length: float = 12.0, width: float = 7.0, thickness: float = 1.2, gap: float = 0.8,
                 slit: float = 1.0, reach: float = 0.3, pad_length: float = 3.0, pad_inset: float = 0.5,
                 name: str = "springFinger") -> None:
        super().__init__(name)
        self.length, self.width, self.thickness, self.gap = length, width, thickness, gap
        self.slit, self.reach, self.pad_length, self.pad_inset = slit, reach, pad_length, pad_inset

    def strain(self, deflection: float) -> float:
        return 3 * self.thickness * deflection / (2 * self.length ** 2)

    def pocket(self) -> cq.Workplane:
        """What to cut out of the part, in the local frame: the finger's room, its slits and the gap behind it; it
        also clears 1 mm (plus the reach) into free space, which removes any sliver left on a curved surface."""
        half = self.length / 2
        depth = self.thickness + self.gap
        top = self.reach + 1.0
        return (cq.Workplane("XY").box(self.length, self.width + 2 * self.slit, depth + top, centered=(False, True, False))
                .translate((-half, 0, -depth)))

    def _build(self) -> cq.Workplane:
        half = self.length / 2
        finger = (cq.Workplane("XY").box(self.length + 0.01, self.width, self.thickness, centered=(False, True, False))
                  .translate((-half - 0.01, 0, -self.thickness)))                      # 0.01 into the root: joined
        pad_x = half - self.pad_inset - self.pad_length
        pad = (cq.Workplane("XY").box(self.pad_length, self.width * 0.7, self.reach + 0.01, centered=(False, True, False))
               .translate((pad_x, 0, -0.01)))
        self.add_port("root", origin=(-half, 0, 0), normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("tip", origin=(half, 0, 0), normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("pad", origin=(pad_x + self.pad_length / 2, 0, self.reach), normal=(0, 0, 1), x_dir=(1, 0, 0))
        return finger.union(pad)


@surface_feature
def add_spring_finger(part, frame, finger: SpringFinger | None = None, **options) -> cq.Workplane:
    """
    A spring finger cut into the part at the place: centred on it, lying in its surface (normal out of the part),
    running along its x direction (or `along`), root to free end. Options are SpringFinger's (length, width,
    thickness, gap, slit, reach, pad_length, pad_inset), or pass a ready `finger`.
        part.faces(">Z").add_spring_finger(reach=0.4)        add_spring_finger(port_or_face, part=part)
    """
    finger = finger or SpringFinger(**options)
    pocket = cq.Workplane(obj=finger.pocket().val().moved(frame))
    body = cq.Workplane(obj=finger.build().val().moved(frame))
    return part.cut(pocket).union(body)
