"""
component_framework/printing.py — Turning a part into its print position, and finding what would print over nothing.

A resin printer builds the part hanging from the build plate, one layer at a time. A face that points back at the
plate, with empty space between it and the plate, has nothing to grow from: its first layers are films held only at
their edges, and each peel off the vat's film bends or tears them. Narrow ledges survive (a resin layer spans a few
millimetres on its own); wide ones do not.

    oriented = print_position(solid, face_down=(0, 1, 0))     # that local direction points at the plate
    problems = unsupported_faces(oriented)                     # [] when nothing wide faces the plate in mid-air
"""

from __future__ import annotations
import math
import cadquery as cq
from .booleans import to_workplane

DOWN = cq.Vector(0, 0, -1)


def print_position(solid, face_down=(0, 0, -1)) -> cq.Workplane:
    """The solid turned so the local direction `face_down` points at the build plate (-z), lying on z = 0 and
    centred on the origin in x and y, as a slicer expects it."""
    shape = to_workplane(solid).val()
    d = cq.Vector(*face_down).normalized()
    axis, cosine = d.cross(DOWN), d.dot(DOWN)
    if axis.Length > 1e-9:
        shape = shape.rotate(cq.Vector(0, 0, 0), axis, math.degrees(math.acos(max(-1.0, min(1.0, cosine)))))
    elif cosine < 0:                                                   # pointing straight up: turn it over
        shape = shape.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
    box = shape.BoundingBox()
    shape = shape.translate(cq.Vector(-(box.xmin + box.xmax) / 2, -(box.ymin + box.ymax) / 2, -box.zmin))
    return cq.Workplane("XY").add(shape)


def _supported_length(face, solid, probe: float = 0.2) -> float:
    """How much of the face's outline rests on material printed before it: an edge counts when, just outside the
    face and a little towards the plate, there is solid (a wall the face grows out of). An edge that opens into air
    holds nothing up."""
    total = 0.0
    normal = face.normalAt(face.Center())
    for edge in face.Edges():
        middle, tangent = edge.positionAt(0.5), edge.tangentAt(0.5)
        side = normal.cross(tangent).normalized()
        inside = face.distance(cq.Vertex.makeVertex(*(middle + side * 0.05).toTuple())) < 1e-4
        outward = side * (-1 if inside else 1)
        point = middle + outward * probe + DOWN * probe
        if solid.isInside(point, 1e-6):
            total += edge.Length()
    return total


def unsupported_faces(oriented, max_width: float = 3.0, steepest: float = 45.0) -> list[str]:
    """
    Flat faces of a part already in print position that look back at the plate (within `steepest` degrees of
    straight down), are not on the plate, and span more than `max_width` mm between the edges that hold them up.
    Span is 2 * area / (length of the outline resting on earlier material): a strip held along both long sides gives
    its width, a ledge held along one side twice its reach, a strip held only at its two ends (a bridge) its length,
    a face held nowhere (an island) is always reported.
    Curved faces are not checked: a horizontal hole's top is a curved face and prints fine up to about 8 mm.
    """
    problems = []
    limit = math.cos(math.radians(steepest))
    solid = to_workplane(oriented).val()
    for face in to_workplane(oriented).faces().vals():
        if face.geomType() != "PLANE":
            continue
        normal = face.normalAt(face.Center())
        if normal.dot(DOWN) < limit or face.BoundingBox().zmin < 0.01:
            continue
        held = _supported_length(face, solid)
        span = 2 * face.Area() / held if held > 1e-6 else float("inf")
        if span > max_width:
            centre = face.Center()
            what = "held nowhere" if held <= 1e-6 else f"spanning {span:.1f} mm"
            problems.append(f"a face at height {centre.z:.1f} mm looks at the plate {what} with nothing under it "
                            f"(centre x {centre.x:.1f}, y {centre.y:.1f}, area {face.Area():.0f} mm²)")
    return problems
