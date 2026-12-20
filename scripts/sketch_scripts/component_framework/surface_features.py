"""
component_framework/surface_features.py — Features you add at a place: pick a face (or any place) and ask for the
feature. Nothing to mate, nothing else to pass.

    part = part.faces(">Z").add_spring_finger()                 # select a face, call the feature: CadQuery style
    part = add_spring_finger(part.faces(">Z"), reach=0.4)       # the same as a function; the part is found from it
    part = add_spring_finger(some_face, part=part)              # a bare face, Port, Plane or Location: say the part
    part = part.faces(">Z or <Z").add_spring_finger()           # several faces: one at each
    part = part.faces(">Z").add_component(LocatingPin(4, 3))    # any Component, put on the face by one of its ports

Writing a new feature (a groove, a pattern, a boss ...) is one function that gets the part and a frame; the decorator
gives it both forms above:

    @surface_feature
    def add_groove(part, frame, width=2.0, depth=1.0):
        '''frame: origin on the surface, normal out of the part, x along the groove.'''
        return part.cut(...)        # geometry built in the frame's local coordinates, then .moved(frame)
"""

from __future__ import annotations
import functools
import cadquery as cq
from .booleans import to_workplane
from .ports import frame_of


def _places(at, along) -> list:
    """Every place in `at` as a frame: each selected face of a Workplane, or the one place given."""
    if isinstance(at, cq.Workplane):
        faces = [o for o in at.objects if isinstance(o, cq.Face)]
        if faces:
            return [frame_of(f, along=along) for f in faces]
    return [frame_of(at, along=along)]


def surface_feature(apply):
    """
    Turns `apply(part, frame, *args, **options) -> new part` into a feature usable both as
    `name(at, *args, part=None, along=None, **options)` and as a CadQuery selection method
    `part.faces(...).name(*args, along=None, **options)`.
    """
    @functools.wraps(apply)
    def feature(at, *args, part=None, along=None, **options) -> cq.Workplane:
        if part is None:
            if not isinstance(at, cq.Workplane):
                raise ValueError(f"{apply.__name__}: pass part=... with a bare face, Port, Plane or Location "
                                 "(or select the face on the part: part.faces(...))")
            part = cq.Workplane(obj=at.findSolid())
        result = to_workplane(part)
        for frame in _places(at, along):
            result = to_workplane(apply(result, frame, *args, **options))
        return result

    def method(self, *args, along=None, **options) -> cq.Workplane:
        return feature(self, *args, along=along, **options)

    method.__doc__ = apply.__doc__
    setattr(cq.Workplane, apply.__name__, method)
    return feature


@surface_feature
def add_component(part, frame, component, port: str | None = None, invert: bool = False):
    """
    Puts `component` (any Component) on the place: its port `port` (default: its first port) lands on the place's
    frame, normals opposed if `invert`; the result is fused with the part. The component itself is not moved.
    """
    from .ports import FLIP
    component.build()                              # registers its ports
    name = port or next(iter(component._ports))
    placement = frame * (FLIP if invert else cq.Location()) * component.local_port(name).loc.inverse
    return part.union(cq.Workplane(obj=component.build().val().moved(placement)))
