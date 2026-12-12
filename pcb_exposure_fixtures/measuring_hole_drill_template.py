"""Drill template for the two standard measuring holes. Lay it on the blank with its two lips pressed against the two
edges that will touch the stopper, clamp both onto scrap wood, and drill 2.8 mm through the guides on the drill stand.
Take the template off, then ream to 3 mm (a reamer run through plastic would ream the plastic). Both holes are the same
distance from their own end, so the template fits either way round on that long edge.

The guides are GUIDE_LENGTH long, which keeps the drill square to the board: a slanted hole is the error the camera
cannot see (see measure_board_holes.py). Every dimension is in fixture_settings.py.
Print top face down (lips upwards), no supports.  Run:  python3 measuring_hole_drill_template.py
"""
import os

import cadquery as cq

from fixture_settings import *  # noqa: F401,F403
from exposure_corner_stop import HERE, block, cylinder

# x along the long edge from the short-edge lip's face, y across from the long-edge lip's face (the board's edges)
length = MEASURING_HOLE_2[0] + TEMPLATE_END_MARGIN
template = (block(0, length, 0, TEMPLATE_WIDTH, 0, GUIDE_LENGTH)                                      # plate
            .union(block(-LIP_THICKNESS, length, -LIP_THICKNESS, 0, -LIP_DEPTH, GUIDE_LENGTH))        # long-edge lip
            .union(block(-LIP_THICKNESS, 0, -LIP_THICKNESS, TEMPLATE_WIDTH, -LIP_DEPTH, GUIDE_LENGTH))  # short-edge lip
            .cut(cylinder(0, 0, 2 * CORNER_RELIEF, -LIP_DEPTH - 1, GUIDE_LENGTH + 1)))                # corner relief
for x, y in (MEASURING_HOLE_1, MEASURING_HOLE_2):
    template = template.cut(cylinder(x, y, DRILL_GUIDE_DIAMETER, -1, GUIDE_LENGTH + 1))
    template = template.cut(cq.Workplane("XY").circle(DRILL_GUIDE_DIAMETER / 2 + 0.6)                 # lead-in at the top
                            .workplane(offset=0.6).circle(DRILL_GUIDE_DIAMETER / 2).loft()
                            .translate((x, y, GUIDE_LENGTH - 0.6)))

cq.exporters.export(template, os.path.join(HERE, "measuring_hole_drill_template.stl"))
box = template.val().BoundingBox()
print(f"measuring_hole_drill_template.stl: {box.xlen:.1f} x {box.ylen:.1f} x {box.zlen:.1f} mm; guides "
      f"{DRILL_GUIDE_DIAMETER} mm at {MEASURING_HOLE_1} and {MEASURING_HOLE_2} from the lips")
