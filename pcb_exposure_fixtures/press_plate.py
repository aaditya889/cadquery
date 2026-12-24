"""Press plate: lies loose on the back of the board from the moment it is pushed into the stopper's corner until the
exposure ends, so the board can't move between the measuring photos and the exposure, and its film is pressed flat on
the screen. A window over each measuring hole keeps the microscope's view clear; pockets hold steel flat-bar pieces
(the weight) only where nothing that comes down with the arm reaches.

    press_plate.stl     the plate. Print position: the face that lies on the board down.

Steel: 25 x 10 mm mild-steel flat bar (STEEL_BAR_SECTION), cut into two STEEL_BAR_LONG pieces and one STEEL_BAR_SHORT
piece, ends deburred: the long pair lies flat, stacked, along the board's far edge; the short piece stands on its 10 mm
edge in the middle. Use: push the board into
the corner, lower the plate straight down onto it (no contact with the stopper), lay the bars in, then measure and expose.

Checks (the script stops with a message if one fails): the plate and its bars stay PRESS_ARM_CLEARANCE clear of the fixed
and the sliding microscope holders, their adapter and both microscopes with the arm at its lowest, and clear of the
stopper; each window leaves the microscope's view cone of its hole open; the pockets stay inside the plate.

Built with the CadQuery library (component_framework); every number is in fixture_settings.py. Local frame as the drill
template: x along the board from the end-face edge, y across from the side-face edge, z up from the board's top face.
Run:  python3 press_plate.py
"""
import math
import os

import cadquery as cq

from fixture_settings import *  # noqa: F401,F403  (every number; also puts the library on the path)
from component_framework import Component

HERE = os.path.dirname(os.path.abspath(__file__))


class PressPlateLayout:
    """Every position the plate, its windows and its pockets share (local frame, mm)."""

    def __init__(self) -> None:
        self.length, self.width = PRESS_BOARD
        self.inset = PRESS_EDGE_INSET
        # the microscope's view cone: from the hole's edge on the board's top face up to the cap's widest circle at the
        # lens's lowest height; the window follows it to the plate's top face
        lens_height = CAP_END_HEIGHT - PRINTER.arm_descent - BOARD_THICKNESS        # above the board's top face, arm down
        hole_radius, cap_radius = MEASURING_HOLE_DIAMETER / 2, CAP_BASE_DIAMETER / 2
        self.window_radius = (hole_radius + (cap_radius - hole_radius) * PRESS_PLATE_THICKNESS / lens_height
                              + PRESS_WINDOW_CLEARANCE)
        self.holes = (MEASURING_HOLE_1, MEASURING_HOLE_2)
        bar_width, bar_thickness = STEEL_BAR_SECTION
        c, wall = PRESS_POCKET_CLEARANCE, PRESS_POCKET_WALL
        far_edge = self.width - self.inset - wall
        self.long_pocket = (self.length / 2 - STEEL_BAR_LONG / 2 - c, far_edge - bar_width - 2 * c,
                            self.length / 2 + STEEL_BAR_LONG / 2 + c, far_edge)                    # x0, y0, x1, y1
        self.short_pocket = (self.length / 2 - STEEL_BAR_SHORT / 2 - c, self.long_pocket[1] - wall - bar_thickness - 2 * c,
                             self.length / 2 + STEEL_BAR_SHORT / 2 + c, self.long_pocket[1] - wall)   # piece on edge
        self.bar_top = PRESS_POCKET_FLOOR + max(STEEL_BAR_LAYERS * bar_thickness, bar_width)    # above the board

    def bars(self) -> cq.Workplane:
        """The steel pieces in their pockets (local frame), for the clearance checks and the mass."""
        bar_width, bar_thickness = STEEL_BAR_SECTION
        solids = []
        x0, y0, x1, y1 = self.long_pocket
        for layer in range(STEEL_BAR_LAYERS):                    # long pieces, flat, stacked
            solids.append(cq.Workplane("XY").box(STEEL_BAR_LONG, bar_width, bar_thickness)
                          .translate(((x0 + x1) / 2, (y0 + y1) / 2, PRESS_POCKET_FLOOR + bar_thickness * (layer + 0.5))))
        x0, y0, x1, y1 = self.short_pocket                       # the short piece, standing on its edge
        solids.append(cq.Workplane("XY").box(STEEL_BAR_SHORT, bar_thickness, bar_width)
                      .translate(((x0 + x1) / 2, (y0 + y1) / 2, PRESS_POCKET_FLOOR + bar_width / 2)))
        result = solids[0]
        for s in solids[1:]:
            result = result.union(s)
        return result


class PressPlate(Component):
    def __init__(self, layout: PressPlateLayout, name: str = "pressPlate") -> None:
        super().__init__(name)
        self.layout = layout

    def _build(self) -> cq.Workplane:
        lay = self.layout
        plate = (cq.Workplane("XY").box(lay.length - 2 * lay.inset, lay.width - 2 * lay.inset, PRESS_PLATE_THICKNESS,
                                        centered=False).translate((lay.inset, lay.inset, 0)))
        for x, y in lay.holes:
            plate = plate.cut(cq.Workplane("XY").circle(lay.window_radius).extrude(PRESS_PLATE_THICKNESS + 2)
                              .translate((x, y, -1)))
        for x0, y0, x1, y1 in (lay.long_pocket, lay.short_pocket):
            plate = plate.cut(cq.Workplane("XY").box(x1 - x0, y1 - y0, PRESS_PLATE_THICKNESS, centered=False)
                              .translate((x0, y0, PRESS_POCKET_FLOOR)))
        for n, (x, y) in enumerate(lay.holes, 1):
            self.add_port(f"window_{n}", origin=(x, y, PRESS_PLATE_THICKNESS), normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("board_corner", origin=(0, 0, 0), normal=(0, 0, -1), x_dir=(1, 0, 0))
        return plate


def in_printer(solid: cq.Workplane, corner: cq.Vector) -> cq.Workplane:
    """Local frame (x along, y across, z up from the board's top face) -> the printer's frame: along is +x from the
    stopper's board corner, across is -y, and the board's top face is BOARD_THICKNESS above the screen."""
    return solid.mirror("XZ").translate((corner.x, corner.y, BOARD_THICKNESS))


def checks(layout: PressPlateLayout, plate: PressPlate) -> list:
    from microscope_arm_holder import build_all, microscope_envelope
    from sliding_microscope_holder import build_sliding
    problems = []
    solid = plate.build()
    if not solid.val().isValid() or len(solid.solids().vals()) != 1:
        problems.append("the plate is not one valid solid")
    for x, y in layout.holes:
        if not (layout.long_pocket[2] + PRESS_POCKET_WALL < x - layout.window_radius
                or x + layout.window_radius < layout.long_pocket[0] - PRESS_POCKET_WALL
                or layout.long_pocket[1] - PRESS_POCKET_WALL > y + layout.window_radius):
            problems.append(f"the window at {(x, y)} runs into the long bars' pocket")
        if not (layout.short_pocket[2] + PRESS_POCKET_WALL < x - layout.window_radius
                or x + layout.window_radius < layout.short_pocket[0] - PRESS_POCKET_WALL):
            problems.append(f"the window at {(x, y)} runs into the short bars' pocket")
    if layout.short_pocket[1] < layout.inset + PRESS_POCKET_WALL:
        problems.append("the short bars' pocket runs past the plate's near edge")
    printer, stop, holder, adapter = build_all()
    corner = stop.port("board_corner").origin
    load = in_printer(solid.union(layout.bars()), corner)
    lifted = load.translate((0, 0, PRESS_ARM_CLEARANCE))          # a gap of PRESS_ARM_CLEARANCE: lift, then touch-test
    down = (0, 0, -printer.spec.arm_descent)
    sliding = build_sliding()
    s_layout, frame, rail, carriage = sliding[3], sliding[4], sliding[5], sliding[6]
    on_the_arm = {"the fixed holder": holder.world(), "the adapter": adapter.world(),
                  "microscope 1 (fixed holder)": microscope_envelope(holder, holder.targets[0]),
                  "microscope 2 (fixed holder)": microscope_envelope(holder, holder.targets[1]),
                  "the sliding holder's frame": frame.world(), "its rail": rail.world(), "its carriage": carriage.world(),
                  "microscope 1 (sliding holder)": microscope_envelope(s_layout.fixed, s_layout.t1),
                  "microscope 2 (sliding holder)": microscope_envelope(s_layout.fixed, s_layout.t2),
                  "the printer's arm": printer.world()}
    for name, part in on_the_arm.items():
        part = part.translate(down) if name != "the printer's arm" else part
        if lifted.val().intersect(part.val()).Volume() > 0.01:
            problems.append(f"the plate or its bars come within {PRESS_ARM_CLEARANCE} mm of {name} with the arm down")
    if in_printer(solid, corner).val().intersect(stop.world().val()).Volume() > 0.001:
        problems.append("the plate touches the stopper")
    problems += plate.print_problems(PRESS_PLATE_FACE_DOWN, MAX_UNSUPPORTED_WIDTH)
    return problems


def masses(layout: PressPlateLayout, plate: PressPlate) -> tuple:
    steel = layout.bars().val().Volume() / 1000 * STEEL_DENSITY
    resin = plate.build().val().Volume() / 1000 * RESIN_DENSITY
    return steel, resin


if __name__ == "__main__":
    layout = PressPlateLayout()
    plate = PressPlate(layout)
    problems = checks(layout, plate)
    if problems:
        raise SystemExit("press plate: " + "; ".join(problems))
    plate.export(os.path.join(HERE, "press_plate.stl"), face_down=PRESS_PLATE_FACE_DOWN)   # print position
    steel, resin = masses(layout, plate)
    box = plate.bounding_box()
    print(f"press_plate.stl: {box.xlen:.1f} x {box.ylen:.1f} x {box.zlen:.1f} mm, about {resin:.0f} g of resin; windows "
          f"{2 * layout.window_radius:.1f} mm across over both measuring holes")
    print(f"steel: {STEEL_BAR_LAYERS} x {STEEL_BAR_LONG:g} mm and 1 x {STEEL_BAR_SHORT:g} mm of {STEEL_BAR_SECTION[0]:g} x "
          f"{STEEL_BAR_SECTION[1]:g} mm flat bar = {steel:.0f} g; on the board with the plate: {steel + resin:.0f} g; "
          f"top of the bars {layout.bar_top + BOARD_THICKNESS:.1f} mm above the screen")
