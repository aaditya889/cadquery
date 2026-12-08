"""Enclosure for the ESP8684 smart plug boards (kicad/smart_switch/esp8684_smart_plug_rev_a and _rev_b), printed on the
Anycubic Photon Mono 4 Ultra (build plate 153.4 x 87 mm, height 165 mm). Writes <rev>_base.stl, <rev>_lid.stl,
<rev>_plunger.stl. The two revisions share the mains half (terminal, fuse, varistor, supply, relay at the same board
coordinates), so the gland and the socket sit in the same place; only the board size, holes, LED and button differ.

Layout (x along the box's length, y across, z up; the box's inside bottom-left corner is the origin):
- The board (rev A 80 x 52 mm, rev B 73 x 48 mm) sits copper side up on four 20 mm posts; its through-hole parts (relay, supply, terminal, fuse,
  varistor, all up to about 16 mm tall) hang between the posts. M2.5 nylon screws through the board's 3.0 mm holes
  into the posts (2.0 mm pilot holes: the nylon screw cuts its own thread; finger-tight only).
- The 16 A socket mounts in the lid above the board's mains half (the left 41 mm: terminal, relay contacts, supply AC
  pins), so its live back is never above the low-voltage side. Its opening and two screws (60.3 mm apart, the usual
  Indian/BS plate spacing) are parameters: measure the socket and set SOCKET_* before printing.
- The mains cable enters the left wall through a PG9 cable gland (15.2 mm hole), next to the board's screw terminal.
- The lid has a light tube over the status LED and a guide tube with a separate printed plunger over the BOOT / ON-OFF
  button.
- Rev B's breakout header J3 and program header J2 stay inside the closed box (no opening: the box is a mains enclosure);
  use them with the lid off and the board unplugged from mains.
Material: standard resin is brittle and not flame-rated. Use a tough (ABS-like) resin, keep the 3 mm walls, and treat
the box as a cover, not as the safety insulation: every live part stays inside, with no openings near them.
Run:  python3 smart_plug_enclosure.py [rev_a|rev_b]   (default rev_b; from this folder; STLs land next to this file)
"""
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
WALL, FLOOR, LID = 3.0, 3.0, 3.0
BOARD_T = 1.6
# Per board, KiCad coordinates (x right, y down from the board's top-left corner): size, holes (layout.py HOLES),
# D2 (LED) and SW1 (button) centres; at = the board's bottom-left corner inside the box (12 mm on the left for the gland
# and wires); inside = box inside size: 10 mm beyond the board's right edge for the module's antenna overhang (rev A
# 5.4 mm, rev B 4.3 mm), 70 mm across (rev B: kept at rev A's width, as the socket's screws are 60.3 mm apart), 60 tall.
BOARDS = {
    "rev_a": dict(size=(80.0, 52.0), at=(12.0, 9.0), inside=(102.0, 70.0, 60.0),
                  holes=[(3.5, 3.5), (3.5, 46.5), (74.5, 48.5), (74.5, 3.5)], led=(64.7, 23.5), button=(59.0, 34.5)),
    "rev_b": dict(size=(73.0, 48.0), at=(12.0, 11.0), inside=(95.0, 70.0, 60.0),
                  holes=[(3.5, 3.5), (3.5, 44.5), (68.5, 44.5), (69.5, 3.5)], led=(58.5, 18.6), button=(58.2, 42.2)),
}
REV = sys.argv[1] if len(sys.argv) > 1 else "rev_b"
(BOARD_W, BOARD_H), BOARD_AT, INSIDE = BOARDS[REV]["size"], BOARDS[REV]["at"], BOARDS[REV]["inside"]
HOLES, LED, BUTTON = BOARDS[REV]["holes"], BOARDS[REV]["led"], BOARDS[REV]["button"]
POST_H, POST_D, PILOT = 20.0, 5.0, 2.0   # 5 mm: the post at H1 clears the screw terminal body (from y 6.1)
BUTTON_TOP = 1.5                  # TS-1187 cap height above the board (mm): measure yours
SOCKET_OPENING = (42.0, 42.0)     # rectangular cut-out for the socket body (x, y)
SOCKET_SCREWS = 60.3              # screw centres, along y
SOCKET_SCREW_D = 3.6
SOCKET_CENTRE_X = 12.0 + 20.0     # over the board's mains half
GLAND_D, GLAND_Z = 15.2, 32.0
LID_SCREW_D, LID_SCREW_PILOT, BOSS = 2.8, 2.2, 7.0


def board_xy(x, y):
    """KiCad board coordinates -> box coordinates (CAD y points up)."""
    return BOARD_AT[0] + x, BOARD_AT[1] + BOARD_H - y


def base():
    ox, oy, oz = INSIDE
    box = cq.Workplane("XY").box(ox + 2 * WALL, oy + 2 * WALL, oz + FLOOR, centered=False).translate((-WALL, -WALL, -FLOOR))
    box = box.cut(cq.Workplane("XY").box(ox, oy, oz + 1, centered=False))
    for x, y in HOLES:                                   # board posts
        px, py = board_xy(x, y)
        post = cq.Workplane("XY").center(px, py).circle(POST_D / 2).extrude(POST_H)
        box = box.union(post).cut(cq.Workplane("XY").workplane(offset=POST_H - 12).center(px, py).circle(PILOT / 2).extrude(13))
    for cx, cy in ((BOSS / 2, BOSS / 2), (ox - BOSS / 2, BOSS / 2), (BOSS / 2, oy - BOSS / 2), (ox - BOSS / 2, oy - BOSS / 2)):
        boss = cq.Workplane("XY").center(cx, cy).rect(BOSS, BOSS).extrude(oz)
        box = box.union(boss).cut(cq.Workplane("XY").workplane(offset=oz - 12).center(cx, cy).circle(LID_SCREW_PILOT / 2).extrude(13))
    gland_y = board_xy(0, 17.5)[1]                       # level with the terminal's live pin
    box = box.cut(cq.Workplane("YZ").workplane(offset=-WALL - 1).center(gland_y, GLAND_Z).circle(GLAND_D / 2).extrude(WALL + 2))
    return box


def lid():
    ox, oy, oz = INSIDE
    plate = cq.Workplane("XY").box(ox + 2 * WALL, oy + 2 * WALL, LID, centered=False).translate((-WALL, -WALL, oz))
    sx, sy = SOCKET_CENTRE_X, oy / 2
    plate = plate.cut(cq.Workplane("XY").workplane(offset=oz - 1).center(sx, sy).rect(*SOCKET_OPENING).extrude(LID + 2))
    for dy in (-SOCKET_SCREWS / 2, SOCKET_SCREWS / 2):
        plate = plate.cut(cq.Workplane("XY").workplane(offset=oz - 1).center(sx, sy + dy).circle(SOCKET_SCREW_D / 2).extrude(LID + 2))
    for cx, cy in ((BOSS / 2, BOSS / 2), (ox - BOSS / 2, BOSS / 2), (BOSS / 2, oy - BOSS / 2), (ox - BOSS / 2, oy - BOSS / 2)):
        plate = plate.cut(cq.Workplane("XY").workplane(offset=oz - 1).center(cx, cy).circle(LID_SCREW_D / 2).extrude(LID + 2))
    board_top = POST_H + BOARD_T
    lx, ly = board_xy(*LED)                              # light tube: ends 1.5 mm above the LED
    tube = cq.Workplane("XY").workplane(offset=board_top + 1.5).center(lx, ly).circle(3.0).extrude(oz - board_top - 1.5)
    plate = plate.union(tube).cut(cq.Workplane("XY").workplane(offset=board_top).center(lx, ly).circle(1.6).extrude(oz))
    bx, by = board_xy(*BUTTON)                           # plunger guide: 15 mm tube under the lid
    guide = cq.Workplane("XY").workplane(offset=oz - 15).center(bx, by).circle(3.5).extrude(15)
    plate = plate.union(guide).cut(cq.Workplane("XY").workplane(offset=oz - 16).center(bx, by).circle(2.2).extrude(LID + 17))
    return plate


def plunger():
    """Rod 4.0 mm through the 4.4 mm guide; a 6 mm collar under the guide keeps it in; 1.5 mm proud of the lid."""
    _, _, oz = INSIDE
    board_top = POST_H + BOARD_T
    length = oz + LID + 1.5 - (board_top + BUTTON_TOP)
    rod = cq.Workplane("XY").circle(2.0).extrude(length)
    collar_z = (oz - 15) - (board_top + BUTTON_TOP) - 2.0
    return rod.union(cq.Workplane("XY").workplane(offset=collar_z).circle(3.0).extrude(1.5))


if __name__ == "__main__":
    for name, part in (("base", base()), ("lid", lid()), ("plunger", plunger())):
        bb = part.val().BoundingBox()
        cq.exporters.export(part, os.path.join(HERE, f"{REV}_{name}.stl"))
        print(f"{REV}_{name}.stl  {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")
