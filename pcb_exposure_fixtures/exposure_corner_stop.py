"""Three-sided stop for placing boards on the Anycubic Photon Mono 4 Ultra's screen (vat removed). It locates like the
vat does: two pins drop into the vat seat's two locating holes at one end, and that end's vat-knob screw clamps it. An
end face across the screen's width and an arm along each of its two long edges sit just inside the lit area. A board is
pushed into the corner of the end face and one arm. A round relief in each inside corner keeps a burr or a rounded board
corner from holding the board off either face. The stop only needs to place the board within about 1 mm: the camera
measures the exact position.

Strength: the bar and both arms are THICKNESS tall (8 mm; a beam's stiffness grows with its height cubed, so 8 mm is
about 19 times stiffer than the first print's 3 mm, which bent up). The front arm (boards go against it) is
FRONT_ARM_EXTRA wider, its face that much further in, so the measuring holes land under the microscopes.

Fits: the +y pin is round and snug and sets the position (check SNUG_PIN with the fit-test piece first). The -y pin is
a diamond pin (the library's LocatingPin): snug across the line between the holes, so the stop cannot turn, and free
along it, so a hole-spacing error up to 1.9 mm still fits. The stop therefore sits the same way every time. The screw
hole is oversize: the pins locate, the screw only clamps. Only three pads touch the frame; everything else is lifted
by RELIEF, so the faces over the screen clear the protector and still catch 1.1 mm of a 1.6 mm board.

Built with the CadQuery library (component_framework, features.LocatingPin, hardware.machines.PhotonMono4Ultra); every
number is in fixture_settings.py. Ports: "board_corner" (where a board's reference corner sits), "measuring_hole_1" and
"measuring_hole_2" (where the standard holes land: the crosshairs, and the microscope holder's targets).
pin_fit_test.stl: three pins on tabs that snap apart (1, 2, 3 notches: thinnest to thickest), to choose SNUG_PIN.
Print top face down on the build plate (pins up), no supports.  Run:  python3 exposure_corner_stop.py
"""
import os

import cadquery as cq

from fixture_settings import *  # noqa: F401,F403  (every number; also puts the library on the path)
from component_framework import Component, fuse_all
from features import LocatingPin, chamfer_plate_edge
from hardware.machines import PhotonMono4Ultra

HERE = os.path.dirname(os.path.abspath(__file__))


class ExposureCornerStop(Component):
    """The stop, built in the printer's frame (it attaches to the printer's datums, so its location stays identity)."""

    def __init__(self, printer: PhotonMono4Ultra, name: str = "exposureCornerStop") -> None:
        super().__init__(name)
        self.printer = printer
        spec = printer.spec
        self.stop_x = -spec.lit_length / 2 + STOP_INSET                # the end face
        self.stop_y = spec.lit_width / 2 - STOP_INSET                  # the back arm's face at -stop_y
        self.front_y = self.stop_y - FRONT_ARM_EXTRA                   # the front arm's face (boards go against it)
        self.top = RELIEF + THICKNESS
        self.screw = printer.port("knob_screw").origin
        self.bar_x0 = self.screw.x - PAD_DIAMETER / 2                  # the end bar's outer edge
        self.bar_y = spec.locating_hole_from_centre_line + PAD_DIAMETER / 2

    def _build(self) -> cq.Workplane:
        sx, sy, fy, bx0, by = self.stop_x, self.stop_y, self.front_y, self.bar_x0, self.bar_y
        holes = [self.printer.port(n).origin for n in ("seat_hole_round", "seat_hole_diamond")]
        body = (cq.Sketch()
                .push([((bx0 + sx) / 2, 0)]).rect(sx - bx0, 2 * by)                                   # end bar
                .push([(sx + (ARM_LENGTH - 1) / 2, -(sy + ARM_WIDTH / 2))]).rect(ARM_LENGTH + 1, ARM_WIDTH)   # back arm
                .push([(sx + (ARM_LENGTH - 1) / 2, sy + ARM_WIDTH / 2 - FRONT_ARM_EXTRA / 2)])
                .rect(ARM_LENGTH + 1, ARM_WIDTH + FRONT_ARM_EXTRA)               # front arm: same outer edge, face further in
                .push([(sx, fy), (sx, -sy)]).circle(CORNER_RELIEF, mode="s")                          # corner reliefs
                .push([(self.screw.x, 0)]).circle(SCREW_CLEARANCE / 2, mode="s")
                .clean())
        pads = (cq.Sketch().push([(h.x, h.y) for h in holes] + [(self.screw.x, 0)]).circle(PAD_DIAMETER / 2)
                .push([(self.screw.x, 0)]).circle(SCREW_CLEARANCE / 2, mode="s").clean())
        stop = chamfer_plate_edge(cq.Workplane("XY").workplane(offset=RELIEF).placeSketch(body).extrude(THICKNESS),
                                  STOP_FACE_DOWN, STOP_PLATE_CHAMFER)
        stop = (stop
                .union(cq.Workplane("XY").placeSketch(pads).extrude(RELIEF + 0.01)))
        round_pin = LocatingPin(SNUG_PIN, PIN_LENGTH, PIN_CHAMFER).mate("base", to=self.printer, to_port="seat_hole_round")
        diamond_pin = (LocatingPin(SNUG_PIN, PIN_LENGTH, PIN_CHAMFER, diamond_width=DIAMOND_PIN_WIDTH, free_axis="y")
                       .mate("base", to=self.printer, to_port="seat_hole_diamond"))
        self.add_port("board_corner", origin=(sx, fy, 0), normal=(0, 0, 1), x_dir=(1, 0, 0))
        for n, (along, across) in ((1, MEASURING_HOLE_1), (2, MEASURING_HOLE_2)):
            self.add_port(f"measuring_hole_{n}", origin=(sx + along, fy - across, 0), normal=(0, 0, 1), x_dir=(1, 0, 0))
        return fuse_all(stop, round_pin.world(), diamond_pin.world())


class PinFitTest(Component):
    """
    Three pins, PIN_FIT_TEST, each on its own tab so it can be tried in a locating hole alone. The tabs are joined by
    thin bridges that snap with the fingers; each tab has as many notches on one edge as its place in PIN_FIT_TEST
    (1 notch: the thinnest), so the pins can still be told apart once separated.
    """
    TAB, GAP, THICKNESS = 12.0, 4.0, 3.0                 # tab size and spacing; tab thickness
    BRIDGE_WIDTH, BRIDGE_THICKNESS = 1.0, 0.8            # thin enough to snap, thick enough to print and hold together
    NOTCH = 1.5

    def __init__(self, name: str = "pinFitTest") -> None:
        super().__init__(name)

    def _build(self) -> cq.Workplane:
        pitch = self.TAB + self.GAP
        tabs = cq.Sketch().push([(i * pitch, 0) for i in range(len(PIN_FIT_TEST))]).rect(self.TAB, self.TAB)
        for i in range(len(PIN_FIT_TEST)):                # i + 1 notches along the tab's +y edge
            for k in range(i + 1):
                x = i * pitch - (i * 2.5) / 2 + k * 2.5
                tabs = tabs.push([(x, self.TAB / 2)]).rect(self.NOTCH, 2 * self.NOTCH, mode="s")
        plate = cq.Workplane("XY").placeSketch(tabs.clean()).extrude(self.THICKNESS)
        bridges = cq.Sketch().push([(i * pitch + pitch / 2, y) for i in range(len(PIN_FIT_TEST) - 1)
                                    for y in (-self.TAB / 4, self.TAB / 4)]).rect(self.GAP + 1.0, self.BRIDGE_WIDTH)
        plate = plate.union(cq.Workplane("XY").placeSketch(bridges).extrude(self.BRIDGE_THICKNESS))
        pins = [LocatingPin(d, PIN_LENGTH, PIN_CHAMFER).rotate((0, 0, 0), (1, 0, 0), 180)
                .translate((i * pitch, 0, self.THICKNESS)) for i, d in enumerate(PIN_FIT_TEST)]   # pointing up
        return fuse_all(plate, *(p.world() for p in pins))


def checks(printer: PhotonMono4Ultra, stop: ExposureCornerStop) -> list:
    """Problems that would make the stop useless; empty when fine."""
    problems = []
    if not stop.build().val().isValid():
        problems.append("the stop's solid is not valid")
    if DIAMOND_PIN_WIDTH >= SNUG_PIN or not 0 <= SNUG_PIN - LARGEST_LOOSE_PIN <= MAX_STEP_OVER_LOOSE_PIN:
        problems.append("SNUG_PIN must lie between LARGEST_LOOSE_PIN and MAX_STEP_OVER_LOOSE_PIN above it (the fit test "
                        "measured the holes), and the diamond must be narrower than the pin")
    problems += ["stop: " + p for p in stop.print_problems(STOP_FACE_DOWN, MAX_UNSUPPORTED_WIDTH)]
    problems += ["pin fit test: " + p for p in PinFitTest().print_problems(PIN_FIT_FACE_DOWN, MAX_UNSUPPORTED_WIDTH)]
    return problems


if __name__ == "__main__":
    printer = PhotonMono4Ultra(PRINTER)
    stop = ExposureCornerStop(printer)
    problems = checks(printer, stop)
    if problems:
        raise SystemExit("exposure corner stop: " + "; ".join(problems))
    stop.export(os.path.join(HERE, "exposure_corner_stop.stl"), face_down=STOP_FACE_DOWN)       # opens in print position
    PinFitTest().export(os.path.join(HERE, "pin_fit_test.stl"), face_down=PIN_FIT_FACE_DOWN)
    box = stop.bounding_box()
    print(f"exposure_corner_stop.stl: {box.xlen:.1f} x {box.ylen:.1f} x {box.zlen:.1f} mm; stop faces x "
          f"{stop.stop_x:.2f}, front face y {stop.front_y:.2f}, back face y -{stop.stop_y:.2f}; measuring holes at " +
          ", ".join(f"({stop.port(f'measuring_hole_{n}').origin.x:.2f}, {stop.port(f'measuring_hole_{n}').origin.y:.2f})"
                    for n in (1, 2)) + "; pin_fit_test.stl written")
