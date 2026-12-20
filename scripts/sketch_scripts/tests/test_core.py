"""
Checks for the port / mate engine and the feature parts.
Run: python3 tests/test_core.py   (or `pytest tests/` if pytest is installed), from sketch_scripts/.
"""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import cadquery as cq
from component_framework import Component, Port, fuse_all, assemble, export_assembly, frame_of
from features import BearingHousing, ScrewBoss, MountingPlate, LocatingPin, DropInSocket, SpringFingers, add_spring_finger
from operations.slots import create_rectangular_slot

TOL = 1e-6


def close(a: cq.Vector, b, tol=TOL) -> bool:
    return (a - cq.Vector(b)).Length < tol


class Box(Component):
    def __init__(self, name="box", size=(20, 10, 10)):
        super().__init__(name)
        self.size = size

    def _build(self):
        lx, ly, lz = self.size
        self.add_port("top", origin=(0, 0, lz), normal=(0, 0, 1), x_dir=(1, 0, 0))
        self.add_port("bottom", origin=(0, 0, 0), normal=(0, 0, -1), x_dir=(1, 0, 0))
        self.add_port("side", origin=(lx / 2, 0, lz / 2), normal=(1, 0, 0), x_dir=(0, 1, 0))
        return cq.Workplane("XY").box(lx, ly, lz, centered=(True, True, False))


def test_port_keeps_x_dir():
    p = Port("p", (1, 2, 3), normal=(0, 1, 0), x_dir=(0, 0, 1))
    assert close(p.origin, (1, 2, 3)) and close(p.normal_vector, (0, 1, 0)) and close(p.x_dir, (0, 0, 1))


def test_plane_round_trip_keeps_x_dir():
    plane = cq.Plane(origin=(5, -2, 7), xDir=(0, 1, 0), normal=(1, 0, 0))
    q = Port("q", plane)
    assert close(q.origin, plane.origin) and close(q.x_dir, plane.xDir) and close(q.normal_vector, plane.zDir)
    moved = q.moved(cq.Location(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 90))
    assert close(moved.x_dir, (-1, 0, 0)) and close(moved.normal_vector, (0, 1, 0))


def test_mate_coincident_and_repeatable():
    base, lid = Box("base"), Box("lid", size=(10, 10, 4))
    base.translate((100, 0, 0))
    lid.mate("bottom", to=base, to_port="top", invert=True)
    first = lid.location.toTuple()
    lid.mate("bottom", to=base, to_port="top", invert=True)          # repeating must not stack
    assert lid.location.toTuple() == first
    assert close(lid.port("bottom").origin, base.port("top").origin)
    assert close(lid.port("bottom").normal_vector, -base.port("top").normal_vector)
    assert close(lid.port("bottom").x_dir, base.port("top").x_dir)  # in-plane direction kept
    bb = lid.bounding_box()
    assert abs(bb.zmin - 10) < 1e-6 and abs(bb.zmax - 14) < 1e-6 and abs(bb.xmin - 95) < 1e-6


def test_invert_does_not_mutate_parent():
    base, a, b = Box("base"), Box("a", (4, 4, 4)), Box("b", (4, 4, 4))
    before = base.local_port("top").loc.toTuple()
    a.mate("bottom", to=base, to_port="top", invert=True)
    b.mate("bottom", to=base, to_port="top", invert=True)
    assert base.local_port("top").loc.toTuple() == before
    assert a.location.toTuple() == b.location.toTuple()


def test_rebuild_keeps_solid_and_ports_together():
    base, lid = Box("base"), Box("lid", (6, 6, 2))
    lid.mate("bottom", to=base, to_port="side", invert=True)
    port_before, bb_before = lid.port("top").origin, lid.bounding_box()
    lid.build(force_rebuild=True)
    assert close(lid.port("top").origin, port_before)
    assert abs(lid.bounding_box().xmax - bb_before.xmax) < 1e-6


def test_child_placed_in_parent_frame_during_build():
    class Holder(Component):
        def _build(self):
            body = cq.Workplane("XY").box(30, 30, 10, centered=(True, True, False))
            self.add_port("cup_seat", origin=(0, 0, 10), normal=(0, 0, 1))
            cup = BearingHousing(bearing="608")
            cup.mate("mount_face", to=self.local_port("cup_seat"), invert=True)
            return fuse_all(body, cup)
    h = Holder("holder")
    local_bb = h.build().val().BoundingBox()
    h.translate((0, 0, 50))
    h.build(force_rebuild=True)                                      # rebuild after placement must not double-move
    assert abs(h.build().val().BoundingBox().zmax - local_bb.zmax) < 1e-6
    assert abs(h.bounding_box().zmax - (local_bb.zmax + 50)) < 1e-6


def test_feature_parts_valid():
    for part in (BearingHousing(), ScrewBoss(), MountingPlate()):
        assert part.val().isValid(), part
    plate = MountingPlate()
    assert close(plate.port("top_face").origin, (0, 0, plate.thickness))


def test_slot_planes_become_ports():
    class Slotted(Component):
        def _build(self):
            body = cq.Workplane("XY").box(40, 40, 20)
            body, planes = create_rectangular_slot(body, {"length": 10, "width": 4, "depth": 3}, [">X", "<X"], "slots")
            self.add_ports_from_planes(planes)
            return body
    s = Slotted("s")
    s.translate((0, 0, 100))
    assert "slots.>X.floor" in s.ports and "slots.<X.entry" in s.ports
    assert abs(s.port("slots.>X.entry").origin.z - 100) < 1e-6        # slot ports move with the part


def test_locating_parts():
    round_pin, diamond = LocatingPin(7.65, 3.0, 0.6), LocatingPin(7.65, 3.0, 0.6, diamond_width=4.0, free_axis="y")
    bb = diamond.build().val().BoundingBox()
    assert round_pin.build().val().isValid() and diamond.build().val().isValid()
    assert abs(bb.ylen - 4.0) < 1e-6 and abs(bb.xlen - 7.65) < 1e-6          # cut across y, full width across x
    assert close(round_pin.local_port("tip").origin, (0, 0, -3.0))
    socket = DropInSocket(29.5, 30.45, 3.0, 19.0, 5.0)
    assert socket.build().val().isValid() and close(socket.local_port("seat").origin, (0, 0, 3.0))
    assert abs(socket.build().val().BoundingBox().xlen - 40.45) < 1e-6
    springy = DropInSocket(29.5, 30.8, 3.0, 16.0, 5.0, fingers=SpringFingers(contact_diameter=29.8))
    solid = springy.build().val()
    assert solid.isValid() and len(solid.Solids()) == 1                      # the fingers stay joined at their roots
    assert solid.Volume() < DropInSocket(29.5, 30.8, 3.0, 16.0, 5.0).build().val().Volume()   # slots cut out
    assert SpringFingers().strain(30.28) < 0.01


def test_assembly_keeps_placements():
    import tempfile
    a, b = Box("a"), Box("a")                                  # same name: made unique
    b.mate("bottom", to=a, to_port="top", invert=True)
    asm = assemble(a, b, name="pair")
    names = sorted(child.name for child in asm.children)
    assert names == ["a", "a_2"]
    placed = {child.name: child.loc.toTuple()[0] for child in asm.children}
    assert abs(placed["a_2"][2] - 10.0) < 1e-6                 # b sits on a's top
    path = export_assembly(os.path.join(tempfile.mkdtemp(), "pair.step"), a, b)
    assert os.path.getsize(path) > 0


def test_features_attach_to_anything():
    from component_framework import add_component
    box = cq.Workplane("XY").box(30, 20, 10, centered=(True, True, False))
    options = dict(length=10, width=5, thickness=1.0, gap=0.6, slit=0.8, reach=0.3)
    as_method = box.faces(">Z").add_spring_finger(**options)                    # select a face, call the feature
    as_function = add_spring_finger(box.faces(">Z"), **options)                 # the part is found from the selection
    by_face = add_spring_finger(box.faces(">Z").val(), part=box, **options)     # a bare face, with the part
    by_port = add_spring_finger(Port("p", (0, 0, 10), normal=(0, 0, 1), x_dir=(1, 0, 0)), part=box, **options)
    for part in (as_method, as_function, by_face, by_port):
        solid = part.val()
        assert solid.isValid() and len(solid.Solids()) == 1
        assert abs(solid.BoundingBox().zmax - 10.3) < 1e-6                     # the pad stands 0.3 out of the face
    side = box.faces(">X").add_spring_finger(along=(0, 0, 1), **options)        # any face, any direction
    assert abs(side.val().BoundingBox().xmax - 15.3) < 1e-6
    both = box.faces(">X or <X").add_spring_finger(along=(0, 0, 1), **options)  # several faces: one at each
    assert abs(both.val().BoundingBox().xlen - 30.6) < 1e-6
    with_pin = box.faces(">Z").add_component(LocatingPin(4.0, 3.0), port="base", invert=True)   # a component on a face
    assert abs(with_pin.val().BoundingBox().zmax - 13.0) < 1e-6 and with_pin.val().isValid()
    assert abs(frame_of(box.faces(">Z").val()).toTuple()[0][2] - 10) < 1e-6
    from operations.slots import add_rectangular_slot
    slotted = box.faces(">X or <X").add_rectangular_slot(length=8, width=4, depth=3)
    assert abs(slotted.val().Volume() - (30 * 20 * 10 - 2 * 8 * 4 * 3)) < 1e-3
    pin = LocatingPin(4.0, 3.0).mate("base", to=box.faces(">Z"))                # mate still works with a face
    assert close(pin.port("base").origin, (0, 0, 10))




def test_print_position_and_unsupported_faces():
    """A box open at one end: lying on its closed side the roof prints over nothing; standing on its closed end
    nothing does. The exported part lies on z = 0."""
    import cadquery as cq
    from component_framework import Component, print_position, unsupported_faces

    class OpenBox(Component):
        def _build(self):
            return cq.Workplane("XY").box(30, 30, 20).faces(">Y").shell(-3)

    box = OpenBox("open box")
    assert box.print_problems((0, 0, -1))                     # lying flat: the 24 mm roof has nothing under it
    assert box.print_problems((0, -1, 0)) == []               # standing on its closed end: walls only
    assert abs(print_position(box.build(), (0, -1, 0)).val().BoundingBox().zmin) < 1e-6
    assert unsupported_faces(print_position(box.build(), (0, -1, 0))) == []


def test_unsupported_faces_sees_bridges():
    """A wall with a long slot through it, lying flat: the strip under the slot hangs between the slot's ends."""
    import cadquery as cq
    from component_framework import unsupported_faces, print_position
    wall = cq.Workplane("XY").box(100, 6, 18).faces(">Y").workplane().slot2D(80, 3.4).cutThruAll()
    assert unsupported_faces(print_position(wall, (0, 0, -1)))          # slot horizontal: a 80 mm bridge
    assert unsupported_faces(print_position(wall, (0, 1, 0))) == []      # slot upright: nothing hangs


def test_slide_and_sweep():
    """A block sliding towards a post: the sweep finds the hit only where the block reaches it."""
    import cadquery as cq
    from component_framework import Component, Slide, sweep_collisions

    class Block(Component):
        def _build(self):
            return cq.Workplane("XY").box(10, 10, 10)

    block = Block("block")
    post = cq.Workplane("XY").box(4, 10, 10).translate((30, 0, 0))
    slide = Slide(block, direction=(1, 0, 0), travel=(0, 30))
    hits = sweep_collisions(slide, {"post": post}, step=1.0)
    assert len(hits) == 1 and "24.0 to 30.0" in hits[0], hits         # at 23 it only touches
    assert sweep_collisions(Slide(block, (1, 0, 0), (0, 20)), {"post": post}) == []
    near = sweep_collisions(slide, {"post": post}, step=1.0, clearance=0.5)    # touching counts when sliding
    assert "23.0 to 30.0" in near[0], near
    slide.set(12)
    assert abs(block.world().val().BoundingBox().xmin - 7) < 1e-6
    slide.set(0)


def test_clamp_slide_features():
    """The slot cuts through, the nut pocket and its chute reach the top face, the clamp bar has two holes."""
    import cadquery as cq
    from features import add_clamp_slot, add_captive_nut_hole, ClampBar
    wall = cq.Workplane("XY").box(100, 6, 18)
    cut = wall.faces(">Y").add_clamp_slot(length=60, depth=7)
    assert cut.val().isValid() and cut.val().Volume() < wall.val().Volume() - 60 * 3.4 * 6 * 0.99
    block = cq.Workplane("XY").box(40, 20, 18)
    place = cq.Location(cq.Plane(origin=(0, 10, 0), xDir=(-1, 0, 0), normal=(0, 1, 0)))     # frame y points up
    nutted = add_captive_nut_hole(place, part=block, depth=14, nut_at=8, entry=10)
    assert nutted.val().isValid()
    assert not nutted.val().isInside(cq.Vector(0, 10 - 9.3, 8.9))      # the chute is open just under the top face
    assert len(ClampBar(32).build().faces("<Z").edges("%CIRCLE").vals()) == 2


def test_linear_scale():
    """The scale cuts a line per step into the face (none elsewhere) and keeps one valid solid."""
    from features import add_linear_scale
    plate = cq.Workplane("XY").box(40, 6, 3, centered=(False, False, False)).translate((0, 0, -3))
    zero = cq.Location(cq.Plane(origin=(5, 0, 0), xDir=(1, 0, 0), normal=(0, 0, 1)))
    out = add_linear_scale(zero, part=plate, start=1, stop=9, long_every=100)       # nine lines, no numbers
    assert out.val().isValid() and len(out.solids().vals()) == 1
    lines = (8 * 1.5 + 2.5) * 0.4 * 0.4                                             # 5 is a mid line
    assert abs(plate.val().Volume() - out.val().Volume() - lines) < 1e-3
    assert out.val().isInside(cq.Vector(5 + 0.5, 0.2, -0.2))                          # between two lines: solid
    assert not out.val().isInside(cq.Vector(5 + 3, 0.2, -0.2))                        # on line 3: cut


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"{len(tests)} passed")
