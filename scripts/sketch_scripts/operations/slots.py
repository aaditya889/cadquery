from __future__ import annotations
import cadquery as cq

def create_rectangular_slot(object: cq.Workplane, slotProperties: dict, faces: list[str], slotName: str) -> tuple[cq.Workplane, dict]:
  slot_planes = {slotName: dict()}

  for face in faces:
    slot_planes[slotName][face] = dict()
    entry_wp = object.faces(face).workplane()
    slot_planes[slotName][face]["entry"] = entry_wp.plane
    slot_planes[slotName][face]["floor"] = entry_wp.workplane(offset=-slotProperties["depth"]).plane
    slot_planes[slotName][face]["left"] = entry_wp.workplane().transformed(rotate=(0, 90, 0), offset=(slotProperties["length"]/2, 0, -slotProperties["depth"]/2)).plane
    slot_planes[slotName][face]["right"] = entry_wp.workplane().transformed(rotate=(0, -90, 0), offset=(-slotProperties["length"]/2, 0, -slotProperties["depth"]/2)).plane
    object = object.faces(face).workplane(centerOption="CenterOfBoundBox").rect(slotProperties["length"], slotProperties["width"]).cutBlind(-slotProperties["depth"])

  return (object, slot_planes)


from component_framework.surface_features import surface_feature  # noqa: E402


@surface_feature
def add_rectangular_slot(part, frame, length: float = 10.0, width: float = 4.0, depth: float = 3.0):
    """
    A rectangular slot cut into the part at the place: centred on it, `length` along its x direction (or `along`),
    `width` across, `depth` into the part.   part.faces(">X").add_rectangular_slot(length=10, width=4, depth=3)
    """
    pocket = cq.Workplane("XY").box(length, width, depth + 0.01, centered=(True, True, False)).translate((0, 0, -depth))
    return part.cut(cq.Workplane(obj=pocket.val().moved(frame)))
