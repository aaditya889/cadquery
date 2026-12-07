"""Enclosure for the ESP8684 smart plug rev A board (kicad/smart_switch/esp8684_smart_plug_rev_a), printed on the
Anycubic Photon Mono 4 Ultra (build plate 153.4 x 87 mm, height 165 mm). Writes base.stl, lid.stl, plunger.stl.

Layout (x along the box's length, y across, z up; the box's inside bottom-left corner is the origin):
- The board (80 x 52 mm) sits copper side up on four 20 mm posts; its through-hole parts (relay, supply, terminal, fuse,
  varistor, all up to about 16 mm tall) hang between the posts. M2.5 nylon screws through the board's 3.0 mm holes
  into the posts (2.0 mm pilot holes: the nylon screw cuts its own thread; finger-tight only).
- The 16 A socket mounts in the lid above the board's mains half (the left 41 mm: terminal, relay contacts, supply AC
  pins), so its live back is never above the low-voltage side. Its opening and two screws (60.3 mm apart, the usual
  Indian/BS plate spacing) are parameters: measure the socket and set SOCKET_* before printing.
- The mains cable enters the left wall through a PG9 cable gland (15.2 mm hole), next to the board's screw terminal.
- The lid has a light tube over the status LED and a guide tube with a separate printed plunger over the BOOT / ON-OFF
  button.
Material: standard resin is brittle and not flame-rated. Use a tough (ABS-like) resin, keep the 3 mm walls, and treat
the box as a cover, not as the safety insulation: every live part stays inside, with no openings near them.
Run:  python3 smart_plug_enclosure.py   (from this folder; STLs land next to this file)
"""
import os

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
WALL, FLOOR, LID = 3.0, 3.0, 3.0
BOARD_W, BOARD_H, BOARD_T = 80.0, 52.0, 1.6
BOARD_AT = (12.0, 9.0)            # board's bottom-left corner inside the box: 12 mm for the gland and wires on the left
POST_H, POST_D, PILOT = 20.0, 5.0, 2.0   # 5 mm: the post at H1 clears the screw terminal body (from y 6.1)
INSIDE = (12.0 + BOARD_W + 10.0, BOARD_H + 18.0, 60.0)   # 10 mm beyond the board's right edge: the antenna overhang (5.4)
# Board holes, KiCad coordinates (x right, y down from the board's top-left corner): layout.py HOLES
HOLES = [(3.5, 3.5), (3.5, 46.5), (74.5, 48.5), (74.5, 3.5)]
LED, BUTTON = (64.7, 23.5), (59.0, 34.5)                  # D2 and SW1, KiCad coordinates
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
        cq.exporters.export(part, os.path.join(HERE, f"{name}.stl"))
        print(f"{name}.stl  {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")
