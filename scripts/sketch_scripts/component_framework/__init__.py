"""
component_framework — Foundation module for sketch-based CAD-as-Code.
"""

from .base import Component
from .ports import Port, attach, frame_of
from .display import show
from .assembly import assemble, export_assembly, export_assembly_description
from .surface_features import surface_feature, add_component
from .printing import print_position, unsupported_faces
from .motion import Slide, sweep_collisions, export_motion_gif, show_motion
from .booleans import (
    to_shape,
    to_workplane,
    duplicate,
    fuse_all,
    place_on,
    find_junction_edges,
    CustomSelector,
)

__all__ = [
    "Component",
    "Port",
    "attach",
    "frame_of",
    "show",
    "assemble",
    "surface_feature",
    "add_component",
    "print_position",
    "unsupported_faces",
    "Slide",
    "sweep_collisions",
    "export_motion_gif",
    "show_motion",
    "export_assembly",
    "to_shape",
    "to_workplane",
    "duplicate",
    "fuse_all",
    "place_on",
    "find_junction_edges",
    "CustomSelector",
]
