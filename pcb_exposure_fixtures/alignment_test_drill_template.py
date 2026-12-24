"""Drill template for the alignment test piece: the two standard measuring holes and the third (test) hole, drilled
through one plate so their spacing is the template's. Used exactly like measuring_hole_drill_template: lips against
the two edges that will touch the stopper, clamp onto scrap wood, drill 2.8 mm through all three guides on the drill
stand, take the template off, ream to 3 mm, deburr.

The third hole (ALIGNMENT_TEST_HOLE) gets a copper ring in the test artwork (kicad/pcb_fabrication_automation/
alignment_test_piece). After measuring the two measuring holes and exposing the artwork aligned, the ring's centre
against the third hole's centre is the registration error there: exposure alignment plus this template's drilling error.

Built with the CadQuery library (component_framework); every number is in fixture_settings.py.
Print position: top face down (lips upwards).  Run:  python3 alignment_test_drill_template.py
"""
import os

from fixture_settings import *  # noqa: F401,F403  (every number; also puts the library on the path)
from measuring_hole_drill_template import MeasuringHoleDrillTemplate

HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    template = MeasuringHoleDrillTemplate(holes=(MEASURING_HOLE_1, MEASURING_HOLE_2, ALIGNMENT_TEST_HOLE),
                                          name="alignmentTestDrillTemplate")
    if not template.build().val().isValid():
        raise SystemExit("alignment test drill template: the solid is not valid")
    problems = template.print_problems(TEMPLATE_FACE_DOWN, MAX_UNSUPPORTED_WIDTH)
    if problems:
        raise SystemExit("alignment test drill template: " + "; ".join(problems))
    blank_length, blank_width = ALIGNMENT_TEST_BLANK
    if template.length > blank_length + LIP_THICKNESS or template.width > blank_width:
        raise SystemExit(f"alignment test drill template: {template.length:.1f} x {template.width:.1f} mm overhangs the "
                         f"{blank_length:g} x {blank_width:g} mm blank")
    template.export(os.path.join(HERE, "alignment_test_drill_template.stl"), face_down=TEMPLATE_FACE_DOWN)  # print position
    box = template.bounding_box()
    print(f"alignment_test_drill_template.stl: {box.xlen:.1f} x {box.ylen:.1f} x {box.zlen:.1f} mm; guides "
          f"{DRILL_GUIDE_DIAMETER} mm at {MEASURING_HOLE_1}, {MEASURING_HOLE_2} and {ALIGNMENT_TEST_HOLE} from the lips")
