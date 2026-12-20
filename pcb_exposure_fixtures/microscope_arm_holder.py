"""Microscope holder on the printer's Z arm: holds the USB microscope straight down over each standard measuring hole.
It hangs from the arm where the build plate used to go, so the microscope moves with the arm and can never collide
with it. The microscope drops into a socket and lifts out: nothing to clamp or screw.

    microscope_arm_holder.stl    a plate with one drop-in socket over each measuring hole (the library's DropInSocket:
                                 the cap passes the seat ring, the widening body rests on it and is centred by it, a
                                 guide above keeps it upright and ends below the focus wheel) and a rib along the
                                 plate's front edge. Print the plate's top face down (sockets upwards), no supports.
    microscope_arm_adapter.stl   the part that fits the printer: a stem into the build plate's slot (clamped by the
                                 arm's own knob, like the plate) on a riser and flange, bolted once to the holder with
                                 4 x M3 x 20 and nuts. The arm's parked height only changes this part; the arm's
                                 position and descent change the holder too. Print standing on its closed front face, no supports.
                                 (Its stem is still a plain rectangle from guessed numbers: it must be reshaped to
                                 locate on the same faces the build plate's own stem is clamped against.)
    socket_fit_test.stl          three short sockets with the seats in FINGER_FIT_TEST, smallest at the notched end:
                                 print it first and keep the seat in which the cap drops through and the body stops.

Heights: the lens sits CAP_END_HEIGHT above the screen, raised if needed so that when the arm comes down at the start
of a file (PRINTER.arm_descent below where it parks) the lens and the holder still clear the stopper by DESCENT_MARGIN.
Set the focus once with the wheel. Each photo measures itself against the screen's crosshair, so the sockets only
need to put each hole near the picture's centre.

Built with the CadQuery library (component_framework, features.DropInSocket, hardware.machines.PhotonMono4Ultra,
hardware.standards); every number is in fixture_settings.py. The script stops with a message if a number makes any
part collide with the arm, the stopper or the knob, or makes the microscope hit its own holder.
Run:  python3 microscope_arm_holder.py
"""
import dataclasses
import math
import os

import cadquery as cq

from fixture_settings import *  # noqa: F401,F403  (every number; also puts the library on the path)
from component_framework import Component, fuse_all
from features import DropInSocket
from hardware.machines import PhotonMono4Ultra
from hardware.standards import get_fastener
from exposure_corner_stop import ExposureCornerStop

HERE = os.path.dirname(os.path.abspath(__file__))
FASTENER = get_fastener(HOLDER_FASTENER)


class MicroscopeArmHolder(Component):
    """The plate with the sockets, built in the printer's frame over the stopper's measuring-hole ports."""

    def __init__(self, printer: PhotonMono4Ultra, stop: ExposureCornerStop, adapter: "MicroscopeArmAdapter",
                 name: str = "microscopeArmHolder") -> None:
        super().__init__(name)
        self.printer, self.stop, self.adapter = printer, stop, adapter
        spec = printer.spec
        self.holes = [stop.port(f"measuring_hole_{n}").origin for n in (1, 2)]
        self.targets = [h + cq.Vector(dx, dy, 0) for h, (dx, dy) in zip(self.holes, SOCKET_SHIFT)]
        self.cap_end = max(CAP_END_HEIGHT, spec.arm_descent + stop.top + DESCENT_MARGIN)   # lens end above the screen
        self.seat_z = self.cap_end + SEAT_FROM_LENS_END
        self.socket_bottom = self.seat_z - SEAT_THICKNESS
        self.socket_top = min(self.cap_end + FOCUS_WHEEL_FROM_LENS_END - WHEEL_MARGIN,       # below the focus wheel
                              adapter.port("flange_bottom").origin.z)                       # and under the adapter
        self.guide = BODY_DIAMETER + GUIDE_CLEARANCE
        self.socket = DropInSocket(SEAT_DIAMETER, self.guide, SEAT_THICKNESS, self.socket_top - self.socket_bottom,
                                   SOCKET_WALL, fingers=FINGERS)
        ty = self.targets[0].y
        self.rib_y = (ty + self.guide / 2 + 1.0, ty + self.guide / 2 + 1.0 + HOLDER_RIB_WIDTH)  # in front of the bores
        self.x_span = (min(t.x for t in self.targets), max(t.x for t in self.targets))   # the plate runs between the
                                                                                         # sockets; their rings round its ends
        self.y_back = ty - self.socket.outer_diameter / 2
        flange = adapter.flange_corners()                                                 # the adapter's flange
        self.base_rect = (min(p.x for p in flange), max(p.x for p in flange), min(p.y for p in flange),
                          max(p.y for p in flange))
        self.bolts = [(adapter.port(f"bolt_{n}").origin.x, adapter.port(f"bolt_{n}").origin.y) for n in range(1, 5)]

    def _build(self) -> cq.Workplane:
        x0, x1 = self.x_span
        y0, y1 = self.y_back, self.rib_y[1]
        bx0, bx1, by0, by1 = self.base_rect
        plate_outline = (cq.Sketch()
                         .push([((x0 + x1) / 2, (y0 + y1) / 2)]).rect(x1 - x0, y1 - y0)            # over the holes
                         .push([((min(bx0, x1) + max(bx1, x0)) / 2, (by0 + y0 + 1) / 2)])          # back to the adapter
                         .rect(abs(bx1 - bx0), y0 + 1 - by0)
                         .push([(t.x, t.y) for t in self.targets])                   # openings end inside
                         .circle(self.guide / 2 + SOCKET_WALL / 2, mode="s")         # the socket walls
                         .clean())
        z_plate = self.socket_top - HOLDER_PLATE_THICKNESS
        plate = cq.Workplane("XY").workplane(offset=z_plate).placeSketch(plate_outline).extrude(HOLDER_PLATE_THICKNESS)
        rib = (cq.Workplane("XY").workplane(offset=self.socket_bottom)
               .placeSketch(cq.Sketch().push([((x0 + x1) / 2, sum(self.rib_y) / 2)]).rect(x1 - x0, HOLDER_RIB_WIDTH))
               .extrude(z_plate - self.socket_bottom))
        sockets = [DropInSocket(SEAT_DIAMETER, self.guide, SEAT_THICKNESS, self.socket_top - self.socket_bottom,
                                SOCKET_WALL, fingers=FINGERS, name=f"socket{n}").translate((t.x, t.y, self.socket_bottom))
                   for n, t in enumerate(self.targets, 1)]
        holder = fuse_all(plate, rib, *(s.world() for s in sockets))   # the plate's outline already leaves the bores
                                                                       # open, and the rib lies in front of them
        nut_af, nut_t = FASTENER.nut_width + NUT_ALLOWANCE, FASTENER.nut_thickness + NUT_ALLOWANCE
        for x, y in self.bolts:                        # bolts down through the plate, nuts in pockets underneath
            holder = (holder.cut(cq.Workplane("XY").workplane(offset=z_plate - 1).circle(FASTENER.clearance_hole / 2)
                                 .extrude(HOLDER_PLATE_THICKNESS + 2).translate((x, y, 0)))
                      .cut(cq.Workplane("XY").workplane(offset=z_plate - 0.01)
                           .polygon(6, nut_af / math.cos(math.pi / 6)).extrude(nut_t).translate((x, y, 0))))
        bx0, bx1, by0, by1 = self.base_rect
        self.add_port("adapter_face", origin=((bx0 + bx1) / 2, (by0 + by1) / 2, self.socket_top), normal=(0, 0, 1),
                      x_dir=(1, 0, 0))
        for n, t in enumerate(self.targets, 1):
            self.add_port(f"seat_{n}", origin=(t.x, t.y, self.seat_z), normal=(0, 0, 1), x_dir=(1, 0, 0))
        return holder


class MicroscopeArmAdapter(Component):
    """
    A sleeve onto the arm's tongue (open at the back, closed at the front, a U-slot in its top for the knob's screw),
    on a flange bolted to the holder plate. Its closed front wall butts against the tongue's front face, which fixes it
    front to back; the knob clamps its top wall onto the tongue's top. Local frame: origin at the middle of the hollow's
    top front edge (where it meets the tongue's top front edge), +y forward, z up.
    Ports: "tongue_front_top" (that point, normal -z: mate it face to face with the printer's port of the same name),
    "flange_bottom", "bolt_1" .. "bolt_4" (on the flange's underside).
    """

    def __init__(self, printer: PhotonMono4Ultra, name: str = "microscopeArmAdapter") -> None:
        super().__init__(name)
        spec = printer.spec
        self.hollow_width = spec.tongue_width + 2 * SLEEVE_SIDE_CLEARANCE
        self.hollow_height = spec.tongue_thickness + SLEEVE_BOTTOM_CLEARANCE
        self.slot_end = -(spec.knob_screw_from_front - SLOT_END_CLEARANCE)        # the slot's round end's centre (y)
        self.y_back = -(spec.tongue_depth - SLEEVE_BACK_CLEARANCE)                  # the open end, short of the arm
        if self.slot_end <= self.y_back + SLOT_WIDTH / 2:
            raise ValueError("the sleeve is too short to reach past the knob's screw")
        self.y_front = SLEEVE_WALL                                                  # the front wall's outer face
        self.z_bottom = -self.hollow_height - ADAPTER_BASE_THICKNESS
        self.bolt_xy = [(x, y) for x in (-FLANGE_WIDTH / 2 + ADAPTER_BOLT_INSET, FLANGE_WIDTH / 2 - ADAPTER_BOLT_INSET)
                        for y in (self.y_back + ADAPTER_BOLT_INSET, self.y_front - ADAPTER_FRONT_BOLT_INSET)]
        if FLANGE_WIDTH / 2 - ADAPTER_BOLT_INSET - FASTENER.head_dia / 2 < self.hollow_width / 2 + SLEEVE_WALL:
            raise ValueError("FLANGE_WIDTH: the bolt heads would sit on the sleeve's walls")

    def flange_corners(self):
        """The flange's four corners in world coordinates (on its underside)."""
        return [cq.Vector(*(self.location * cq.Location(cq.Vector(x, y, self.z_bottom))).toTuple()[0])
                for x in (-FLANGE_WIDTH / 2, FLANGE_WIDTH / 2) for y in (self.y_back, self.y_front)]

    def _build(self) -> cq.Workplane:
        w, h, t = self.hollow_width, self.hollow_height, SLEEVE_WALL
        y_mid, depth = (self.y_back + self.y_front) / 2, self.y_front - self.y_back
        sleeve = (cq.Workplane("XY").workplane(offset=-h)
                  .placeSketch(cq.Sketch().push([(0, y_mid)]).rect(w + 2 * t, depth)).extrude(h + t))
        flange = (cq.Workplane("XY").workplane(offset=self.z_bottom)
                  .placeSketch(cq.Sketch().push([(0, y_mid)]).rect(FLANGE_WIDTH, depth)
                               .push(self.bolt_xy).circle(FASTENER.clearance_hole / 2, mode="s").clean())
                  .extrude(ADAPTER_BASE_THICKNESS))
        hollow = (cq.Workplane("XY").workplane(offset=-h)                          # open at the back, closed at y = 0
                  .placeSketch(cq.Sketch().push([(0, (self.y_back - 1) / 2)]).rect(w, -self.y_back + 1)).extrude(h))
        slot_length = self.slot_end - (self.y_back - 1)
        slot = (cq.Workplane("XY").workplane(offset=-0.5)
                .placeSketch(cq.Sketch().push([(0, (self.y_back - 1 + self.slot_end) / 2)]).rect(SLOT_WIDTH, slot_length)
                             .push([(0, self.slot_end)]).circle(SLOT_WIDTH / 2).clean())
                .extrude(t + 1))
        adapter = fuse_all(sleeve, flange).cut(hollow).cut(slot)
        self.add_port("tongue_front_top", origin=(0, 0, 0), normal=(0, 0, -1), x_dir=(1, 0, 0))
        self.add_port("flange_bottom", origin=(0, y_mid, self.z_bottom), normal=(0, 0, -1), x_dir=(1, 0, 0))
        for n, (x, y) in enumerate(self.bolt_xy, 1):
            self.add_port(f"bolt_{n}", origin=(x, y, self.z_bottom), normal=(0, 0, -1), x_dir=(1, 0, 0))
        return adapter


def microscope_envelope(holder: MicroscopeArmHolder, target, extra: float = 0.0) -> cq.Workplane:
    """The microscope seated in a socket, from its measurements (cap, widening body, body, lower body), grown by
    `extra` all round."""
    z, x, y = holder.cap_end, target.x, target.y
    wheel_end = FOCUS_WHEEL_FROM_LENS_END + 20.86

    def cylinder(d, z0, z1):
        return cq.Workplane("XY").workplane(offset=z + z0).circle(d / 2 + extra).extrude(z1 - z0).translate((x, y, 0))
    in_socket = holder.socket_top - holder.cap_end                   # lens end to the socket's top
    sections = [(CAP_BASE_DIAMETER, 0, CAP_LENGTH), (SEAT_DIAMETER - 0.02, CAP_LENGTH, SEAT_FROM_LENS_END),
                (FINGERS.contact_diameter - 0.02, SEAT_FROM_LENS_END, in_socket),      # where the fingers press on it
                (BODY_DIAMETER, in_socket, wheel_end), (LOWER_BODY_DIAMETER, wheel_end, MICROSCOPE_LENGTH)]
    return fuse_all(*(cylinder(d, z0, z1) for d, z0, z1 in sections if z1 - z0 > 1e-6))     # skip empty sections


def overlap(a, b) -> float:
    common = a.intersect(b)
    return common.val().Volume() if common.vals() else 0.0


def checks(printer: PhotonMono4Ultra, stop: ExposureCornerStop, holder: MicroscopeArmHolder,
           adapter: MicroscopeArmAdapter) -> list:
    """Every way the holder could fail in use, checked on the real solids; empty when fine."""
    spec, problems = printer.spec, []
    if adapter.port("flange_bottom").origin.z < holder.cap_end + SEAT_FROM_LENS_END + 8:
        problems.append("the adapter's flange sits too low: less than 8 mm of socket guide above the seat")
    if overlap(adapter.world(), printer.world()) > 0.01:
        problems.append("the adapter's sleeve hits the arm's tongue or knob")
    if not CAP_BASE_DIAMETER + 0.4 <= SEAT_DIAMETER <= BODY_DIAMETER - 0.3:
        problems.append("SEAT_DIAMETER must let the cap through and stop the body")
    if not CAP_LENGTH <= SEAT_FROM_LENS_END <= BODY_FULL_FROM_LENS_END:
        problems.append("SEAT_FROM_LENS_END must lie where the body widens")
    if holder.socket_top - holder.seat_z < 8:
        problems.append("less than 8 mm of guide between the seat and the focus wheel: the microscope would tilt")
    if any(math.hypot(dx, dy) > 0.8 for dx, dy in SOCKET_SHIFT):
        problems.append("a SOCKET_SHIFT is over 0.8 mm: the hole would leave the photo's centre region")
    if abs(holder.targets[0].y - holder.targets[1].y) > 1e-9:
        problems.append("the two sockets must keep the same y (the plate and rib run along x)")
    for part in (holder, adapter):
        if not part.build().val().isValid():
            problems.append(f"{part.name}'s solid is not valid")
    hanging = [holder.world(), adapter.world()]
    for n, target in enumerate(holder.targets, 1):
        scope = microscope_envelope(holder, target)
        hanging.append(scope)
        for part, what in ((holder, "its own holder"), (adapter, "the adapter")):
            if overlap(scope, part.world()) > 0.01:
                problems.append(f"the microscope in socket {n} hits {what}")
        if overlap(microscope_envelope(holder, target, MICROSCOPE_TO_ARM_GAP), printer.world()) > 0.01:
            problems.append(f"the microscope in socket {n} comes within {MICROSCOPE_TO_ARM_GAP} mm of the arm's block")
    knob = cq.Workplane("XY").circle(KNOB_CLEARANCE_RADIUS).extrude(300).translate(printer.port("knob_screw").origin)
    drop = (0, 0, -(spec.arm_descent + DESCENT_MARGIN))           # everything on the arm at its lowest, plus the margin
    for solid in hanging:
        if overlap(solid, knob) > 0.01:
            problems.append("something on the arm reaches over the vat knob")
        if overlap(solid.translate(drop), stop.world()) > 0.01:
            problems.append("something on the arm would come down onto the stopper")
    for part, face_down in ((holder, HOLDER_FACE_DOWN), (adapter, ADAPTER_FACE_DOWN)):
        problems += [f"{part.name}: {p}" for p in part.print_problems(face_down, MAX_UNSUPPORTED_WIDTH)]
    return sorted(set(problems))


class SocketFitTest(Component):
    """Three short sockets side by side with the holder's seat and guide and spring fingers set to FINGER_FIT_TEST,
    the tightest at the tab end of the strip."""

    def __init__(self, name: str = "socketFitTest") -> None:
        super().__init__(name)

    def _build(self) -> cq.Workplane:
        guide = BODY_DIAMETER + GUIDE_CLEARANCE
        pitch = guide + 2 * SOCKET_WALL + 6.0
        rings = [DropInSocket(SEAT_DIAMETER, guide, SEAT_THICKNESS, SEAT_THICKNESS + FINGERS.length + 1.0, SOCKET_WALL,
                              fingers=dataclasses.replace(FINGERS, contact_diameter=contact), name=f"fit{i}")
                 .translate((i * pitch, 0, 0)) for i, contact in enumerate(FINGER_FIT_TEST)]
        strip = cq.Sketch().push([((len(FINGER_FIT_TEST) - 1) * pitch / 2, 0)]).rect((len(FINGER_FIT_TEST) - 1) * pitch, 8.0)
        strip = strip.push([(-guide / 2 - SOCKET_WALL - 1.0, 0)]).rect(3, 2, mode="a")   # a tab at the tightest one's end
        strip = strip.push([(i * pitch, 0) for i in range(len(FINGER_FIT_TEST))]).circle(guide / 2 + SOCKET_WALL / 2,
                                                                                          mode="s").clean()
        joined = cq.Workplane("XY").placeSketch(strip).extrude(3.0)
        return fuse_all(joined, *(r.world() for r in rings))


def build_all():
    """The printer, the stop, the holder and the adapter, placed: the adapter's stem in the arm's slot."""
    printer = PhotonMono4Ultra(PRINTER)
    stop = ExposureCornerStop(printer)
    adapter = MicroscopeArmAdapter(printer).mate("tongue_front_top", to=printer, to_port="tongue_front_top", invert=True)
    holder = MicroscopeArmHolder(printer, stop, adapter)
    return printer, stop, holder, adapter


if __name__ == "__main__":
    printer, stop, holder, adapter = build_all()
    problems = checks(printer, stop, holder, adapter)
    # a failed check never leaves an older, printable-looking file behind: the parts are written under names that say so
    suffix = "_FAILED_CHECKS_do_not_print" if problems else ""
    for name in ("microscope_arm_holder", "microscope_arm_adapter"):
        for old in (f"{name}.stl", f"{name}_FAILED_CHECKS_do_not_print.stl"):
            if os.path.exists(os.path.join(HERE, old)):
                os.remove(os.path.join(HERE, old))
    # each file opens in the slicer already in its print position
    holder.export(os.path.join(HERE, f"microscope_arm_holder{suffix}.stl"), face_down=HOLDER_FACE_DOWN)
    adapter.export(os.path.join(HERE, f"microscope_arm_adapter{suffix}.stl"), face_down=ADAPTER_FACE_DOWN)
    fit = SocketFitTest()
    if not fit.build().val().isValid():
        raise SystemExit("socket fit test: the solid is not valid")
    fit.export(os.path.join(HERE, "socket_fit_test.stl"), face_down=SOCKET_FIT_FACE_DOWN)
    hb, ab = holder.bounding_box(), adapter.build().val().BoundingBox()
    print(f"microscope_arm_holder.stl: {hb.xlen:.1f} x {hb.ylen:.1f} x {hb.zlen:.1f} mm; sockets at "
          + ", ".join(f"({t.x:.2f}, {t.y:.2f})" for t in holder.targets)
          + f"; lens end {holder.cap_end:.1f} mm above the screen when parked ({holder.cap_end - printer.spec.arm_descent:.1f}"
          f" at the arm's lowest; stopper top {stop.top:.1f})")
    print(f"microscope_arm_adapter.stl: {ab.xlen:.1f} x {ab.ylen:.1f} x {ab.zlen:.1f} mm; 4 x {HOLDER_FASTENER} x 20 "
          "bolts with nuts join it to the holder")
    print(f"socket_fit_test.stl: finger contact diameters {', '.join(f'{d:g}' for d in FINGER_FIT_TEST)} mm, the "
          f"tightest at the tab end (fingers strain the resin at most {FINGERS.strain(30.28) * 100:.2f} %)")
    if problems:
        raise SystemExit("CHECKS FAILED, do not print the holder or adapter: " + "; ".join(problems))
