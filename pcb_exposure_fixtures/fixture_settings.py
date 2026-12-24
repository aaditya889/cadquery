"""Every number of the PCB exposure fixtures, in one place (mm). Change a number, rerun the part's script, print.

    python3 exposure_corner_stop.py            -> exposure_corner_stop.stl, pin_fit_test.stl
    python3 measuring_hole_drill_template.py   -> measuring_hole_drill_template.stl
    python3 alignment_test_drill_template.py   -> alignment_test_drill_template.stl (the alignment test piece: three holes)
    python3 press_plate.py                     -> press_plate.stl (holds the board still and flat, with steel bars)
    python3 microscope_arm_holder.py           -> microscope_arm_holder.stl, microscope_arm_adapter.stl, socket_fit_test.stl
    python3 fixtures_assembly.py               -> every part on the printer: all checks, a picture, one STEP file

The parts are built with the CadQuery library in cadquery/scripts/sketch_scripts (component_framework, features,
hardware). The printer itself is the library's PhotonMono4Ultra model: its frame (origin at the centre of the screen's
visible window, seen from behind the printer: +x to its left, +y to its front, +z up) and its named datums (locating
holes, knob screw, arm mount) are what every fixture attaches to.

Each line says where its number came from: MEASURED (with a date), CHOSEN (a design choice), or MEASURE (a guess to
replace with your own measurement before printing).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "sketch_scripts"))
from hardware.machines import PhotonMono4UltraSpec  # noqa: E402
from features.locating import SpringFingers  # noqa: E402

# ---- the printer ------------------------------------------------------------------------------------------------------
# Window, lit area, vat-seat holes and knob screw: MEASURED 10 Dec 2026. The Z arm (build plate removed, its tongue
# left on): parked height 61 mm, descent 1 mm, centre x -4.82, front face y 14.19, tongue 30.1 x 22.22 mm, knob 47.81 mm
# across and 30 mm tall with its screw 20.56 mm behind the tongue's front: MEASURED 15 Dec 2026. All of these live in
# the library's PhotonMono4UltraSpec, the one place for the printer's numbers.
PRINTER = PhotonMono4UltraSpec()       # every number measured; see the library's PhotonMono4UltraSpec
KNOB_CLEARANCE_RADIUS = 18.0            # CHOSEN: the vat knob's radius plus room for fingers; nothing reaches inside it

# ---- stopper (exposure_corner_stop.py) -------------------------------------------------------------------------------
SNUG_PIN = 7.90                         # CHOSEN 16 Dec 2026: both pins have this diameter, 0.04 mm over the largest pin
                                        # tested, which still had slight play. A tight pin is sanded to fit; a loose one
                                        # cannot be fixed, so the step is upwards
LARGEST_LOOSE_PIN = 7.86                # MEASURED 16 Dec 2026: the largest fit-test pin (drawn 7.86 mm) still had slight
                                        # play, so the holes are wider than the 7.8 mm caliper reading
MAX_STEP_OVER_LOOSE_PIN = 0.10          # CHOSEN: SNUG_PIN may exceed a pin known to be loose by at most this (an untested
                                        # step beyond it could be too tight to sand comfortably)
PIN_PRINT_SHRINK = 0.03                 # MEASURED 16 Dec 2026: a pin drawn 7.75 mm printed 7.72 mm on this printer
PIN_FIT_TEST = (7.78, 7.82, 7.86)       # the pin fit test's three pins, thinnest at the notched end (testing is done)
DIAMOND_PIN_WIDTH = 4.0                 # CHOSEN: the second pin is cut to this width along the line between the two
                                        # holes (a diamond pin): snug across that line, so the stop cannot turn, and
                                        # free along it by (7.8 - 4) / 2 = 1.9 mm, so a spacing error still fits
PIN_LENGTH, PIN_CHAMFER = 3.0, 0.6      # 1 mm short of the hole's bottom
SCREW_CLEARANCE = 6.5                   # passes an M4 or M5 knob screw with room: the pins locate, the screw clamps
PAD_DIAMETER = 13.0                     # the three feet that touch the frame
RELIEF = 0.4                            # everything else this far up, so nothing touches the screen protector
THICKNESS = 8.0                         # CHOSEN for stiffness (the 3 mm first print bent up)
STOP_INSET = 1.5                        # stop faces this far inside the lit area
ARM_LENGTH, ARM_WIDTH = 40.0, 10.0      # both arms the same
FRONT_ARM_EXTRA = 1.7                   # MEASURED 21 Dec 2026: the front arm (the one along the LCD's front long edge,
                                        # which boards are pushed against) is this much wider, its face this much
                                        # further in, so the measuring holes land under the printed holder's
                                        # microscopes. Crosshair pictures put socket 1 1.14 mm and socket 2 2.20 mm
                                        # further back than their holes (6 pictures); 1.7 is the middle, leaving
                                        # each hole 0.53 mm off its picture centre. Also in measure_board_holes.py.
CORNER_RELIEF = 1.0                     # radius of the round relief in each inside corner (clears burrs)

# ---- the standard measuring holes, on every blank (also the nominal HOLE_1 / HOLE_2 in measure_board_holes.py) -----
# (distance from the edge against the end face, distance from the edge against the arm), to the hole centre.
MEASURING_HOLE_1 = (4.5, 4.5)
MEASURING_HOLE_2 = (70.5, 4.5)

# ---- microscope (VIBOTON Wi-Fi digital microscope): MEASURED 13 Dec 2026 with the caliper, from the lens end ------
CAP_BASE_DIAMETER = 28.83               # the clear cap (it comes off) is widest at its base, CAP_LENGTH from the lens end
CAP_LENGTH = 18.65
BODY_DIAMETER = 30.05                   # above the cap the body widens gradually; 30.05 mm from BODY_FULL_FROM_LENS_END up
BODY_FULL_FROM_LENS_END = 24.7
FOCUS_WHEEL_FROM_LENS_END = 40.04       # the focus wheel (20.86 mm long) must stay uncovered
LOWER_BODY_DIAMETER = 33.55             # below the wheel the body widens again, to this about 77 mm from the lens end
MICROSCOPE_LENGTH = 140.8

# ---- microscope holder on the printer's arm (microscope_arm_holder.py) ------------------------------------------------
# A plate hanging from the arm with one drop-in socket over each measuring hole: the microscope moves with the arm, so
# it never collides with it. Each socket: a seat ring that the cap passes through and the widening body rests on
# (nothing to clamp: drop in, lift out), then a guide around the plain body, ending below the focus wheel.
CAP_END_HEIGHT = 20.0                   # CHOSEN: least lens height above the screen (at 20 mm the whole 6 mm window
                                        # fits the picture, tested 13 Dec 2026); raised if the arm's descent needs it
DESCENT_MARGIN = 2.0                    # CHOSEN: at the arm's lowest, the lens and holder stay this far above the stopper
SEAT_DIAMETER = 29.5                    # CHOSEN: between the cap's base and the body, so the cap passes and the body stops
SEAT_FROM_LENS_END = 18.65              # MEASURED 15 Dec 2026 on the first printed holder: the body rests on the seat
                                        # right where the cap meets it (the cap's tip stood 15.3 mm below the socket's
                                        # end with the seat designed at 22: lens 23.7 mm up instead of 20). Sets the
                                        # seat's height; the focus wheel takes up small differences, set once
SEAT_THICKNESS = 3.0
FINGER_FIT_TEST = (29.6, 29.8, 30.0)    # the socket fit test's three finger settings (FINGERS' contact diameter), the
                                        # tightest at the tab end: keep the one that holds the microscope still and
                                        # upright yet lets it drop in, and put it in FINGERS
SOCKET_SHIFT = ((0.0, 0.0), (0.0, 0.0)) # CHOSEN: each socket's shift (x, y) from its measuring hole; the photo only needs
                                        # the hole within 1 mm of its centre, so up to 0.8 mm is allowed (for example,
                                        # forward, away from the arm's block, if the microscope sits too close to it)
GUIDE_CLEARANCE = 0.75                  # guide bore = BODY_DIAMETER + this (30.8 mm): deliberately loose, the spring
                                        # fingers hold the microscope. (The first holder's 30.45 mm guide printed 30.28 mm,
                                        # tight on the body just above the cap (30.28) but loose higher up (30.05), so the
                                        # microscope rocked; this printer prints holes about 0.17 mm small)
FINGERS = SpringFingers(               # CHOSEN: three spring fingers at each socket's top hold the microscope centred and
    contact_diameter=30.0,              # upright without play, whatever its exact diameter (29.7 to 30.28 measured);
                                        # 30.0 (16 Dec 2026): in the fit test 29.6 needed a push to reach the seat, 29.8 a
                                        # very slight one, 30.0 let the microscope drop onto it (the widest is kept, as
                                        # margin; printed about 29.83 it still presses on the 30.05 mm body)
    length=12.0, width=7.0, thickness=1.2, gap=0.8, slit=1.0, pad_length=3.0,   # 0.5 % strain at most in the resin
    first_angle=30.0)                   # fingers at 30, 150 and 270 degrees: none faces the rib at the front
WHEEL_MARGIN = 2.0                      # the socket ends this far below the focus wheel
SOCKET_WALL = 5.0
HOLDER_PLATE_THICKNESS = 8.0            # CHOSEN: the plate both sockets are part of
HOLDER_RIB_WIDTH = 10.0                 # CHOSEN: a rib under the plate's front edge, the sockets' full height
MICROSCOPE_TO_ARM_GAP = 0.5             # CHOSEN: least gap between the microscope and the arm's block, to drop it in
HOLDER_FASTENER = "M3"                  # adapter to holder: 4 x M3 x 20 with nuts, fitted once (the bolts at hand)
NUT_ALLOWANCE = 0.3                     # added to the nut's size for its printed pocket
# The adapter works like the build plate's holder: a sleeve that slides onto the arm's tongue from the front, the
# knob's screw entering the U-slot in its top, clamped by the knob; under it a flange bolted to the holder plate.
# Unlike the original (which stops wherever the screw meets the slot's end, with play), its closed front wall butts
# against the tongue's front face: that fixes where the sockets sit, front to back.
SLEEVE_SIDE_CLEARANCE = 0.25            # CHOSEN: the hollow is the tongue plus this each side (resin holes print small;
                                        # the original's 30.37 over the 30.1 tongue leaves only 0.13 mm)
SLEEVE_BOTTOM_CLEARANCE = 1.0           # CHOSEN: room under the tongue (the sleeve hangs from the tongue's top)
SLEEVE_BACK_CLEARANCE = 0.5            # CHOSEN: the sleeve's open end stops this far short of the black arm behind the
                                        # tongue (the tongue is 32.65 mm deep)
SLOT_WIDTH = 9.55                       # MEASURED 15 Dec 2026: the U-slot for the knob's screw
SLOT_END_CLEARANCE = 1.0                # CHOSEN: the slot's round end lies this far past the screw, so the front wall,
                                        # not the screw, stops the sleeve
SLEEVE_WALL = 3.0                       # CHOSEN: printed walls (the original is thin sheet metal)
FLANGE_WIDTH = 60.0                     # CHOSEN: wide enough for the bolts to sit outside the sleeve's walls
ADAPTER_BASE_THICKNESS = 6.0            # the flange's thickness: the sockets end at its underside
ADAPTER_BOLT_INSET = 6.0                # bolt centres from the flange's edges (the back pair, and both pairs from the sides)
ADAPTER_FRONT_BOLT_INSET = 9.5          # CHOSEN 17 Dec 2026: the front pair, further in, so its nuts sit inside the sliding
                                        # frame's beam (at 6.0 they broke through its front edge once the arm's position
                                        # was corrected; adapters printed before then have them at 6.0)
MIN_NUT_WALL = 2.0                      # CHOSEN: least resin between a nut pocket and a part's outer face

# ---- alignment test piece (alignment_test_drill_template.py; kicad/pcb_fabrication_automation/alignment_test_piece) ----
# A third hole far from the line through the two measuring holes, with a copper ring around it in the test artwork: after
# an aligned exposure, the ring's centre against the hole's centre is the true registration error there, away from the
# measuring windows (which harden a copper square round each measuring hole and so can't show it).
ALIGNMENT_TEST_HOLE = (37.5, 40.0)      # CHOSEN: midway along, 35.5 mm across from the measuring-hole line (a turn shows
                                        # most here), 10 mm inside a 50 mm blank's far edge, far outside both 6 mm windows
ALIGNMENT_TEST_BLANK = (75.0, 50.0)     # CHOSEN: the blank, along the end face x along the side face (the plug's blank)

# ---- press plate (press_plate.py) -----------------------------------------------------------------------------------
# Lies loose on the board's back from the moment the board is pushed into the stopper's corner until the exposure ends,
# so the board can't move between the measuring photos and the exposure, and its film is pressed flat on the screen.
# Weight: flattening a 75 mm board bowed 0.1 mm takes about 4 N at its centre (simply supported 1.6 mm FR-4: F = 48 E I
# delta / L^3, E 20 GPa), so about 0.4 kg; resin alone gives ~60 g, so steel flat-bar pieces lie in pockets, only where
# nothing that comes down with the arm reaches (the lens is 19 mm above the screen over each measuring hole, the holders
# at least 34.6 mm elsewhere: worked out from the models by press_plate.py's checks).
PRESS_BOARD = (75.0, 50.0)              # CHOSEN: the standard blank, along the end face x along the side face
BOARD_THICKNESS = 1.6                   # the blank's thickness
MEASURING_HOLE_DIAMETER = 3.0           # the finished measuring hole (2.8 mm drill, reamed to 3 mm)
PRESS_PLATE_THICKNESS = 6.0             # CHOSEN: stiff enough to spread the bars' load; floor under the bars below
PRESS_EDGE_INSET = 1.0                  # CHOSEN: the plate stops this far inside the board's edges, so it never touches
                                        # the stopper's faces (it must not push the board out of the corner)
PRESS_WINDOW_CLEARANCE = 1.0            # CHOSEN: added to each window's radius beyond the microscope's view cone
PRESS_ARM_CLEARANCE = 2.0               # CHOSEN: least gap between the plate or its bars and anything on the arm, arm down
STEEL_BAR_SECTION = (25.0, 10.0)        # MEASURE: the flat bar's width and thickness (25 x 10 mm mild steel, nominal)
STEEL_BAR_LONG = 70.0                   # CHOSEN: pieces this long, stacked flat, along the board's far edge
STEEL_BAR_LAYERS = 2                    # long pieces stacked flat in the far pocket
STEEL_BAR_SHORT = 30.0                  # CHOSEN: one piece this long standing on its 10 mm edge in the middle, between
                                        # the microscopes' footprints (only 13 mm of plate is left across there)
STEEL_DENSITY = 7.85                    # g/cm^3, mild steel
RESIN_DENSITY = 1.15                    # g/cm^3, cured standard resin (about)
PRESS_POCKET_FLOOR = 2.0                # CHOSEN: resin under the bars
PRESS_POCKET_CLEARANCE = 0.5            # CHOSEN: each side: a sawn bar drops in without forcing
PRESS_POCKET_WALL = 3.0                 # CHOSEN: least resin between a pocket and the plate's edge or a window
PRESS_PLATE_FACE_DOWN = (0, 0, -1)      # print position: the face that lies on the board down

# ---- drill template for the standard measuring holes (measuring_hole_drill_template.py) ------------------------------
DRILL_GUIDE_DIAMETER = 2.95             # CHOSEN for the 2.8 mm drill; if your print makes the guide too tight, raise it
GUIDE_LENGTH = 8.0                      # the plate's thickness: a long guide keeps the drill square to the board
TEMPLATE_WIDTH = 14.0                   # across the board, from the long edge
TEMPLATE_END_MARGIN = 6.0               # past hole 2
LIP_THICKNESS = 3.0                     # the two lips that press against the board's reference edges
LIP_DEPTH = 1.2                         # below the plate: less than the 1.6 mm board, so the plate sits on the board

# ── Print positions ──
# The direction, in each part's own axes, that goes onto the build plate. The STL files are written already turned
# this way, so the slicer opens each part ready to print (no turning by hand). Every part's checks also fail if, in
# this position, a face wider than MAX_UNSUPPORTED_WIDTH would print over nothing (the adapter's first print, lying on
# its flange, grew its roof over the empty sleeve and came out ragged underneath).
STOP_FACE_DOWN = (0, 0, 1)              # top face down, pins up
STOP_PLATE_CHAMFER = 0.8               # CHOSEN 21 Dec 2026: chamfer round the face on the build plate (printed with
                                        # no supports), so a scraper gets under it
PIN_FIT_FACE_DOWN = (0, 0, -1)          # tabs down, pins up
TEMPLATE_FACE_DOWN = (0, 0, 1)          # top face down, lips up
HOLDER_FACE_DOWN = (0, 0, 1)            # the plate's flat top face down, sockets up
ADAPTER_FACE_DOWN = (0, 1, 0)           # the closed front face down: every wall then grows straight up
SOCKET_FIT_FACE_DOWN = (0, 0, -1)       # strip down
MAX_UNSUPPORTED_WIDTH = 3.0             # mm: a resin layer spans about this much on its own

# ---- sliding microscope holder (sliding_microscope_holder.py) ---------------------------------------------------------
# Socket 1 stays fixed over hole 1: that hole is always 4.5 mm from the end bar, whatever the blank's length and after
# an end-for-end turn. Socket 2 is on a carriage that slides along the frame's front wall and is clamped there by two
# bolts through one slot. The frame is a closed ring (back beam under the adapter, socket 1, front wall, end bridge)
# around the gap the microscope moves along; it must be one flat print, so its length sets the reach. The front wall
# (the rail) is a separate part bolted across the frame's front, so its slot can be printed upright.
SLIDE_FASTENER = "M3"
SLIDE_BOLT_LENGTH = 20.0                # MEASURED 16 Dec 2026: the bolts at hand are M3 x 20 (50 of them)
FRAME_LENGTH = 150.0                    # CHOSEN: printable flat on the 153.4 mm build plate
FRONT_WALL_THICKNESS = 6.0              # CHOSEN: the wall the carriage is clamped to
FRAME_BRIDGE_WIDTH = 10.0               # CHOSEN: the bridge closing the frame's far end (room for the rail's nuts)
SOCKET1_BLOCK_EXTRA = 3.0               # CHOSEN: socket 1's block reaches this far past its ring (room for the rail's nuts)
RAIL_JOINT_SPREAD = 4.0                 # the rail's two bolts at each end sit this far above and below the clamp slot's line
RAIL_JOINT_HOLE = 3.25                  # CHOSEN: close-fit holes for the rail's bolts (print about 3.08 for a 3.0 bolt), so
                                        # the bolts, not the loose nuts, set the rail's height
CARRIAGE_HOOK = 4.0                     # CHOSEN: the carriage hangs on the rail's top edge by a hook this thick: its weight
                                        # sets its height (same as socket 1) before the bolts are tightened
CARRIAGE_GAP = 0.5                      # CHOSEN: between the carriage and the frame's other parts
CLAMP_BOLT_OFFSET = 16.0                # CHOSEN: each clamp bolt this far from the socket's axis along the slide: beyond
                                        # the 15.4 mm bore radius, so no bolt can ever reach the microscope
SLIDING_FINGER_ANGLE = 90.0             # CHOSEN: both sockets' fingers at 90, 210 and 330 degrees, clear of every bolt
CLAMP_BAR_THICKNESS = 3.0               # the printed long washer under the bolt heads (no metal washers needed)
SLIDE_CHECK_STEP = 1.0                  # CHOSEN: the sweep check's step along the travel; thinner than every part
SLIDING_HOLDER_FACE_DOWN = (0, 0, 1)    # frame: its flat top face down
RAIL_FACE_DOWN = (0, 1, 0)              # rail: its front face down, so the clamp slot runs straight up (lying on its back
                                        # or top, the wall under the slot would hang across the slot's whole length)
CARRIAGE_FACE_DOWN = (0, 0, 1)          # carriage: its flat top face down
CLAMP_BAR_FACE_DOWN = (0, 0, -1)

# ---- sliding drill template (sliding_drill_template.py) ----------------------------------------------------------------
# Guide 1 is fixed 4.5 mm from the near end's lip. Guide 2 is on a carriage with its own lip, pushed against the
# board's far short end: so hole 2 always lands 4.5 mm from that end and the two holes are symmetric on any blank
# (no cutting the blank to an exact length, no measuring). The carriage is clamped to the back wall like the holder's.
TEMPLATE_LONGEST_BOARD = 110.0          # CHOSEN: covers the sliding holder's reach (54.3 to 106.7 mm blanks, printed by its script)
TEMPLATE_SHORTEST_BOARD = 51.0          # CHOSEN: about the holder's shortest (the two sockets side by side)
SLIDING_TEMPLATE_LIP = 5.0              # CHOSEN: the front lip, thicker than the fixed template's, because the drill
                                        # slot leaves only 2 mm of the plate in front of it
TEMPLATE_BAR_THICKNESS = 5.0            # the bar that lies on the board
TEMPLATE_CARRIAGE_HEIGHT = 8.0          # the carriage on the bar: guide 2 is this plus the bar long (12.7 mm)
TEMPLATE_WALL_THICKNESS = 6.0           # the back wall the carriage is clamped to
DRILL_KEY_WIDTH = 4.6                   # CHOSEN: the carriage's key in the bar's drill slot, around guide 2
DRILL_SLOT_CLEARANCE = 0.2              # each side of the key
TEMPLATE_CLAMP_BOLT_OFFSET = 12.0       # CHOSEN: clamp bolts this far from guide 2, clear of the key and its lip
SLIDING_TEMPLATE_FACE_DOWN = (-1, 0, 0) # the bar stands on its near end: every slot and wall then grows straight up
TEMPLATE_CARRIAGE_FACE_DOWN = (0, 0, 1)
