"""Every dimension of the PCB exposure fixtures, in one place (mm). Change a number, rerun the part's script, print.

    python3 exposure_corner_stop.py            -> exposure_corner_stop.stl, pin_fit_test.stl
    python3 microscope_dock.py                 -> microscope_dock.stl (and the mirror for the other arm), microscope_collar.stl
    python3 measuring_hole_drill_template.py   -> measuring_hole_drill_template.stl

Coordinates of the stopper and dock: origin at the centre of the screen's visible black window, x along its length
(the stopper's end negative), y across its width, z up from the frame surface. The stopper prints the same whichever
end of the printer it is screwed to: at the right end it is simply turned round, so its +y arm then runs along the
front edge.

Each line says where its number came from: MEASURED (with a date), CHOSEN (a design choice), or MEASURE (a guess to
replace with your own measurement before printing).
"""

# ---- printer: the vat seat's locating features at the end the stopper is screwed to ---------------------------------
# MEASURED 10 Dec 2026 at the LEFT end. The stopper now sits at the RIGHT end: MEASURE these there (window edge to knob
# screw centre, locating hole size and depth, hole centres either side of the screw) and replace them if different.
WINDOW_LENGTH = 154.75                  # the screen's visible black window
SCREW_FROM_WINDOW_EDGE = 15.64          # knob screw centre to the window's near short edge, on the centre line
LOCATING_HOLE_DIAMETER = 7.8
LOCATING_HOLE_DEPTH = 4.0
LOCATING_HOLE_FROM_CENTRE_LINE = 55.6   # each hole's centre, either side of the screw
KNOB_CLEARANCE_RADIUS = 18.0            # MEASURE: the knob's radius plus room for fingers; nothing tall goes inside it
LIT_LENGTH, LIT_WIDTH = 9024 * 0.017, 5120 * 0.017   # maker's figure: 9024 x 5120 pixels of 0.017 mm

# ---- stopper ---------------------------------------------------------------------------------------------------------
SNUG_PIN, LOOSE_PIN = 7.65, 6.8         # CHOSEN: snug pin from the fit test; the other 1 mm under so spacing errors fit
PIN_LENGTH, PIN_CHAMFER = 3.0, 0.6      # 1 mm short of the hole's bottom
SCREW_CLEARANCE = 6.5                   # passes an M4 or M5 knob screw with room: the pins locate, the screw clamps
PAD_DIAMETER = 13.0                     # the three feet that touch the frame
RELIEF = 0.4                            # everything else this far up, so nothing touches the screen protector
THICKNESS = 8.0                         # CHOSEN for stiffness (the 3 mm first print bent up)
STOP_INSET = 1.5                        # stop faces this far inside the lit area
ARM_LENGTH, ARM_WIDTH = 40.0, 10.0
CORNER_RELIEF = 1.0                     # radius of the round relief in each inside corner (clears burrs)

# ---- the standard measuring holes, on every blank (also the nominal HOLE_1 / HOLE_2 in measure_board_holes.py) -----
# (distance from the edge against the end face, distance from the edge against the arm), to the hole centre.
MEASURING_HOLE_1 = (4.5, 4.5)
MEASURING_HOLE_2 = (70.5, 4.5)

# ---- microscope (VIBOTON Wi-Fi digital microscope): MEASURE all of these when it arrives -------------------------
NOSE_DIAMETER = 36.0                    # MEASURE: the widest part below the collar (it must pass down through a socket)
COLLAR_BARREL_DIAMETER = 34.0           # MEASURE: the barrel where the collar will clamp, a straight stretch

# ---- microscope dock: a beam with one socket over each standard hole, bolted onto the stopper's end bar -----------
DOCK_SIDES = (1,)                       # CHOSEN: +1 = docks over the stopper's +y arm (the front edge at the right end).
                                        # Add -1 for the other arm (two-sided boards) only after checking the printer's
                                        # Z arm clears a microscope there: it hangs over the back of the screen.
SOCKET_TOP_HEIGHT = 50.0                # CHOSEN: socket top above the frame. The collar sets the focus, so this only
                                        # needs the microscope's nose to reach down to its focus height
SOCKET_CLEARANCE = 0.5                  # bore = NOSE_DIAMETER + this; also how far the microscope can be nudged
SOCKET_WALL, SOCKET_HEIGHT = 4.0, 12.0
BEAM_WIDTH, BEAM_DEPTH = 12.0, 15.0     # CHOSEN: 0.02 mm sag with 100 g at the far socket (resin, E about 2 GPa)
POST_X_LENGTH = 9.5                     # the post stands on the end bar's outer part, clear of socket 1 and the knob
POST_Y_FROM = 30.0                      # the post's inner y edge (on the dock side); it runs out to the end bar's edge
DOCK_BOLT_YS = (34.0, 50.0)             # two M3 bolts up through the end bar into the post (y; x at the post's middle)
BOLT_CLEARANCE = 3.4                    # M3
BOLT_HEAD_DIAMETER, BOLT_HEAD_HEIGHT = 6.0, 3.2   # counterbore in the end bar's underside for the bolt heads
NUT_ACROSS_FLATS, NUT_THICKNESS = 5.7, 2.6        # M3 nut (5.5 mm) plus room, in a slot from the post's outer face
NUT_HEIGHT_IN_POST = 5.0                # nut slot height above the post's bottom: use an M3 x 16 bolt
COLLAR_LIP = 5.0                        # the collar overhangs the socket bore by this, all round, and rests on it
COLLAR_HEIGHT = 10.0
COLLAR_GAP = 2.0                        # the split that the clamp screw closes
COLLAR_BORE_CLEARANCE = 0.2

# ---- drill template for the standard measuring holes -----------------------------------------------------------------
DRILL_GUIDE_DIAMETER = 2.95             # CHOSEN for the 2.8 mm drill; if your print makes the guide too tight, raise it
GUIDE_LENGTH = 8.0                      # the plate's thickness: a long guide keeps the drill square to the board
TEMPLATE_WIDTH = 14.0                   # across the board, from the long edge
TEMPLATE_END_MARGIN = 6.0               # past hole 2
LIP_THICKNESS = 3.0                     # the two lips that press against the board's reference edges
LIP_DEPTH = 1.2                         # below the plate: less than the 1.6 mm board, so the plate sits on the board
