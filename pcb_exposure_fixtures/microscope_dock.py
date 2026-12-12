"""Microscope dock and collar: hold the USB microscope straight down over each standard measuring hole, at the same
height every time, with nothing to adjust once set.

    microscope_dock.stl     a post bolted onto the stopper's end bar (two M3 x 16 bolts up from below, nuts slid into
                            the post) carrying a beam with one socket over each standard hole. A mirrored copy,
                            microscope_dock_minus_y.stl, is written if DOCK_SIDES includes -1 (the stopper's other arm).
    microscope_collar.stl   a split ring clamped once on the microscope's barrel (one M3 screw and nut) so that, with
                            the collar resting on a socket, the crosshair is in focus. Moving between the two holes is
                            then just lifting the microscope out of one socket and dropping it into the other.

Set up once: microscope in socket 1, slide the collar until the lit crosshair is sharp, tighten the screw. Each photo
measures itself against the screen's crosshair, so the sockets only need to put the hole near the picture's centre
(within about 1 mm, where the hole's depth causes no error); the socket clearance lets you nudge it.

Every dimension is in fixture_settings.py. The script stops with a message if a change makes the dock hit the
microscope's path, the knob or the stopper.  Run:  python3 microscope_dock.py
Print the dock top face down (sockets on the build plate, post upwards) and the collar flange down; no supports.
"""
import math
import os
import sys

import cadquery as cq

from fixture_settings import *  # noqa: F401,F403
from exposure_corner_stop import HERE, SCREW_X, bar_y, block, bolt_x, build_stop, cylinder, post_x, stop_x, stop_y, top

bore_radius = (NOSE_DIAMETER + SOCKET_CLEARANCE) / 2
ring_radius = bore_radius + SOCKET_WALL
sockets = [(stop_x + along, stop_y - across) for along, across in (MEASURING_HOLE_1, MEASURING_HOLE_2)]  # +y side
beam_y = (sockets[0][1] + bore_radius + 1.0, sockets[0][1] + bore_radius + 1.0 + BEAM_WIDTH)
beam_z = (SOCKET_TOP_HEIGHT - BEAM_DEPTH, SOCKET_TOP_HEIGHT)
post_y = (POST_Y_FROM, bar_y)


def distance_to_rectangle(point, xs, ys):
    dx = max(xs[0] - point[0], 0, point[0] - xs[1])
    dy = max(ys[0] - point[1], 0, point[1] - ys[1])
    return math.hypot(dx, dy)


def check_clearances():
    problems = []
    for i, centre in enumerate(sockets, 1):
        if distance_to_rectangle(centre, post_x, post_y) < bore_radius + 0.5:
            problems.append(f"the post is in socket {i}'s microscope path: lower POST_X_LENGTH or raise POST_Y_FROM")
    if beam_y[0] < sockets[0][1] + bore_radius:
        problems.append("the beam crosses the sockets' bores")
    if distance_to_rectangle((SCREW_X, 0), post_x, post_y) < KNOB_CLEARANCE_RADIUS:
        problems.append("the post is within KNOB_CLEARANCE_RADIUS of the knob: raise POST_Y_FROM")
    if not all(post_y[0] + BOLT_HEAD_DIAMETER / 2 <= y <= post_y[1] - BOLT_HEAD_DIAMETER / 2 for y in DOCK_BOLT_YS):
        problems.append("a dock bolt is not inside the post: change DOCK_BOLT_YS")
    if beam_z[0] - top < 2 * NUT_HEIGHT_IN_POST:
        problems.append("SOCKET_TOP_HEIGHT is too low for the post and its nut slots")
    if problems:
        sys.exit("microscope dock: " + "; ".join(problems))


def ring(x, y, outer, inner, z0, z1):
    return cylinder(x, y, 2 * outer, z0, z1).cut(cylinder(x, y, 2 * inner, z0 - 1, z1 + 1))


def build_dock():
    head_y = (post_y[0], max(post_y[1], beam_y[1]))           # the post's top, joined to the beam
    dock = (block(post_x[0], post_x[1], post_y[0], post_y[1], top, beam_z[0])                       # post
            .union(block(post_x[0], post_x[1], head_y[0], head_y[1], beam_z[0], beam_z[1]))         # its head
            .union(block(post_x[0], sockets[1][0] + ring_radius, beam_y[0], beam_y[1], *beam_z)))   # beam
    for x, y in sockets:
        dock = dock.union(cylinder(x, y, 2 * ring_radius, SOCKET_TOP_HEIGHT - SOCKET_HEIGHT, SOCKET_TOP_HEIGHT))
    for x, y in sockets:                                       # the bores, cut after everything is joined
        dock = dock.cut(cylinder(x, y, 2 * bore_radius, 0, SOCKET_TOP_HEIGHT + 1))
    nut_z = top + NUT_HEIGHT_IN_POST
    for y in DOCK_BOLT_YS:
        dock = (dock.cut(cylinder(bolt_x, y, BOLT_CLEARANCE, top - 1, nut_z + NUT_THICKNESS + 6))
                .cut(block(post_x[0] - 1, bolt_x + NUT_ACROSS_FLATS / math.sqrt(3), y - NUT_ACROSS_FLATS / 2,
                           y + NUT_ACROSS_FLATS / 2, nut_z, nut_z + NUT_THICKNESS)))   # nut slot from the outer face
    return dock


def build_collar():
    inner = (COLLAR_BARREL_DIAMETER + COLLAR_BORE_CLEARANCE) / 2
    ring_outer = inner + 3.0                                   # thin enough to flex closed
    flange_outer = bore_radius + COLLAR_LIP                    # rests on the socket's top
    ear = (ring_outer - 0.5, max(ring_outer, flange_outer) + 10)
    collar = (ring(0, 0, ring_outer, inner, 0, COLLAR_HEIGHT).union(ring(0, 0, flange_outer, inner, 0, 3))
              .union(block(*ear, -COLLAR_GAP / 2 - 6, COLLAR_GAP / 2 + 6, 0, COLLAR_HEIGHT))
              .cut(block(inner - 1, ear[1] + 1, -COLLAR_GAP / 2, COLLAR_GAP / 2, -1, COLLAR_HEIGHT + 1)))
    screw_x, screw_z = ear[1] - 5, COLLAR_HEIGHT / 2
    screw = cq.Workplane("XZ").center(screw_x, screw_z).circle(BOLT_CLEARANCE / 2).extrude(30, both=True)
    nut = (cq.Workplane("XZ").center(screw_x, screw_z).polygon(6, NUT_ACROSS_FLATS / math.cos(math.pi / 6))
           .extrude(NUT_THICKNESS).translate((0, -(COLLAR_GAP / 2 + 6) + NUT_THICKNESS, 0)))
    return collar.cut(screw).cut(nut)


if __name__ == "__main__":
    check_clearances()
    dock, stop = build_dock(), build_stop()
    clash = dock.intersect(stop).val().Volume() if dock.intersect(stop).vals() else 0.0
    if clash > 0.01:
        sys.exit(f"microscope dock: overlaps the stopper by {clash:.2f} mm3")
    cq.exporters.export(dock, os.path.join(HERE, "microscope_dock.stl"))
    if -1 in DOCK_SIDES:
        cq.exporters.export(dock.mirror("XZ"), os.path.join(HERE, "microscope_dock_minus_y.stl"))
    cq.exporters.export(build_collar(), os.path.join(HERE, "microscope_collar.stl"))
    box = dock.val().BoundingBox()
    print(f"microscope_dock.stl: {box.xlen:.1f} x {box.ylen:.1f} x {box.zlen:.1f} mm; sockets (bore "
          f"{2 * bore_radius:.1f} mm) at " + ", ".join(f"({x:.2f}, {y:.2f})" for x, y in sockets) +
          f"; socket tops {SOCKET_TOP_HEIGHT} mm above the frame. The microscope's nose must stay above the arm top "
          f"({top:.1f} mm). microscope_collar.stl written")
