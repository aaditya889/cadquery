"""Sliding drill template: drills the two measuring holes 4.5 mm from each short end of any blank from
TEMPLATE_SHORTEST_BOARD to TEMPLATE_LONGEST_BOARD long, so they are symmetric and a two-sided board turned end for end
puts each hole where the other was. Nothing to measure: the carriage's lip finds the board's far end.

    sliding_drill_template.stl    the bar: lips against the board's near short end and its long edge, guide 1, the
                                  drill slot, and the back wall with the clamp slot. Stands on its near end to print
                                  (every slot then grows straight up), no supports.
    drill_guide_carriage.stl      guide 2, with a key that runs in the drill slot and a lip that stops on the board's
                                  far end; two captive nuts (dropped in from the top). Top face down, no supports.
    template_clamp_bar.stl        the long washer under the two bolt heads. Flat.

Use: lay the bar on the blank, lips against the near short end and the long edge. Slide the carriage until its lip
touches the far end, hold it there and tighten the two bolts behind the back wall. Clamp the lot to scrap wood and
drill through both guides as with the fixed template. In adiapp, hole 2 is then (board length - 4.5, 4.5).

Every number is in fixture_settings.py.  Run:  python3 sliding_drill_template.py   (--show: play it in OCP CAD Viewer)
"""
import os
import sys

import cadquery as cq

from fixture_settings import *  # noqa: F401,F403  (every number; also puts the library on the path)
from component_framework import Component, Slide, fuse_all, sweep_collisions, export_motion_gif, show_motion, export_assembly_description
from features import ClampBar, add_captive_nut_hole, add_clamp_slot
from hardware.standards import get_fastener

HERE = os.path.dirname(os.path.abspath(__file__))
BOLT = get_fastener(SLIDE_FASTENER)
HOLE_IN = MEASURING_HOLE_1[0]                     # each hole this far from its own short end
HOLE_ACROSS = MEASURING_HOLE_1[1]                 # and this far from the long edge


class TemplateLayout:
    """Shared positions. Local frame as the fixed template: x along the long edge from the near end, y across from
    the long edge, z up from the board's top face."""

    def __init__(self) -> None:
        self.width = TEMPLATE_WIDTH
        self.top = TEMPLATE_BAR_THICKNESS + TEMPLATE_CARRIAGE_HEIGHT
        self.z_bolt = TEMPLATE_BAR_THICKNESS + TEMPLATE_CARRIAGE_HEIGHT / 2
        self.wall_front, self.wall_back = self.width, self.width + TEMPLATE_WALL_THICKNESS
        self.nut_flats = BOLT.nut_width + NUT_ALLOWANCE
        self.half = TEMPLATE_CLAMP_BOLT_OFFSET + self.nut_flats / 2 + 2.5          # the carriage's half length
        self.block_end = HOLE_IN + 6.0                                             # guide 1's block
        self.g_min = TEMPLATE_SHORTEST_BOARD - HOLE_IN                             # guide 2's travel
        self.g_max = TEMPLATE_LONGEST_BOARD - HOLE_IN
        self.g_start = MEASURING_HOLE_2[0]                                         # built at the standard 75 mm blank
        self.slot_width = DRILL_KEY_WIDTH + 2 * DRILL_SLOT_CLEARANCE
        self.key_back = DRILL_KEY_WIDTH / 2                                        # key behind guide 2 ...
        self.key_front = HOLE_IN + LIP_THICKNESS                                   # ... and past it, to the lip's end
        self.slot_x = (self.g_min - self.key_back - 0.5, self.g_max + self.key_front + 0.5)
        self.length = max(self.g_max + self.half, self.slot_x[1] + self.slot_width) + 5.0
        self.bolt_tip_y = self.wall_back + CLAMP_BAR_THICKNESS - SLIDE_BOLT_LENGTH
        if self.g_min - self.half < self.block_end + CARRIAGE_GAP:
            raise ValueError("TEMPLATE_SHORTEST_BOARD: the carriage would hit guide 1's block")


def _box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def _guide(x, top):
    """A drill guide hole with a lead-in at its top."""
    hole = cq.Workplane("XY").workplane(offset=-LIP_DEPTH - 1).circle(DRILL_GUIDE_DIAMETER / 2).extrude(top + LIP_DEPTH + 2)
    lead = (cq.Workplane("XY").circle(DRILL_GUIDE_DIAMETER / 2 + 0.6).workplane(offset=0.6)
            .circle(DRILL_GUIDE_DIAMETER / 2).loft().translate((0, 0, top - 0.6)))
    return hole.union(lead).translate((x, HOLE_ACROSS, 0))


class SlidingDrillTemplate(Component):
    """The bar. Ports: "board_corner" (the board's reference corner, on its top face), "guide_1"."""

    def __init__(self, layout: TemplateLayout, name: str = "slidingDrillTemplate") -> None:
        super().__init__(name)
        self.layout = layout

    def _build(self) -> cq.Workplane:
        L = self.layout
        lip = SLIDING_TEMPLATE_LIP
        plate = _box(0, L.length, 0, L.width, 0, TEMPLATE_BAR_THICKNESS)
        front_lip = _box(-LIP_THICKNESS, L.length, -lip, 0, -LIP_DEPTH, TEMPLATE_BAR_THICKNESS)
        end_lip = _box(-LIP_THICKNESS, 0, -lip, L.wall_back, -LIP_DEPTH, L.top)
        block = _box(0, L.block_end, 0, L.width, 0, L.top)
        wall = _box(0, L.length, L.wall_front, L.wall_back, 0, L.top)
        bar = fuse_all(plate, front_lip, end_lip, block, wall)
        y0, y1 = HOLE_ACROSS - L.slot_width / 2, HOLE_ACROSS + L.slot_width / 2
        x0, x1 = L.slot_x
        drill_slot = (cq.Workplane("XY").workplane(offset=-1)                   # its far end pointed (63 degrees),
                      .polyline([(x0, y0), (x1, y0), (x1 + L.slot_width, HOLE_ACROSS), (x1, y1), (x0, y1)])
                      .close().extrude(TEMPLATE_BAR_THICKNESS + 2))              # so it prints standing up
        bar = bar.cut(drill_slot).cut(_guide(HOLE_IN, L.top))
        bar = bar.cut(cq.Workplane("XY").workplane(offset=-LIP_DEPTH - 1).circle(CORNER_RELIEF)
                      .extrude(L.top + LIP_DEPTH + 2))                            # burr relief in the corner
        slot_place = cq.Location(cq.Plane(origin=((L.g_min + L.g_max) / 2, L.wall_back, L.z_bolt), xDir=(1, 0, 0),
                                          normal=(0, 1, 0)))
        bar = add_clamp_slot(slot_place, part=bar, length=(L.g_max - L.g_min) + 2 * TEMPLATE_CLAMP_BOLT_OFFSET,
                             fastener=SLIDE_FASTENER, depth=TEMPLATE_WALL_THICKNESS + 1)
        self.add_port("board_corner", origin=(0, 0, 0), normal=(0, 0, -1), x_dir=(1, 0, 0))
        self.add_port("guide_1", origin=(HOLE_IN, HOLE_ACROSS, L.top), normal=(0, 0, 1), x_dir=(1, 0, 0))
        return bar


class DrillGuideCarriage(Component):
    """Guide 2, built for the standard 75 mm blank. Ports: "guide_2", "lip" (its face against the board's far end)."""

    def __init__(self, layout: TemplateLayout, name: str = "drillGuideCarriage") -> None:
        super().__init__(name)
        self.layout = layout

    def _build(self) -> cq.Workplane:
        L, g = self.layout, self.layout.g_start
        board_end = g + HOLE_IN
        body = _box(g - L.half, g + L.half, -SLIDING_TEMPLATE_LIP, L.wall_front, TEMPLATE_BAR_THICKNESS, L.top)
        k0, k1 = HOLE_ACROSS - DRILL_KEY_WIDTH / 2, HOLE_ACROSS + DRILL_KEY_WIDTH / 2
        key = _box(g - L.key_back, board_end, k0, k1, 0.3, TEMPLATE_BAR_THICKNESS + 0.5)   # 0.3 mm above the board
        lip = _box(board_end, board_end + LIP_THICKNESS, k0, k1, -LIP_DEPTH, TEMPLATE_BAR_THICKNESS + 0.5)
        carriage = fuse_all(body, key, lip).cut(_guide(g, L.top))
        depth = L.wall_front - L.bolt_tip_y + 1.0
        nut_at = L.wall_front - L.bolt_tip_y - (BOLT.nut_thickness + NUT_ALLOWANCE) - 0.8
        for side in (-1, 1):
            place = cq.Location(cq.Plane(origin=(g + side * TEMPLATE_CLAMP_BOLT_OFFSET, L.wall_front, L.z_bolt),
                                         xDir=(-1, 0, 0), normal=(0, 1, 0)))           # frame y points up
            carriage = add_captive_nut_hole(place, part=carriage, fastener=SLIDE_FASTENER, depth=depth, nut_at=nut_at,
                                            entry=L.top - L.z_bolt + 1.0, allowance=NUT_ALLOWANCE)
        self.add_port("guide_2", origin=(g, HOLE_ACROSS, L.top), normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("lip", origin=(board_end, HOLE_ACROSS, 0), normal=(-1, 0, 0), x_dir=(0, 1, 0))
        return carriage


def template_clamp_hardware(layout: TemplateLayout):
    g = layout.g_start
    bar = ClampBar(2 * TEMPLATE_CLAMP_BOLT_OFFSET, fastener=SLIDE_FASTENER, thickness=CLAMP_BAR_THICKNESS,
                   width=layout.top - 2.0, name="templateClampBar")
    bar.location = cq.Location(cq.Plane(origin=(g, layout.wall_back, layout.z_bolt), xDir=(1, 0, 0), normal=(0, 1, 0)))
    head_y = layout.wall_back + CLAMP_BAR_THICKNESS
    bolts = [cq.Workplane("XZ").circle(BOLT.nominal_dia / 2).extrude(SLIDE_BOLT_LENGTH)
             .union(cq.Workplane("XZ").circle(BOLT.head_dia / 2).extrude(-BOLT.head_height))
             .translate((g + side * TEMPLATE_CLAMP_BOLT_OFFSET, head_y, layout.z_bolt)) for side in (-1, 1)]
    return bar, fuse_all(*bolts)


def build_template():
    layout = TemplateLayout()
    template, carriage = SlidingDrillTemplate(layout), DrillGuideCarriage(layout)
    bar, bolts = template_clamp_hardware(layout)
    slide = Slide(carriage, direction=(1, 0, 0), travel=(layout.g_min - layout.g_start, layout.g_max - layout.g_start),
                  riders=(bar, bolts), name="guide 2")
    return layout, template, carriage, bar, bolts, slide


def checks(layout, template, carriage, bar, bolts, slide) -> list:
    problems = []
    for part in (template, carriage, bar):
        if not part.build().val().isValid() or len(part.build().solids().vals()) != 1:
            problems.append(f"{part.name}: not one valid solid")
    if not layout.g_min <= layout.g_start <= layout.g_max:
        problems.append("the standard 75 mm blank is outside guide 2's travel")
    if layout.length > FRAME_LENGTH:
        problems.append(f"the bar is {layout.length:.1f} mm long, more than the {FRAME_LENGTH:g} mm the printer takes")
    problems += sweep_collisions(slide, {"the bar": template}, step=SLIDE_CHECK_STEP)
    for part, down in ((template, SLIDING_TEMPLATE_FACE_DOWN), (carriage, TEMPLATE_CARRIAGE_FACE_DOWN),
                       (bar, CLAMP_BAR_FACE_DOWN)):
        problems += [f"{part.name}: {p}" for p in part.print_problems(down, MAX_UNSUPPORTED_WIDTH)]
    return problems


if __name__ == "__main__":
    layout, template, carriage, bar, bolts, slide = build_template()
    if "--show" in sys.argv:                           # only show the parts moving: no checks, no files written
        print("building the parts and sending them to OCP CAD Viewer ...", flush=True)
        show_motion(fixed=[template], slides=[slide],
                    colours={"slidingDrillTemplate": "orange", "drillGuideCarriage": "tomato",
                             "templateClampBar": "gold"})
        raise SystemExit(0)
    problems = checks(layout, template, carriage, bar, bolts, slide)
    suffix = "_FAILED_CHECKS_do_not_print" if problems else ""
    for name in ("sliding_drill_template", "drill_guide_carriage", "template_clamp_bar"):
        for old in (f"{name}.stl", f"{name}_FAILED_CHECKS_do_not_print.stl"):
            if os.path.exists(os.path.join(HERE, old)):
                os.remove(os.path.join(HERE, old))
    template.export(os.path.join(HERE, f"sliding_drill_template{suffix}.stl"), face_down=SLIDING_TEMPLATE_FACE_DOWN)
    carriage.export(os.path.join(HERE, f"drill_guide_carriage{suffix}.stl"), face_down=TEMPLATE_CARRIAGE_FACE_DOWN)
    bar.export(os.path.join(HERE, f"template_clamp_bar{suffix}.stl"), face_down=CLAMP_BAR_FACE_DOWN)
    export_assembly_description(HERE, "sliding_drill_template",
                                printed=[(template, f"sliding_drill_template{suffix}.stl"),
                                         (carriage, f"drill_guide_carriage{suffix}.stl"),
                                         (bar, f"template_clamp_bar{suffix}.stl")],
                                commands={"build": "python3 sliding_drill_template.py",
                                          "show_motion": "python3 show_fixture_motion.py sliding_drill_template"},
                                colours={"slidingDrillTemplate": "orange", "drillGuideCarriage": "tomato",
                                         "templateClampBar": "gold"})
    gif = export_motion_gif(os.path.join(HERE, "sliding_drill_template_motion.gif"), fixed=[template], slides=[slide])
    print(f"sliding_drill_template.stl: {layout.length + LIP_THICKNESS:.1f} mm long; drill_guide_carriage.stl; "
          f"template_clamp_bar.stl; {os.path.basename(gif)}")
    print(f"blanks from {TEMPLATE_SHORTEST_BOARD:g} to {TEMPLATE_LONGEST_BOARD:g} mm long: holes {HOLE_IN:g} mm from "
          f"each end, {HOLE_ACROSS:g} mm from the long edge; 2 x M3 x {SLIDE_BOLT_LENGTH:g} bolts and nuts")
    if problems:
        raise SystemExit("CHECKS FAILED, do not print: " + "; ".join(problems))
    print("all checks passed")
