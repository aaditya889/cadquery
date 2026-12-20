"""Edges for resin printing straight on the build plate."""
import cadquery as cq


def chamfer_plate_edge(part: cq.Workplane, face_down: tuple, size: float) -> cq.Workplane:
    """A 45 degree chamfer of `size` mm round the outside edge of the face that goes on the build plate (the face
    whose outward normal is `face_down`, as given to Component.export / print_problems). A scraper then has an edge to
    get under, and the first layers' spread ("elephant's foot") leaves no lip. Holes in that face are left as they are."""
    selector = {(0, 0, 1): ">Z", (0, 0, -1): "<Z", (0, 1, 0): ">Y", (0, -1, 0): "<Y", (1, 0, 0): ">X",
                (-1, 0, 0): "<X"}[tuple(int(v) for v in face_down)]
    face = part.faces(selector).val()
    return part.newObject(face.outerWire().Edges()).chamfer(size)
