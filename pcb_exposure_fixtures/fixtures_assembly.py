"""Every PCB exposure fixture in place on the printer: runs every part's checks, then writes one STEP file of the whole
set (fixtures_assembly.step: the printer reference, the stopper, the microscope holder and its adapter, and the
microscope in both sockets) and a picture (fixtures_assembly.png). It also runs the sliding holder's and sliding
template's checks over their whole travel. Nothing here is printed; it shows how the parts go
together and proves they fit.  Run:  python3 fixtures_assembly.py
"""
import os

import cadquery as cq

from fixture_settings import *  # noqa: F401,F403
from component_framework import assemble
from exposure_corner_stop import checks as stop_checks
from microscope_arm_holder import HERE, build_all, checks as holder_checks, microscope_envelope


class Placed:
    """A plain solid in the printer's frame, so it can go into the assembly next to the components."""

    def __init__(self, solid, name):
        self.solid, self.name, self.location = solid, name, cq.Location()

    def build(self):
        return self.solid


if __name__ == "__main__":
    printer, stop, holder, adapter = build_all()
    problems = stop_checks(printer, stop) + holder_checks(printer, stop, holder, adapter)
    from sliding_microscope_holder import build_sliding, checks as sliding_checks     # the whole travel, both ends
    from sliding_drill_template import build_template, checks as template_checks
    sliding, template = build_sliding(), build_template()
    problems += sliding_checks(*sliding) + template_checks(*template)
    low, high = (h + MEASURING_HOLE_1[0] for h in sliding[3].hole_2_range())      # blanks the holder can measure
    if not (TEMPLATE_SHORTEST_BOARD <= low and high <= TEMPLATE_LONGEST_BOARD):
        problems.append(f"the sliding template ({TEMPLATE_SHORTEST_BOARD:g} to {TEMPLATE_LONGEST_BOARD:g} mm) must "
                        f"cover every blank the sliding holder can measure ({low:.1f} to {high:.1f} mm)")
    if problems:
        raise SystemExit("fixtures: " + "; ".join(problems))
    scopes = [Placed(microscope_envelope(holder, t), f"microscope_socket_{n}") for n, t in enumerate(holder.targets, 1)]
    parts = [printer, stop, holder, adapter, *scopes]
    step = os.path.join(HERE, "fixtures_assembly.step")
    assembly = assemble(*parts, name="pcb_exposure_fixtures",
                        colours={"photonMono4Ultra": "gray", "exposureCornerStop": "lightsteelblue",
                                 "microscopeArmHolder": "orange", "microscopeArmAdapter": "gold",
                                 "microscope_socket_1": "black", "microscope_socket_2": "black"})
    assembly.save(step)
    svg = os.path.join(HERE, "fixtures_assembly.svg")
    cq.exporters.export(assembly.toCompound(), svg, opt={"projectionDir": (1.2, -1.0, 0.8), "width": 1000,
                                                         "height": 700, "showHidden": False, "strokeWidth": 0.25})
    png = svg[:-4] + ".png"
    try:                                               # a PNG if cairosvg is installed, else the SVG stays
        import cairosvg
        cairosvg.svg2png(url=svg, write_to=png, background_color="white")
        os.remove(svg)
    except ImportError:
        pass
    print(f"all checks passed; {step}; {png if os.path.exists(png) else svg}")
