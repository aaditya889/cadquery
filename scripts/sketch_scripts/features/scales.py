"""
features/scales.py — An engraved scale: lines and numbers cut into a face, read against an index on a moving part.

    rail = add_linear_scale(rail_top_frame, part=rail, start=55, stop=106, unit=-1.0)

Frame convention: the frame's origin is where the value 0 would be, on the face, at the edge the lines start from;
the frame's x runs along the scale, its y across the face (the lines grow towards +y), its z out of the part. Value v
sits at x = v * unit (mm per unit; negative to count the other way).
"""

from __future__ import annotations
import cadquery as cq

from component_framework.surface_features import surface_feature


@surface_feature
def add_linear_scale(part, frame, start: float, stop: float, step: float = 1.0, unit: float = 1.0,
                     mid_every: int = 5, long_every: int = 10, short: float = 1.5, mid: float = 2.5, long: float = 3.5,
                     line_width: float = 0.4, depth: float = 0.4, text_height: float = 1.8, label_gap: float = 0.35):
    """
    Lines every `step` from `start` to `stop`, `mid` long every `mid_every` steps and `long` long (with the value
    beside it, beyond the line's end) every `long_every` steps; the rest `short` long. All cut `depth` into the face.
    Defaults suit resin prints read by eye: 0.4 mm lines and 1.8 mm digits.
    """
    cutter = None
    count = round((stop - start) / step)
    for i in range(count + 1):
        value = start + i * step
        k = round(value / step)
        length = long if k % long_every == 0 else mid if k % mid_every == 0 else short
        line = cq.Workplane("XY").box(line_width, length, depth, centered=(True, False, False)).translate(
            (value * unit, 0, -depth))
        cutter = line if cutter is None else cutter.union(line)
        if k % long_every == 0:
            text = (cq.Workplane("XY").text(f"{value:g}", text_height, -depth, halign="center", valign="bottom",
                                            kind="bold")
                    .translate((value * unit, long + label_gap, 0)))
            cutter = cutter.union(text)
    return part.cut(cq.Workplane(obj=cutter.val().moved(frame)))
