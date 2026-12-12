from cq_server.ui import ui, show_object
import cadquery as cq
from cadquery import exporters

import os, sys
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.abspath(os.path.join(current_dir, '..'))
sys.path.append(parent_dir)
from lib.show import show_assembly
from lib.solid import *
from lib.hollow import *
from lib.parts import *
from lib.helper import *

drone_width = 500
# drone_height = 200
# base_part_height = 25
error_margin = 0
stand_part_width = 60
stand_part_height = 200
# base_part_width = 7
stand_part_thickness = 20
ball_bearing_radius = 13.5
ball_bearing_thickness = 2
ball_bearing_cylinder_height = 5
wing_length = 100
wing_width = 30
wing_pillar_height = 100
wing_pillar_thickness = 5
base_wing_width = 60

stand_base_center_pillar_height = 50
stand_base_center_pillar_width = 45
stand_base_center_pillar_thickness = 20


pillar_topmost_point = cq.Vector(0, 0, stand_part_height/2)
stand_base_center_pillar_topmost_point = cq.Vector(0, 0, stand_base_center_pillar_height/2)
stand_base_point = cq.Vector(0, 0, -stand_part_height/2)
pillar_ball_bearing_origin = pillar_topmost_point - cq.Vector(0, 0, ball_bearing_radius + ball_bearing_thickness + 0.5 * ball_bearing_radius)
stand_base_center_pillar_ball_bearing_origin = stand_base_center_pillar_topmost_point - cq.Vector(0, 0, ball_bearing_radius + ball_bearing_thickness + 0.5 * ball_bearing_radius)

y_ball_bearing_cylinder = create_hollow_cylinder_with_two_open_faces(ball_bearing_radius, ball_bearing_cylinder_height, ball_bearing_thickness, "XZ")
ball_bearing_cylinder = create_hollow_cylinder_with_two_open_faces(ball_bearing_radius, ball_bearing_cylinder_height, ball_bearing_thickness, "YZ")

stand_base = create_solid_box(drone_width + error_margin, stand_part_thickness, stand_part_width, workplane="XZ")
# stand_base = stand_base.faces(">Y").workplane().circle(ball_bearing_radius + ball_bearing_thickness/2).cutThruAll()
stand_base_center_pillar_1 = create_solid_box(stand_base_center_pillar_height, stand_base_center_pillar_width, stand_base_center_pillar_thickness, workplane="ZY")
stand_base_center_pillar_1 = stand_base_center_pillar_1.faces(">X").workplane(origin=stand_base_center_pillar_ball_bearing_origin).circle(ball_bearing_radius + ball_bearing_thickness/2).cutThruAll()
stand_base_center_pillar_1 = stand_base_center_pillar_1.rotateAboutCenter(cq.Vector(0, 0, 1), 90).translate(cq.Vector(0, (stand_part_width - stand_base_center_pillar_thickness)/2, (stand_base_center_pillar_height + stand_part_thickness)/2))

stand_base_center_pillar_2 = create_solid_box(stand_base_center_pillar_height, stand_base_center_pillar_width, stand_base_center_pillar_thickness, workplane="ZY")
stand_base_center_pillar_2 = stand_base_center_pillar_2.faces(">X").workplane(origin=stand_base_center_pillar_ball_bearing_origin).circle(ball_bearing_radius + ball_bearing_thickness/2).cutThruAll()
stand_base_center_pillar_2 = stand_base_center_pillar_2.rotateAboutCenter(cq.Vector(0, 0, 1), 90).translate(cq.Vector(0, -(stand_part_width - stand_base_center_pillar_thickness)/2, (stand_base_center_pillar_height + stand_part_thickness)/2))


pillar_parts = create_solid_box(stand_part_height, stand_part_width, stand_part_thickness, workplane="ZY")
pillar_parts = pillar_parts.faces(">X").workplane(origin=pillar_ball_bearing_origin).circle(ball_bearing_radius + ball_bearing_thickness/2).cutThruAll()
# pillar_parts = pillar_parts.faces(">X").workplane(origin=stand_base_point + cq.Vector(0, 0, base_part_height/2)).rect(base_part_width, base_part_height + 2).cutThruAll()

# stand_base = cq.Assembly().add(stand_base, name="base").add(y_ball_bearing_cylinder).toCompound()
stand_pillar = cq.Assembly()
stand_pillar.add(pillar_parts, name="main_pillar")
stand_pillar.add(ball_bearing_cylinder, loc=cq.Location(pillar_ball_bearing_origin), name="ball_bearing", color="blue")
stand_pillar = stand_pillar.toCompound()

stand_pillar1 = stand_pillar.translate(cq.Vector((drone_width + error_margin + stand_part_thickness)/2, 0, (stand_part_height - stand_part_thickness)/2))
stand_pillar2 = stand_pillar.translate(cq.Vector(-(drone_width + error_margin + stand_part_thickness)/2, 0, (stand_part_height - stand_part_thickness)/2))

wing = create_solid_box(wing_width, stand_part_thickness, wing_length, workplane="XZ")
wing_pillar1 = create_solid_box(wing_width, wing_pillar_thickness, wing_pillar_height, origin=(0, (wing_length + (stand_part_width - wing_pillar_thickness)/2), (wing_pillar_height + stand_part_thickness)/2))
wing_pillar2 = create_solid_box(wing_width, wing_pillar_thickness, wing_pillar_height, origin=(0, -(wing_length + (stand_part_width - wing_pillar_thickness)/2), (wing_pillar_height + stand_part_thickness)/2))
wing1 = wing.translate(cq.Vector(0, (stand_part_width + wing_length)/2, 0))
wing2 = wing.translate(cq.Vector(0, -(stand_part_width + wing_length)/2, 0))

y_assembled = cq.Assembly()
y_assembled.add(stand_base, color="yellow", name="y_base")
y_assembled.add(stand_pillar1, color="red", name="pillar_1")
y_assembled.add(stand_pillar2, color="green", name="pillar_2")
y_assembled.add(stand_base_center_pillar_1, color="red", name="stand_base_center_pillar_1")
y_assembled.add(stand_base_center_pillar_2, color="red", name="stand_base_center_pillar_2")
# y_assembled.add(wing1, color="orange", name="wing1")
# y_assembled.add(wing2, color="orange", name="wing2")
# y_assembled.add(wing_pillar1, color="brown", name="wing_pillar1")
# y_assembled.add(wing_pillar2, color="brown", name="wing_pillar2")

fused_stand = cq.Workplane().add(y_assembled.toCompound().Solids()).combine()

seam_edges = find_junction_edges(fused_stand, stand_base, stand_pillar1)
fused_stand = seam_edges.fillet(20.0)
seam_edges = find_junction_edges(fused_stand, stand_base, stand_pillar2)
fused_stand = seam_edges.fillet(20.0)
seam_edges = find_junction_edges(fused_stand, stand_base, stand_base_center_pillar_1)
fused_stand = seam_edges.fillet(7.0)
seam_edges = find_junction_edges(fused_stand, stand_base, stand_base_center_pillar_2)
fused_stand = seam_edges.fillet(7.0)
# stand = stand.edges("|Y").fillet(2)
# y_assembled.add(y_ball_bearing_cylinder, color="blue", name="ball")
fused_stand_2 = duplicate(fused_stand).rotateAboutCenter(cq.Vector(0, 0, 1), 90).translate(cq.Vector(0, 0, 100))

# show_assembly(y_assembled)
# show_assembly(y_assembled)
# show_object(stand_base_center_pillar_1)
show_object(fused_stand, fused_stand_2)
# y_assembled.export("printable_stl_files/single_axis_testing_stand.stl", "STL")
# exporters.export(stand_pillar1, "printable_stl_files/stand_pillar.stl")


