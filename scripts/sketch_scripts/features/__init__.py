"""
features — Parametric 3D mechanical components and features.
"""

from .mounts import BearingHousing, ScrewBoss
from .plates import MountingPlate
from .flexures import SpringFinger, add_spring_finger
from .locating import LocatingPin, DropInSocket, SpringFingers
from .slides import add_clamp_slot, add_captive_nut_hole, ClampBar
from .scales import add_linear_scale
from .print_edges import chamfer_plate_edge

__all__ = [
    "BearingHousing",
    "ScrewBoss",
    "MountingPlate",
    "LocatingPin",
    "DropInSocket",
    "SpringFingers",
    "SpringFinger",
    "add_spring_finger",
    "add_clamp_slot",
    "add_captive_nut_hole",
    "ClampBar",
    "add_linear_scale",
    "chamfer_plate_edge",
]
