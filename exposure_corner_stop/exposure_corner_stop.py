"""L-shaped corner stop for aligning a single-sided board's copper and solder-mask exposures on the resin printer's
screen. Stuck to the screen protector with thin double-sided tape outside the image area; the board's marked corner is
pushed into the inside corner for every exposure. A 1 mm round relief in the inside corner keeps a burr or a rounded
board corner from holding the board off either arm. Writes exposure_corner_stop.stl next to this file.
Run:  python3 exposure_corner_stop.py
"""
import os

import cadquery as cq

ARM, WIDTH, HEIGHT, RELIEF = 40.0, 6.0, 2.5, 1.0     # mm; 2.5 mm tall: above a 1.6 mm board, below the frame lid

stop = (cq.Workplane("XY").rect(ARM, WIDTH, centered=False).extrude(HEIGHT)
        .union(cq.Workplane("XY").rect(WIDTH, ARM, centered=False).extrude(HEIGHT))
        .cut(cq.Workplane("XY").center(WIDTH, WIDTH).circle(RELIEF).extrude(HEIGHT)))
cq.exporters.export(stop, os.path.join(os.path.dirname(os.path.abspath(__file__)), "exposure_corner_stop.stl"))
print("exposure_corner_stop.stl written")
