"""Sliding microscope holder: socket 1 fixed over hole 1, socket 2 on a carriage that slides along the frame and is
clamped by two M3 bolts, so hole 2 can be anywhere from about 47 to 106 mm from the end bar (two-sided blanks from
about 51 to 110 mm long). It hangs from the arm through the same adapter as the fixed holder.

    sliding_microscope_holder.stl   the frame: back beam (bolted under the adapter), socket 1, end bridge.
                                    Top face down, no supports.
    sliding_holder_rail.stl         the front wall with the clamp slot, bolted across the frame's front with 4 bolts
                                    (nuts dropped into socket 1's block and the bridge). Front face down, no supports.
    socket_carriage.stl             socket 2 on a block with two captive nuts (drop the nuts in from the top).
                                    Top face down, no supports.
    clamp_bar.stl                   the long washer under the two bolt heads. Flat.
    sliding_microscope_holder_motion.gif   the carriage moving through its whole travel (a check you can see).

Setting up: loosen the two bolts at the front, slide the carriage until the end of its hook nearer socket 1 points at
the blank's length on the rail's scale, then, watching the live picture, nudge it until hole 2 sits in the middle and
tighten (firm, short end of the hex key). Socket 1 never moves.

Every number is in fixture_settings.py. The script stops with a message if the carriage, its bolts or the microscope
in it would hit anything anywhere along the travel (checked every SLIDE_CHECK_STEP mm), or if a part would print over
nothing.  Run:  python3 sliding_microscope_holder.py   (add --show to play the motion in OCP CAD Viewer)
"""
import dataclasses
import math
import os
import sys

import cadquery as cq

from fixture_settings import *  # noqa: F401,F403  (every number; also puts the library on the path)
from component_framework import Component, Slide, fuse_all, sweep_collisions, export_motion_gif, show_motion, \
    export_assembly_description
from features import DropInSocket, ClampBar, add_captive_nut_hole, add_clamp_slot, add_linear_scale
from hardware.standards import get_fastener
from microscope_arm_holder import HERE, MicroscopeArmHolder, build_all, microscope_envelope

BOLT = get_fastener(SLIDE_FASTENER)


class Layout:
    """Every position the frame and the carriage share, worked out once from the printer, stopper and adapter."""

    def __init__(self, printer, stop, adapter) -> None:
        self.fixed = MicroscopeArmHolder(printer, stop, adapter)          # heights, socket size, adapter bolts
        f = self.fixed
        self.t1, self.t2 = f.targets                                      # socket 1, and socket 2 where it starts
        self.radius = f.socket.outer_diameter / 2
        self.end_bar_x = stop.port("measuring_hole_1").origin.x - MEASURING_HOLE_1[0]
        self.wall_back = self.t1.y + self.radius + CARRIAGE_GAP
        self.wall_front = self.wall_back + FRONT_WALL_THICKNESS
        self.beam_front = self.t1.y - self.radius - CARRIAGE_GAP
        self.beam_back = f.base_rect[2]                                   # the adapter flange's back edge
        self.x_left = self.t1.x - self.radius
        self.x_right = self.x_left + FRAME_LENGTH
        self.z_bottom, self.z_top = f.socket_bottom, f.socket_top
        self.carriage_top = self.z_top - CARRIAGE_GAP              # clear of the adapter's flange it passes under
        self.rail_top = self.carriage_top - CARRIAGE_HOOK            # the carriage's hook rests on this edge
        self.z_bolt = (self.z_bottom + self.rail_top) / 2
        self.nut_flats = BOLT.nut_width + NUT_ALLOWANCE
        self.carriage_half = max(self.radius, CLAMP_BOLT_OFFSET + self.nut_flats / 2 + 2.5)
        self.socket1_block_right = self.t1.x + self.radius + SOCKET1_BLOCK_EXTRA
        self.joint_x = (self.socket1_block_right - self.nut_flats / 2 - 1.8, self.x_right - FRAME_BRIDGE_WIDTH / 2)
        self.joint_z = (self.z_bolt - RAIL_JOINT_SPREAD, self.z_bolt + RAIL_JOINT_SPREAD)
        self.rail_x = (self.joint_x[0] - 6.0, self.x_right)
        self.x_min = self.socket1_block_right + CARRIAGE_GAP + self.carriage_half      # socket 2's travel (its axis)
        self.x_max = self.x_right - FRAME_BRIDGE_WIDTH - CARRIAGE_GAP - self.carriage_half
        self.bolt_tip_y = self.wall_front + CLAMP_BAR_THICKNESS - SLIDE_BOLT_LENGTH
        self.joint_tip_y = self.wall_front - SLIDE_BOLT_LENGTH            # the rail's bolts (heads on the rail)

    def hole_2_range(self):
        return self.x_min - self.end_bar_x, self.x_max - self.end_bar_x

    def board_length_range(self):
        """The two-sided blank lengths socket 2 reaches: hole 2 sits MEASURING_HOLE_1[0] from the blank's far end."""
        return tuple(h + MEASURING_HOLE_1[0] for h in self.hole_2_range())

    def scale_zero_x(self):
        """Where a blank length of 0 would read on the rail's scale: the scale is read at the carriage hook's end
        nearer socket 1, which sits at socket 2's axis less carriage_half."""
        return self.end_bar_x - MEASURING_HOLE_1[0] - self.carriage_half


def _box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def _socket_block(layout, centre, x0, x1, y0, y1, top):
    """A block around a socket, its hole ending inside the socket's wall (no coincident faces), behind the fingers."""
    return (_box(x0, x1, y0, y1, layout.z_bottom, top)
            .cut(cq.Workplane("XY").workplane(offset=layout.z_bottom - 1)
                 .circle(layout.fixed.guide / 2 + SOCKET_WALL / 2).extrude(layout.z_top - layout.z_bottom + 2)
                 .translate((centre.x, centre.y, 0))))


class SlidingHolderFrame(Component):
    """The frame, in the printer's frame. Ports: "adapter_face", "seat_1", "wall_front" (the clamp slot's middle)."""

    def __init__(self, layout: Layout, name: str = "slidingHolderFrame") -> None:
        super().__init__(name)
        self.layout = layout

    def _build(self) -> cq.Workplane:
        L, f = self.layout, self.layout.fixed
        plate_bottom = L.z_top - HOLDER_PLATE_THICKNESS
        beam = _box(L.x_left, L.x_right, L.beam_back, L.beam_front, plate_bottom, L.z_top)
        socket1 = DropInSocket(SEAT_DIAMETER, f.guide, SEAT_THICKNESS, L.z_top - L.z_bottom, SOCKET_WALL,
                               fingers=dataclasses.replace(FINGERS, first_angle=SLIDING_FINGER_ANGLE), name="socket1").translate((L.t1.x, L.t1.y, L.z_bottom))
        block1 = _socket_block(L, L.t1, L.x_left, L.socket1_block_right, L.beam_front - 1, L.wall_back, L.z_top)
        bridge = _box(L.x_right - FRAME_BRIDGE_WIDTH, L.x_right, L.beam_front - 1, L.wall_back, L.z_bottom, L.z_top)
        frame = fuse_all(beam, block1, bridge, socket1.world())
        depth = L.wall_back - L.joint_tip_y + 1.0
        nut_at = L.wall_back - L.joint_tip_y - (BOLT.nut_thickness + NUT_ALLOWANCE) - 0.8
        for x in L.joint_x:                                    # the rail's bolts: nuts dropped in from below / above
            for z, x_dir, room in ((L.joint_z[0], (1, 0, 0), L.joint_z[0] - L.z_bottom),
                                   (L.joint_z[1], (-1, 0, 0), L.z_top - L.joint_z[1])):
                place = cq.Location(cq.Plane(origin=(x, L.wall_back, z), xDir=x_dir, normal=(0, 1, 0)))
                frame = add_captive_nut_hole(place, part=frame, fastener=SLIDE_FASTENER, depth=depth, nut_at=nut_at,
                                             entry=room + 1.0, allowance=NUT_ALLOWANCE, hole=RAIL_JOINT_HOLE)
        nut_af, nut_t = f_nut = (get_fastener(HOLDER_FASTENER).nut_width + NUT_ALLOWANCE,
                                 get_fastener(HOLDER_FASTENER).nut_thickness + NUT_ALLOWANCE)
        hole = get_fastener(HOLDER_FASTENER).clearance_hole
        for x, y in f.bolts:                                   # the adapter's bolts, nuts in pockets underneath
            frame = (frame.cut(cq.Workplane("XY").workplane(offset=plate_bottom - 1).circle(hole / 2)
                               .extrude(HOLDER_PLATE_THICKNESS + 2).translate((x, y, 0)))
                     .cut(cq.Workplane("XY").workplane(offset=plate_bottom - 0.01)
                          .polygon(6, nut_af / 0.8660254).extrude(nut_t).translate((x, y, 0))))
        bx0, bx1, by0, by1 = f.base_rect
        self.add_port("adapter_face", origin=((bx0 + bx1) / 2, (by0 + by1) / 2, L.z_top), normal=(0, 0, 1),
                      x_dir=(1, 0, 0))
        self.add_port("seat_1", origin=(L.t1.x, L.t1.y, f.seat_z), normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("rail_seat", origin=((L.x_min + L.x_max) / 2, L.wall_back, L.z_bolt), normal=(0, 1, 0),
                      x_dir=(1, 0, 0))
        return frame


class SlidingHolderRail(Component):
    """The front wall: the carriage is clamped to its back face through its slot. Its top face carries a scale in
    blank length (mm), read at the carriage hook's end nearer socket 1. Built in place, in the printer's frame.
    Ports: "back" (the face against the frame and the carriage)."""

    def __init__(self, layout: Layout, name: str = "slidingHolderRail") -> None:
        super().__init__(name)
        self.layout = layout

    def _build(self) -> cq.Workplane:
        L = self.layout
        rail = _box(L.rail_x[0], L.rail_x[1], L.wall_back, L.wall_front, L.z_bottom, L.rail_top)
        slot_centre = cq.Location(cq.Plane(origin=((L.x_min + L.x_max) / 2, L.wall_front, L.z_bolt),
                                           xDir=(1, 0, 0), normal=(0, 1, 0)))
        rail = add_clamp_slot(slot_centre, part=rail, length=(L.x_max - L.x_min) + 2 * CLAMP_BOLT_OFFSET,
                              fastener=SLIDE_FASTENER, depth=FRONT_WALL_THICKNESS + 1)
        for x in L.joint_x:
            for z in L.joint_z:
                rail = rail.cut(cq.Workplane("XZ").circle(RAIL_JOINT_HOLE / 2).extrude(-(FRONT_WALL_THICKNESS + 2))
                                .translate((x, L.wall_back - 1, z)))
        low, high = L.board_length_range()                    # the scale: blank length, read at the hook's end
        scale_zero = cq.Location(cq.Plane(origin=(L.scale_zero_x(), L.wall_front, L.rail_top), xDir=(-1, 0, 0),
                                          normal=(0, 0, 1)))  # upright and left to right seen from the front
        rail = add_linear_scale(scale_zero, part=rail, start=math.ceil(low), stop=math.floor(high), unit=-1.0)
        self.add_port("back", origin=((L.rail_x[0] + L.rail_x[1]) / 2, L.wall_back, L.z_bolt), normal=(0, -1, 0),
                      x_dir=(1, 0, 0))
        return rail


class SocketCarriage(Component):
    """Socket 2 on its block, built where socket 2 starts (over the standard hole 2). Ports: "seat", "front"."""

    def __init__(self, layout: Layout, name: str = "socketCarriage") -> None:
        super().__init__(name)
        self.layout = layout

    def _build(self) -> cq.Workplane:
        L, f, t = self.layout, self.layout.fixed, self.layout.t2
        fingers = dataclasses.replace(FINGERS, first_angle=SLIDING_FINGER_ANGLE)
        socket = DropInSocket(SEAT_DIAMETER, f.guide, SEAT_THICKNESS, L.carriage_top - L.z_bottom, SOCKET_WALL,
                              fingers=fingers, name="socket2").translate((t.x, t.y, L.z_bottom))
        block = _socket_block(L, t, t.x - L.carriage_half, t.x + L.carriage_half, t.y, L.wall_back, L.carriage_top)
        hook = _box(t.x - L.carriage_half, t.x + L.carriage_half, L.wall_back - 1, L.wall_front, L.rail_top,
                    L.carriage_top)                                   # rests on the rail's top edge
        carriage = fuse_all(block, hook, socket.world())
        depth = L.wall_back - L.bolt_tip_y + 1.0                       # the hole runs 1 mm past the bolt's tip
        nut_at = L.wall_back - L.bolt_tip_y - (BOLT.nut_thickness + NUT_ALLOWANCE) - 0.8   # the tip clears the nut
        for side in (-1, 1):
            place = cq.Location(cq.Plane(origin=(t.x + side * CLAMP_BOLT_OFFSET, L.wall_back, L.z_bolt),
                                         xDir=(-1, 0, 0), normal=(0, 1, 0)))           # frame y points up
            carriage = add_captive_nut_hole(place, part=carriage, fastener=SLIDE_FASTENER, depth=depth, nut_at=nut_at,
                                            entry=L.carriage_top - L.z_bolt + 1.0, allowance=NUT_ALLOWANCE)
        self.add_port("seat", origin=(t.x, t.y, f.seat_z), normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("front", origin=(t.x, L.wall_back, L.z_bolt), normal=(0, 1, 0), x_dir=(1, 0, 0))
        return carriage


def clamp_hardware(layout: Layout):
    """The clamp bar and the two bolts, placed on the wall's front at the carriage's starting position."""
    t = layout.t2
    bar = ClampBar(2 * CLAMP_BOLT_OFFSET, fastener=SLIDE_FASTENER, thickness=CLAMP_BAR_THICKNESS)
    bar.location = cq.Location(cq.Plane(origin=(t.x, layout.wall_front, layout.z_bolt), xDir=(1, 0, 0),
                                        normal=(0, 1, 0)))
    head_y = layout.wall_front + CLAMP_BAR_THICKNESS
    bolts = []
    for side in (-1, 1):
        x = t.x + side * CLAMP_BOLT_OFFSET
        shank = (cq.Workplane("XZ").circle(BOLT.nominal_dia / 2).extrude(SLIDE_BOLT_LENGTH)
                 .translate((x, head_y, layout.z_bolt)))                 # "XZ" extrudes towards -y
        head = (cq.Workplane("XZ").circle(BOLT.head_dia / 2).extrude(-BOLT.head_height)
                .translate((x, head_y, layout.z_bolt)))
        bolts.append(shank.union(head))
    return bar, fuse_all(*bolts)


def rail_bolts(layout: Layout):
    """The rail's four bolts (fixed), heads on the rail's front."""
    bolts = []
    for x in layout.joint_x:
        for z in layout.joint_z:
            bolts.append(cq.Workplane("XZ").circle(BOLT.nominal_dia / 2).extrude(SLIDE_BOLT_LENGTH)
                         .translate((x, layout.wall_front, z))
                         .union(cq.Workplane("XZ").circle(BOLT.head_dia / 2).extrude(-BOLT.head_height)
                                .translate((x, layout.wall_front, z))))
    return fuse_all(*bolts)


def build_sliding():
    printer, stop, _, adapter = build_all()
    layout = Layout(printer, stop, adapter)
    frame, rail, carriage = SlidingHolderFrame(layout), SlidingHolderRail(layout), SocketCarriage(layout)
    bar, bolts = clamp_hardware(layout)
    scope_2 = microscope_envelope(layout.fixed, layout.t2)
    slide = Slide(carriage, direction=(1, 0, 0), travel=(layout.x_min - layout.t2.x, layout.x_max - layout.t2.x),
                  riders=(bar, bolts, scope_2), name="socket 2")
    return printer, stop, adapter, layout, frame, rail, carriage, bar, bolts, slide


def checks(printer, stop, adapter, layout, frame, rail, carriage, bar, bolts, slide) -> list:
    problems = []
    for part in (frame, rail, carriage, bar):
        if not part.build().val().isValid() or len(part.build().solids().vals()) != 1:
            problems.append(f"{part.name}: not one valid solid")
    if not layout.x_min <= layout.t2.x <= layout.x_max:
        problems.append("the standard hole 2 is outside socket 2's travel")
    standard = MEASURING_HOLE_2[0] + MEASURING_HOLE_1[0]        # the standard blank, holes 4.5 mm from each end
    if abs(layout.scale_zero_x() + standard - (layout.t2.x - layout.carriage_half)) > 1e-6:
        problems.append("the rail's scale does not read the standard blank's length at the carriage's hook")
    nut_half = (get_fastener(HOLDER_FASTENER).nut_width + NUT_ALLOWANCE) / 2       # the pockets' flats face +-y
    for x, y in layout.fixed.bolts:                            # the adapter's nuts must sit inside the beam
        wall = min(layout.beam_front - (y + nut_half), (y - nut_half) - layout.beam_back)
        if wall < MIN_NUT_WALL:
            problems.append(f"the adapter bolt at x {x:.1f} leaves {wall:.2f} mm of resin round its nut in the frame's "
                            f"beam (at least {MIN_NUT_WALL}): move it with ADAPTER_FRONT_BOLT_INSET / ADAPTER_BOLT_INSET")
    if layout.bolt_tip_y < layout.t2.y + layout.fixed.guide / 2 - 0.01 and CLAMP_BOLT_OFFSET < layout.fixed.guide / 2:
        problems.append("a clamp bolt would reach into the microscope's bore")
    scope_1 = microscope_envelope(layout.fixed, layout.t1)
    fixed_bolts = rail_bolts(layout)
    for part in (frame, rail):
        for name, other in (("the printer", printer), ("the adapter", adapter), ("microscope 1", scope_1),
                            ("the frame" if part is rail else "the rail", rail if part is frame else frame)):
            a, b = part.world().val(), (other.world() if hasattr(other, "world") else other).val()
            if a.intersect(b).Volume() > 0.01:
                problems.append(f"{part.name} hits {name}")
    if fixed_bolts.val().intersect(fuse_all(frame.world(), rail.world()).val()).Volume() > 0.01:
        problems.append("a rail bolt runs into solid resin (its hole or nut pocket is missing)")
    raised_stop = stop.world().translate((0, 0, printer.spec.arm_descent))   # the arm comes down: lift the stop instead
    adapter_bolts = fuse_all(*(cq.Workplane("XY").circle(BOLT.nominal_dia / 2).extrude(SLIDE_BOLT_LENGTH)
                               .translate((adapter.port(f"bolt_{n}").origin.x, adapter.port(f"bolt_{n}").origin.y,
                                           adapter.port(f"bolt_{n}").origin.z + ADAPTER_BASE_THICKNESS
                                           - SLIDE_BOLT_LENGTH)) for n in range(1, 5)))
    # everything the carriage slides past must stay CARRIAGE_GAP away (touching would rub); the rail it is clamped to
    # and hangs on may touch it, but not overlap
    problems += sweep_collisions(slide, {"the printer (arm, tongue, knob)": printer, "the adapter": adapter,
                                         "the adapter's bolts": adapter_bolts, "the frame": frame,
                                         "the rail's bolts": fixed_bolts, "microscope 1": scope_1,
                                         "the stopper": raised_stop},
                                 step=SLIDE_CHECK_STEP, clearance=CARRIAGE_GAP - 0.01)
    problems += sweep_collisions(slide, {"the rail": rail}, step=SLIDE_CHECK_STEP)
    if bolts.val().intersect(slide.riders[2].val()).Volume() > 0.01:
        problems.append("a clamp bolt reaches the microscope")
    for part, down in ((frame, SLIDING_HOLDER_FACE_DOWN), (rail, RAIL_FACE_DOWN), (carriage, CARRIAGE_FACE_DOWN),
                       (bar, CLAMP_BAR_FACE_DOWN)):
        problems += [f"{part.name}: {p}" for p in part.print_problems(down, MAX_UNSUPPORTED_WIDTH)]
    return problems


if __name__ == "__main__":
    printer, stop, adapter, layout, frame, rail, carriage, bar, bolts, slide = build_sliding()
    if "--show" in sys.argv:                           # only show the parts moving: no checks, no files written
        print("building the parts and sending them to OCP CAD Viewer ...", flush=True)
        show_motion(fixed=[printer, stop, adapter, frame, rail], slides=[slide],
                    colours={"slidingHolderFrame": "orange", "slidingHolderRail": "darkorange", "socketCarriage": "tomato", "clampBar": "gold",
                             "photonMono4Ultra": "gray", "exposureCornerStop": "lightsteelblue",
                             "microscopeArmAdapter": "gold"})
        raise SystemExit(0)
    problems = checks(printer, stop, adapter, layout, frame, rail, carriage, bar, bolts, slide)
    suffix = "_FAILED_CHECKS_do_not_print" if problems else ""
    for name in ("sliding_microscope_holder", "sliding_holder_rail", "socket_carriage", "clamp_bar"):
        for old in (f"{name}.stl", f"{name}_FAILED_CHECKS_do_not_print.stl"):
            if os.path.exists(os.path.join(HERE, old)):
                os.remove(os.path.join(HERE, old))
    frame.export(os.path.join(HERE, f"sliding_microscope_holder{suffix}.stl"), face_down=SLIDING_HOLDER_FACE_DOWN)
    rail.export(os.path.join(HERE, f"sliding_holder_rail{suffix}.stl"), face_down=RAIL_FACE_DOWN)
    carriage.export(os.path.join(HERE, f"socket_carriage{suffix}.stl"), face_down=CARRIAGE_FACE_DOWN)
    bar.export(os.path.join(HERE, f"clamp_bar{suffix}.stl"), face_down=CLAMP_BAR_FACE_DOWN)
    export_assembly_description(HERE, "sliding_microscope_holder",
                                printed=[(frame, f"sliding_microscope_holder{suffix}.stl"),
                                         (rail, f"sliding_holder_rail{suffix}.stl"),
                                         (carriage, f"socket_carriage{suffix}.stl"), (bar, f"clamp_bar{suffix}.stl"),
                                         (adapter, "microscope_arm_adapter.stl")],
                                context=[stop, printer],
                                commands={"build": "python3 sliding_microscope_holder.py",
                                          "show_motion": "python3 show_fixture_motion.py sliding_microscope_holder"},
                                colours={"slidingHolderFrame": "orange", "slidingHolderRail": "darkorange",
                                         "socketCarriage": "tomato", "clampBar": "gold", "microscopeArmAdapter": "gold",
                                         "exposureCornerStop": "lightsteelblue", "photonMono4Ultra": "gray"})
    gif = export_motion_gif(os.path.join(HERE, "sliding_microscope_holder_motion.gif"),
                            fixed=[frame, rail, adapter, stop, microscope_envelope(layout.fixed, layout.t1)],
                            slides=[slide])                   # the same view as the assembly picture
    low, high = layout.hole_2_range()
    fb = frame.bounding_box()
    print(f"sliding_microscope_holder.stl: {fb.xlen:.1f} x {fb.ylen:.1f} x {fb.zlen:.1f} mm; sliding_holder_rail.stl; "
          f"socket_carriage.stl; clamp_bar.stl; {os.path.basename(gif)}")
    print(f"socket 2 travels {slide.travel[1] - slide.travel[0]:.1f} mm: hole 2 from {low:.1f} to {high:.1f} mm from "
          f"the end bar, so two-sided blanks from {low + MEASURING_HOLE_1[0]:.1f} to {high + MEASURING_HOLE_1[0]:.1f} mm "
          f"long; checked every {SLIDE_CHECK_STEP:g} mm. 10 x M3 x {SLIDE_BOLT_LENGTH:g} bolts and nuts in all "
          "(4 adapter, 4 rail, 2 clamp)")
    if problems:
        raise SystemExit("CHECKS FAILED, do not print: " + "; ".join(problems))
    print("all checks passed")
