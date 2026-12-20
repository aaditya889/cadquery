"""
hardware/machines.py — Reference models of the workshop's machines: just enough geometry to see a fixture in place, and
named ports at the machine's own datums, so fixtures attach by name (plug and play) instead of by copied coordinates.

PhotonMono4Ultra   Anycubic Photon Mono 4 Ultra resin printer, vat and build plate removed (as for PCB exposure).

Frame (fixed for every fixture on this printer): origin at the centre of the screen's visible window, on the frame's
top surface; seen from behind the printer, i.e. +x towards the printer's left, +y towards its front, +z up. The vat
seat end at the printer's right (where the PCB stopper is screwed on) is therefore at -x.
"""

from __future__ import annotations
from dataclasses import dataclass
import cadquery as cq
from component_framework.base import Component


@dataclass(frozen=True)
class PhotonMono4UltraSpec:
    """The printer's dimensions (mm). Measured ones are marked; the arm's are to be measured and passed in."""
    window_length: float = 154.75            # measured 10 Dec 2026: the screen's visible black window
    window_width: float = 88.17              # measured 10 Dec 2026
    lit_length: float = 9024 * 0.017         # maker's figure: 9024 x 5120 pixels of 0.017 mm
    lit_width: float = 5120 * 0.017
    screw_from_window_edge: float = 15.64    # measured: vat knob screw centre to the window's near short edge
    locating_hole_diameter: float = 7.8      # caliper reading of the vat seat's two locating holes at each end; a pin
                                             # fit test (16 Dec 2026) showed them wider: a pin drawn 7.86 mm had play
    locating_hole_depth: float = 4.0
    locating_hole_from_centre_line: float = 55.6   # each hole's centre, either side of the knob screw
    screw_spacing: float = 186.0             # measured: the two knob screws (so both ends match within 0.05 mm)
    # The Z arm, build plate removed. The arm ends in a tongue (the silver block, with a force sensor's cable: it stays
    # on). The build plate's holder is a sleeve that slides onto the tongue from the front, the knob's screw entering
    # the U-slot in the sleeve's top; tightening the knob clamps the sleeve's top wall onto the tongue's top.
    arm_centre_x: float = 0.67               # measured 17 Dec 2026 with the socket finder: the holder built from the
    arm_front_y: float = 15.84               # caliper readings (x -4.82, y 14.19, 15 Dec) put both sockets' picture
                                             # centres 5.49 mm further along (+x) and 3.35 mm further forward (+y) than
                                             # their holes (4 pictures, both sockets, spread 0.45 mm from the rocking
                                             # microscope). So the arm's centre is 75.87 mm from the PCB stopper's end
                                             # face (x -75.20) and its front edge 26.55 mm behind the window's front
                                             # edge (y 44.085).
                                             # 21 Dec 2026: crosshair pictures under the printed sliding
                                             # holder put the sockets 1.7 mm (mean) further back (-y): 17.54
                                             # -> 15.84. The stopper's front arm moved in by the same 1.7
                                             # (FRONT_ARM_EXTRA), so the holders' geometry is unchanged.
    arm_mount_height: float = 61.0           # measured 15 Dec 2026: the arm's lowest point above the screen, parked
    arm_descent: float = 1.0                 # measured 15 Dec 2026: at the start of a file it dips to 60 mm, then
                                             # settles at 61 mm
    tongue_width: float = 30.1               # measured 15 Dec 2026 (the plate holder's hollow over it is 30.37 x 24.03)
    tongue_thickness: float = 22.22          # measured 15 Dec 2026
    tongue_depth: float = 32.65              # measured 15 Dec 2026: the tongue's front face to the black arm behind it
    knob_screw_from_front: float = 20.56     # measured 15 Dec 2026: the tongue's front face to the knob screw's centre
    knob_diameter: float = 47.81             # measured 15 Dec 2026 (widest)
    knob_height: float = 30.0                # measured 15 Dec 2026
    knob_front_reach: float = 23.12          # measured 17 Dec 2026: tightened, the knob's lobes reach no further forward
                                             # than this from its screw (the old holder's socket-2 microscope, 3.35 mm
                                             # further forward than now, had 4.0 mm to the nearest lobe)
    knob_above_tongue: float = 3.0           # the clamped wall's thickness under the knob (a printed sleeve's top wall)

    @property
    def tongue_top(self) -> float:
        return self.arm_mount_height + self.tongue_thickness

    @property
    def knob_screw_y(self) -> float:
        return self.arm_front_y - self.knob_screw_from_front


class PhotonMono4Ultra(Component):
    """
    Reference body: the frame's top plate with the window, the two locating holes and knob screw at the -x end, and
    the arm's mount block parked above the screen. Not for printing; for placing and checking fixtures.

    Ports (all in the frame above):
        "screen"            window centre, on the frame surface, normal +z
        "seat_hole_round" / "seat_hole_diamond"   the -x end's locating holes (+y / -y), on the surface, normal +z
        "knob_screw"        the -x end's knob screw, on the surface, normal +z
        "arm_mount"         the knob screw's axis on the tongue's top face, arm parked, normal +z
        "tongue_front_top"  the middle of the tongue's top front edge, arm parked, normal +z (a sleeve's stop)
        "lit_corner"        the lit area's corner at -x, +y (the PCB stopper's corner), normal +z
    """

    def __init__(self, spec: PhotonMono4UltraSpec = PhotonMono4UltraSpec(), name: str = "photonMono4Ultra") -> None:
        super().__init__(name)
        self.spec = spec

    @property
    def screw_x(self) -> float:
        return -(self.spec.window_length / 2 + self.spec.screw_from_window_edge)

    @property
    def locating_hole_x(self) -> float:
        """The holes' outer edge lies on the line through the screw centre, so their centres are a radius nearer."""
        return self.screw_x + self.spec.locating_hole_diameter / 2

    def _build(self) -> cq.Workplane:
        s = self.spec
        frame = (cq.Workplane("XY").box(s.screw_spacing + 40, s.window_width + 60, 10, centered=(True, True, False))
                 .translate((0, 0, -10))
                 .cut(cq.Workplane("XY").box(s.window_length, s.window_width, 2, centered=(True, True, False))
                      .translate((0, 0, -2))))
        for y in (s.locating_hole_from_centre_line, -s.locating_hole_from_centre_line):
            frame = frame.cut(cq.Workplane("XY").circle(s.locating_hole_diameter / 2).extrude(-s.locating_hole_depth)
                              .translate((self.locating_hole_x, y, 0)))
        tongue = (cq.Workplane("XY").box(s.tongue_width, s.tongue_depth, s.tongue_thickness, centered=(True, False, False))
                  .translate((s.arm_centre_x, s.arm_front_y - s.tongue_depth, s.arm_mount_height)))
        knob = (cq.Workplane("XY").circle(s.knob_diameter / 2).extrude(s.knob_height)
                .intersect(cq.Workplane("XY").box(s.knob_diameter, s.knob_diameter / 2 + s.knob_front_reach,
                                                  s.knob_height, centered=False)
                           .translate((-s.knob_diameter / 2, -s.knob_diameter / 2, 0)))     # widest, cut at its front reach
                .translate((s.arm_centre_x, s.knob_screw_y, s.tongue_top + s.knob_above_tongue)))
        block = tongue.union(knob)
        self.add_port("screen", origin=(0, 0, 0), normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("seat_hole_round", origin=(self.locating_hole_x, s.locating_hole_from_centre_line, 0),
                      normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("seat_hole_diamond", origin=(self.locating_hole_x, -s.locating_hole_from_centre_line, 0),
                      normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("knob_screw", origin=(self.screw_x, 0, 0), normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("arm_mount", origin=(s.arm_centre_x, s.knob_screw_y, s.tongue_top), normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("tongue_front_top", origin=(s.arm_centre_x, s.arm_front_y, s.tongue_top), normal=(0, 0, 1),
                      x_dir=(1, 0, 0))
        self.add_port("lit_corner", origin=(-s.lit_length / 2, s.lit_width / 2, 0), normal=(0, 0, 1), x_dir=(1, 0, 0))
        return frame.union(block)
