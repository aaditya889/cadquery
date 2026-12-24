"""Drill template for the two standard measuring holes. Lay it on the blank with its two lips pressed against the two
edges that will touch the stopper, clamp both onto scrap wood, and drill 2.8 mm through the guides on the drill stand.
Take the template off, then ream to 3 mm (a reamer run through plastic would ream the plastic). Both holes are the same
distance from their own end, so the template fits either way round on that long edge.

The guides are GUIDE_LENGTH long, which keeps the drill square to the board: a slanted hole is the error the camera
cannot see (see measure_board_holes.py).

Built with the CadQuery library (component_framework); every number is in fixture_settings.py. Local frame: x along
the long edge from the short-edge lip's face, y across from the long-edge lip's face, z up from the board's top face.
Ports: "guide_1", "guide_2" (each guide's top), "board_corner" (the board's reference corner, on its top face).
Print top face down (lips upwards), no supports.  Run:  python3 measuring_hole_drill_template.py
"""
import os

import cadquery as cq

from fixture_settings import *  # noqa: F401,F403  (every number; also puts the library on the path)
from component_framework import Component

HERE = os.path.dirname(os.path.abspath(__file__))


class MeasuringHoleDrillTemplate(Component):
    def __init__(self, holes=(MEASURING_HOLE_1, MEASURING_HOLE_2), name: str = "measuringHoleDrillTemplate") -> None:
        super().__init__(name)
        self.holes = holes
        self.length = max(x for x, _ in holes) + TEMPLATE_END_MARGIN
        self.width = max(TEMPLATE_WIDTH, max(y for _, y in holes) + TEMPLATE_END_MARGIN)   # reaches the furthest guide

    def _build(self) -> cq.Workplane:
        L, W, t = self.length, self.width, LIP_THICKNESS
        plate = cq.Sketch().push([(L / 2, W / 2)]).rect(L, W)
        lips = (cq.Sketch().push([((L - t) / 2, -t / 2)]).rect(L + t, t)                  # along the long edge
                .push([(-t / 2, (W - t) / 2)]).rect(t, W + t).clean())                 # along the short edge
        relief = cq.Sketch().push([(0, 0)]).circle(CORNER_RELIEF)
        guides = cq.Sketch().push(list(self.holes)).circle(DRILL_GUIDE_DIAMETER / 2)
        template = (cq.Workplane("XY").placeSketch(plate).extrude(GUIDE_LENGTH)
                    .union(cq.Workplane("XY").workplane(offset=-LIP_DEPTH).placeSketch(lips)
                           .extrude(GUIDE_LENGTH + LIP_DEPTH))
                    .cut(cq.Workplane("XY").workplane(offset=-LIP_DEPTH - 1).placeSketch(relief)
                         .extrude(GUIDE_LENGTH + LIP_DEPTH + 2))
                    .cut(cq.Workplane("XY").workplane(offset=-1).placeSketch(guides).extrude(GUIDE_LENGTH + 2)))
        for n, (x, y) in enumerate(self.holes, 1):
            template = template.cut(cq.Workplane("XY").circle(DRILL_GUIDE_DIAMETER / 2 + 0.6)   # lead-in at the top
                                    .workplane(offset=0.6).circle(DRILL_GUIDE_DIAMETER / 2).loft()
                                    .translate((x, y, GUIDE_LENGTH - 0.6)))
            self.add_port(f"guide_{n}", origin=(x, y, GUIDE_LENGTH), normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("board_corner", origin=(0, 0, 0), normal=(0, 0, -1), x_dir=(1, 0, 0))
        return template


if __name__ == "__main__":
    template = MeasuringHoleDrillTemplate()
    if not template.build().val().isValid():
        raise SystemExit("drill template: the solid is not valid")
    if template.print_problems(TEMPLATE_FACE_DOWN, MAX_UNSUPPORTED_WIDTH):
        raise SystemExit("drill template: " + "; ".join(template.print_problems(TEMPLATE_FACE_DOWN, MAX_UNSUPPORTED_WIDTH)))
    template.export(os.path.join(HERE, "measuring_hole_drill_template.stl"), face_down=TEMPLATE_FACE_DOWN)  # print position
    box = template.bounding_box()
    print(f"measuring_hole_drill_template.stl: {box.xlen:.1f} x {box.ylen:.1f} x {box.zlen:.1f} mm; guides "
          f"{DRILL_GUIDE_DIAMETER} mm at {MEASURING_HOLE_1} and {MEASURING_HOLE_2} from the lips")
