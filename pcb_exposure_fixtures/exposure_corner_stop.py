"""Three-sided stop for placing boards on the Anycubic Photon Mono 4 Ultra's screen (vat removed). It locates like the
vat does: two pins drop into the vat seat's two locating holes at one end, and that end's vat-knob screw clamps it. An
end face across the screen's width and an arm along each of its two long edges sit just inside the lit area. A board is
pushed into the corner of the end face and one arm; a two-sided board is turned over around the line through its two
measuring holes, so its second side goes against the other arm with the same edges touching. A round relief in each
inside corner keeps a burr or a rounded board corner from holding the board off either face. The stop only needs to
place the board within about 1 mm: the camera measures the exact position.

Every dimension is in fixture_settings.py (coordinates are explained there). Measured 10 Dec 2026 at the left end:
window 154.75 x 88.17 mm; knob screw on the centre line, 15.64 mm from the window's short edge; locating holes 7.8 mm
across, 4 mm deep, centres 55.6 mm either side of the screw, their outer edge on a line through the screw centre (so
3.9 mm nearer the screen). The frame, tape and screen protector are flat to within 0.1 mm of each other.

Strength: the bar and arms are THICKNESS tall (8 mm; a beam's stiffness grows with its height cubed, so 8 mm is about
19 times stiffer than the first print's 3 mm, which bent up). Nothing needs them low: the vat is out, the UV comes from
below, the camera looks straight down.

Fits: the +y pin is snug and sets the position (check SNUG_PIN with the fit-test piece first); the -y pin is 1 mm
undersize, so a hole-spacing error up to 0.5 mm still fits and the stop can turn by at most 0.26 deg. The screw hole is
oversize: the pins locate, the screw only clamps. Only three pads touch the frame; everything else is lifted by RELIEF,
so the faces over the screen clear the protector by 0.3 to 0.5 mm and still catch 1.1 mm of a 1.6 mm board.

Dock bolts: two M3 holes on each side of the end bar, counterbored from below, take the microscope dock
(microscope_dock.py); both sides are drilled, so a dock for the other arm can be added later without reprinting this.

Print top face down on the build plate (pins up), no supports.  Run:  python3 exposure_corner_stop.py
"""
import os

import cadquery as cq

from fixture_settings import *  # noqa: F401,F403  (every dimension)

HERE = os.path.dirname(os.path.abspath(__file__))

SCREW_X = -(WINDOW_LENGTH / 2 + SCREW_FROM_WINDOW_EDGE)
PIN_X = SCREW_X + LOCATING_HOLE_DIAMETER / 2
stop_x = -LIT_LENGTH / 2 + STOP_INSET              # the end face
stop_y = LIT_WIDTH / 2 - STOP_INSET                # the arms' faces at +stop_y and -stop_y
top = RELIEF + THICKNESS
bar_x0 = SCREW_X - PAD_DIAMETER / 2                # the end bar's outer edge
bar_y = LOCATING_HOLE_FROM_CENTRE_LINE + PAD_DIAMETER / 2   # the end bar spans -bar_y to +bar_y
post_x = (bar_x0, bar_x0 + POST_X_LENGTH)          # the dock's post stands here, on the end bar
bolt_x = (post_x[0] + post_x[1]) / 2


def block(x0, x1, y0, y1, z0, z1):
    x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cylinder(x, y, diameter, z0, z1):
    return cq.Workplane("XY").circle(diameter / 2).extrude(z1 - z0).translate((x, y, z0))


def pin(x, y, diameter):
    return (cq.Workplane("XY").circle(diameter / 2).extrude(PIN_LENGTH).faces("<Z").chamfer(PIN_CHAMFER)
            .translate((x, y, -PIN_LENGTH)))


def build_stop():
    stop = block(bar_x0, stop_x, -bar_y, bar_y, RELIEF, top)
    for side in (1, -1):                           # one arm along each long edge of the screen
        stop = stop.union(block(stop_x - 1, stop_x + ARM_LENGTH, side * stop_y, side * (stop_y + ARM_WIDTH), RELIEF, top))
    for x, y in ((PIN_X, LOCATING_HOLE_FROM_CENTRE_LINE), (PIN_X, -LOCATING_HOLE_FROM_CENTRE_LINE), (SCREW_X, 0)):
        stop = stop.union(cylinder(x, y, PAD_DIAMETER, 0, RELIEF + 0.01))
    stop = (stop.union(pin(PIN_X, LOCATING_HOLE_FROM_CENTRE_LINE, SNUG_PIN))
            .union(pin(PIN_X, -LOCATING_HOLE_FROM_CENTRE_LINE, LOOSE_PIN))
            .cut(cylinder(SCREW_X, 0, SCREW_CLEARANCE, -1, top + 1)))
    for side in (1, -1):
        stop = stop.cut(cylinder(stop_x, side * stop_y, 2 * CORNER_RELIEF, -1, top + 1))
        for y in DOCK_BOLT_YS:                     # dock bolts: through hole, head pocket from below
            stop = (stop.cut(cylinder(bolt_x, side * y, BOLT_CLEARANCE, -1, top + 1))
                    .cut(cylinder(bolt_x, side * y, BOLT_HEAD_DIAMETER, -1, BOLT_HEAD_HEIGHT)))
    return stop


def build_fit_test():
    """Three pins (7.55, 7.65, 7.75 mm, smallest at the notched end) to choose SNUG_PIN before the full print."""
    fit_test = block(0, 36, 0, 12, 0, 3).cut(block(-1, 2, 5, 7, -1, 4))
    for i, diameter in enumerate((7.55, 7.65, 7.75)):
        fit_test = fit_test.union(cq.Workplane("XY").circle(diameter / 2).extrude(PIN_LENGTH).faces(">Z")
                                  .chamfer(PIN_CHAMFER).translate((7 + 11 * i, 6, 3)))
    return fit_test


if __name__ == "__main__":
    stop = build_stop()
    cq.exporters.export(stop, os.path.join(HERE, "exposure_corner_stop.stl"))
    cq.exporters.export(build_fit_test(), os.path.join(HERE, "pin_fit_test.stl"))
    box = stop.val().BoundingBox()
    print(f"exposure_corner_stop.stl: {box.xlen:.1f} x {box.ylen:.1f} x {box.zlen:.1f} mm "
          f"(x {box.xmin:.2f} to {box.xmax:.2f}, y {box.ymin:.2f} to {box.ymax:.2f}); stop faces x {stop_x:.2f}, "
          f"y +-{stop_y:.2f}; pins at x {PIN_X:.2f}, y +-{LOCATING_HOLE_FROM_CENTRE_LINE}; pin_fit_test.stl written")
