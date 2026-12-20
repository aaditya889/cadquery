"""
component_framework/motion.py — Parts that move: a joint with one free direction, checked over its whole travel, and
shown moving.

A rigid part has six ways to move (three shifts, three turns). A joint removes some of them; a slide leaves one, a
shift along one direction, between two limits. Here a joint is not solved: its one free value (how far along the slide)
is set directly, and every part riding on it is placed again from where it was. That is all a CAD program does when you
drag a slider: it re-solves the placements for the new value.

    slide = Slide(carriage, direction=(1, 0, 0), travel=(0, 55), riders=(bolts, clamp_bar))
    slide.set(20)                                  # the carriage and its riders 20 mm along
    problems = sweep_collisions(slide, obstacles=[frame.world(), knob], step=1.0)
    export_motion_gif("slide.gif", fixed=[frame], slides=[slide])        # a picture that moves, no viewer needed
    show_motion(fixed=[frame], slides=[slide])                           # OCP CAD Viewer, plays back and forth
"""

from __future__ import annotations
import os
import tempfile
from dataclasses import dataclass, field
import cadquery as cq

from .booleans import to_workplane


@dataclass
class Slide:
    """
    A slide joint: `part` (a Component) and its `riders` (Components, or plain solids in world coordinates such as a
    microscope's outline) move together along `direction` (world), from `travel[0]` to `travel[1]` measured from where
    they are placed when the Slide is made.
    """
    part: object
    direction: tuple
    travel: tuple
    riders: tuple = ()
    name: str = "slide"
    _bases: list = field(default_factory=list, repr=False)
    _solids: list = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        d = cq.Vector(*self.direction)
        self.unit = d.normalized()
        self.movers = [self.part, *self.riders]
        self._bases = [m.location if hasattr(m, "location") else None for m in self.movers]
        self.value = 0.0

    def offset(self, value: float) -> cq.Location:
        return cq.Location(self.unit * value)

    def set(self, value: float) -> "Slide":
        """Places the part and its riders `value` along the slide (from where they started)."""
        lo, hi = self.travel
        if not lo - 1e-9 <= value <= hi + 1e-9:
            raise ValueError(f"{self.name}: {value} is outside its travel {self.travel}")
        for mover, base in zip(self.movers, self._bases):
            if base is not None:
                mover.location = self.offset(value) * base
        self.value = value
        return self

    def solids_at(self, value: float) -> list:
        """Every moving solid, in world coordinates, at `value` (nothing is moved)."""
        if not self._solids:                               # world solids where the slide was made
            self._solids = [(m.world() if hasattr(m, "world") else to_workplane(m)).val().moved(
                self.offset(-self.value)) for m in self.movers]
        return [s.moved(self.offset(value)) for s in self._solids]

    def values(self, step: float) -> list:
        lo, hi = self.travel
        count = max(1, int(round((hi - lo) / step)))
        return [lo + (hi - lo) * i / count for i in range(count + 1)]


def _boxes_overlap(a: cq.BoundBox, b: cq.BoundBox) -> bool:
    return (a.xmin <= b.xmax and b.xmin <= a.xmax and a.ymin <= b.ymax and b.ymin <= a.ymax
            and a.zmin <= b.zmax and b.zmin <= a.zmax)


def sweep_collisions(slide: Slide, obstacles: dict, step: float = 1.0, tolerance: float = 0.01,
                     clearance: float = 0.0) -> list[str]:
    """
    Moves the slide through its whole travel in steps of `step` mm (both ends included) and tests every moving solid
    against every obstacle ({name: solid or Component, in world coordinates}). With `clearance` 0 a hit is an overlap
    (more than `tolerance` mm³: faces that only touch pass, as a clamp face should); with `clearance` > 0 a hit is
    anything closer than that (a sliding part that touches would rub or bind). Returns one line per obstacle that is
    hit, with the travel ranges where it is hit; [] if none. A step smaller than the thinnest part involved cannot
    jump over a collision.
    """
    named = {name: (o.world() if hasattr(o, "world") else to_workplane(o)).val() for name, o in obstacles.items()}
    boxes = {name: shape.BoundingBox() for name, shape in named.items()}
    for box in boxes.values():
        box.add(cq.Vector(box.xmin - clearance, box.ymin - clearance, box.zmin - clearance))
        box.add(cq.Vector(box.xmax + clearance, box.ymax + clearance, box.zmax + clearance))
    hits: dict = {}
    for value in slide.values(step):
        for index, solid in enumerate(slide.solids_at(value)):
            box = solid.BoundingBox()
            for name, shape in named.items():
                if not _boxes_overlap(box, boxes[name]):
                    continue
                hit = (solid.distance(shape) < clearance if clearance > 0
                       else solid.intersect(shape).Volume() > tolerance)
                if hit:
                    hits.setdefault((index, name), []).append(value)
    movers = [getattr(m, "name", "") or f"rider {i}" for i, m in enumerate(slide.movers)]
    lines = []
    for (i, name), values in hits.items():
        ranges, start = [], values[0]                    # contiguous runs of sampled positions
        for before, after in zip(values, values[1:] + [None]):
            if after is None or after - before > step * 1.5:
                ranges.append(f"{start:.1f}" if start == before else f"{start:.1f} to {before:.1f}")
                start = after
        verb = f"comes within {clearance:g} mm of" if clearance > 0 else "hits"
        lines.append(f"{slide.name}: {movers[i]} {verb} {name} at {', '.join(ranges)} mm along its travel")
    return lines


def export_motion_gif(path: str, fixed: list, slides: list, frames: int = 24, seconds: float = 3.0,
                      projection=(1.2, -1.0, 0.8), size=(900, 600)) -> str:
    """
    A moving picture of the slides going from one end of their travel to the other and back (line drawing, the same
    view as the assembly pictures). Needs cairosvg and Pillow. Returns the path.
    """
    import cairosvg
    from PIL import Image

    fixed_solids = [(c.world() if hasattr(c, "world") else to_workplane(c)).val() for c in fixed]
    starts = [s.value for s in slides]
    half = [i / (frames // 2) for i in range(frames // 2 + 1)]
    fractions = half + half[-2:0:-1]                       # there and back
    images = []
    with tempfile.TemporaryDirectory() as folder:
        for n, fraction in enumerate(fractions):
            moving = []
            for s in slides:
                lo, hi = s.travel
                moving += s.solids_at(lo + (hi - lo) * fraction)
            svg = os.path.join(folder, f"{n}.svg")
            cq.exporters.export(cq.Compound.makeCompound(fixed_solids + moving), svg,
                                opt={"projectionDir": projection, "width": size[0], "height": size[1],
                                     "showHidden": False, "strokeWidth": 0.25})
            png = svg[:-4] + ".png"
            cairosvg.svg2png(url=svg, write_to=png, background_color="white")
            images.append(Image.open(png).convert("P", palette=Image.ADAPTIVE))
        folder_out = os.path.dirname(path)
        if folder_out:
            os.makedirs(folder_out, exist_ok=True)
        images[0].save(path, save_all=True, append_images=images[1:], loop=0,
                       duration=int(1000 * seconds / len(images)))
    for s, value in zip(slides, starts):
        s.set(value)
    return path


class _Shown:
    """A plain solid as an assembly member (no ports, no rebuilding)."""

    def __init__(self, solid, name):
        self.solid, self.name, self.location = solid, name, cq.Location()

    def build(self):
        return cq.Workplane(obj=self.solid)


def show_motion(fixed: list, slides: list, seconds: float = 4.0, colours: dict | None = None, port: int | None = None):
    """
    Shows the parts in OCP CAD Viewer and plays every slide from one end of its travel to the other and back; the
    viewer's animation slider then moves them by hand. The viewer must be open: the VS Code extension, or the
    standalone one (python3 -m ocp_vscode, then http://localhost:3939 in a browser).
    """
    from ocp_vscode import show, Animation, set_port
    from .assembly import assemble

    if port is not None:
        set_port(port)
    starts = [s.value for s in slides]
    for s in slides:
        s.set(s.travel[0])
    moving = []                                              # (slide, a component-like object for each mover)
    for s in slides:
        for n, mover in enumerate(s.movers):
            if hasattr(mover, "build"):
                moving.append((s, mover))
            else:                                            # a plain solid riding along: shown at the start
                moving.append((s, _Shown(s.solids_at(s.travel[0])[n], f"{s.name.replace(' ', '_')}_rider_{n}")))
    show(assemble(*fixed, *(m for _, m in moving), name="motion", colours=colours))
    animation = Animation()
    times = [0.0, seconds / 2, seconds]
    for s, mover in moving:                                  # one track on the part's own node in the tree
        lo, hi = s.travel
        values = [list((s.unit * v).toTuple()) for v in (0.0, hi - lo, 0.0)]   # offsets from where it is shown
        animation.add_track(f"/motion/{mover.name}", "t", times, values)
    animation.animate(speed=1)
    for s, value in zip(slides, starts):
        s.set(value)
    return animation
