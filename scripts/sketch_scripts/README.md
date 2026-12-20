# Sketch-First CAD-as-Code Framework

A modular, scalable, and crash-proof CAD library built with **CadQuery 2.0 Sketch API**. Designed to build complex mechanical assemblies with "the speed of thought" through clean, reusable building blocks.

**The full explanation of everything here, with the mathematics, is [`cadquery_library_guide.md`](cadquery_library_guide.md).**
This README is the short map. Update the guide with every new feature.

---

## 🏗️ Architecture Overview

```text
sketch_scripts/
│
├── component_framework/                        # Engine & fundamental primitives
│   ├── base.py                  # Component ABC: cached local build, local ports, one `location`, world(), export
│   ├── ports.py                 # Port (immutable frame stored as cq.Location), attach() / mating
│   ├── booleans.py              # to_shape(), fuse_all(), place_on(), find_junction_edges(), duplicate()
│   ├── assembly.py              # assemble() / export_assembly(): placed components as one cq.Assembly, multi-part STEP
│   ├── surface_features.py      # @surface_feature: a feature added at any place (face, selection, port, plane...)
│   ├── printing.py              # print_position(), unsupported_faces(): files that open ready to print, overhang check
│   ├── motion.py                # Slide, sweep_collisions(), export_motion_gif(), show_motion(): parts that move
│   └── display.py               # Crash-proof show() for cq-server & OCP
│
├── sketches/                    # Reusable 2D geometric sketches
│   ├── profiles.py              # rounded_rect, slotted_hole, u_channel, etc.
│   └── patterns.py              # hex_grid_pattern, bolt_circle_pattern, etc.
│
├── hardware/                    # Standard hardware tables & project parts
│   ├── standards.py             # ISO Metric fasteners (M2-M6), Bearings (608, 624, etc.)
│   ├── machines.py              # Reference models of workshop machines with ports at their datums (PhotonMono4Ultra)
│   └── parts.py                 # Gimbal and stand parts (ConnectorSpec, InnerGimbalConnector, GimbalQuarterCurve, ...)
│
├── features/                    # Parametric 3D mechanical components
│   ├── mounts.py                # BearingHousing, ScrewBoss
│   ├── plates.py                # MountingPlate
│   ├── locating.py              # LocatingPin (round / diamond), DropInSocket (an instrument drops in, self-centring)
│   ├── flexures.py              # SpringFinger + add_spring_finger: a spring cut into any surface
│   ├── slides.py                # add_clamp_slot, add_captive_nut_hole, ClampBar: a clamped slide
│   └── scales.py                # add_linear_scale: an engraved scale on any flat face
│
├── operations/slots.py          # add_rectangular_slot (a surface feature); create_rectangular_slot (older: by selector, returns planes)
├── cad_mathematics/                     # transform_vector() (Euler rotation helper)
├── debug_printing/debug_print.py         # d_print() keyed debug output
│
├── projects/                    # Full assemblies & product designs
│   ├── drone_gimbal.py          # Parametric drone gimbal test stand
│   ├── gimbal_parts.py          # Gimbal / tether parts and exports
│   └── propeller_dynamometer.py             # Propeller dynamometer (frame, boom, flexure head, guard)
│
│   (Projects in their own folders also build on this library, e.g. cadquery/pcb_exposure_fixtures: stopper, drill
│    template and microscope holder on the PhotonMono4Ultra model.)
│
├── tests/test_core.py           # Port / mate / rebuild / feature checks: python3 tests/test_core.py
│
├── component_framework_bugs_and_fixes.md  # Review of the port engine and the fixes applied
│
└── cadquery_library_guide.md     # The complete guide: every module explained, with derivations and exercises
```

---

## ⚡ Quick Start: Creating a New Part in 30 Seconds

```python
import cadquery as cq
from component_framework import show, fuse_all, find_junction_edges
from sketches import rounded_rect, bolt_circle_pattern
from features import BearingHousing

# 1. Draw 2D cross-section sketch (2D fillets NEVER fail)
sketch = (
    rounded_rect(length=120.0, width=60.0, radius=8.0)
    .face(bolt_circle_pattern(radius=20.0, count=4, hole_dia=3.4), mode="s")
)

# 2. Extrude to 3D
base = cq.Workplane("XY").placeSketch(sketch).extrude(6.0)

# 3. Add parametric hardware features
bearing_mount = BearingHousing(bearing="608", wall_thickness=3.0).build()
bearing_mount = bearing_mount.translate((0, 0, 6.0))

# 4. Fuse & fillet seam transitions smoothly
final_part = fuse_all(base, bearing_mount)
final_part = find_junction_edges(final_part, base, bearing_mount).fillet(2.0)

# 5. Render in cq-server
show(final_part)
```

---

## 🎯 Core Principles & Rules

1. **2D Sketches First**: Define 80% of geometry in 2D (`cq.Sketch`) and apply 2D fillets before extruding. This eliminates 3D OpenCASCADE boolean/fillet crashes.
2. **Universal Fusion**: Use `fuse_all(part_a, part_b, ...)` to convert any collection of parts into a single watertight solid.
3. **Automated Seam Filleting**: Use `find_junction_edges(fused_model, part_a, part_b).fillet(r)` to smooth transitions where components meet.
4. **Standard Hardware Specs**: Never hardcode bearing/screw hole sizes. Use `get_fastener("M3")` or `get_bearing("608")` to guarantee correct fit and 3D printing clearances.
5. **Universal Preview**: Always use `show(part1, part2, ...)` — it handles Workplanes, Compounds, Solids, and Assemblies without tessellation crashes.
6. **Ports are local, placement is one Location**: register ports with `add_port()` inside `_build()`, in the part's own
   coordinates. `part.mate(my_port, to=other, to_port=...)` only sets `part.location`; nothing is moved in place, so mates
   can be repeated and rebuilds keep solid and ports together. `part.world()` / `part.port(name)` give placed geometry
   and frames; `part.build()` / `part.local_port(name)` give local ones. Inside a parent's `_build`, mate children to
   `self.local_port(...)`. `invert=True` mates face to face (normals opposed, in-plane x direction kept).
7. **Call `self.build()`, never `self._build()`**, from `__init__`.
8. **Features go wherever you point**: select a face and call the feature, or pass any place. Nothing else is needed;
   options have defaults.
   ```python
   part = part.faces(">Z").add_spring_finger()                # select, then call
   part = add_spring_finger(part.faces(">Z"), reach=0.4)      # as a function (the part is found from the selection)
   part = add_spring_finger(port_or_face_or_plane, part=part) # any place: Face, Port, Plane, Location
   part = part.faces(">X or <X").add_spring_finger()          # several faces: one at each
   part = part.faces(">Z").add_component(LocatingPin(4, 3))   # any component, onto a face
   ```
   A new feature (groove, pattern, boss, text ...) is one function `name(part, frame, **options)` decorated with
   `@surface_feature` (component_framework/surface_features.py); it then works in all the forms above. `frame_of()`
   turns any place into a frame: origin on the surface, normal out of the part, x along `along` or the longest edge.
9. **Plug and play on machines**: model a machine once in `hardware/machines.py` with ports at its own datums (locating
   holes, screws, mounts). A fixture attaches by port name (`pin.mate("base", to=printer, to_port="seat_hole_round")`),
   so changing a measured number moves every fixture with it.
10. **Shared dimensions are one parameter object** (a frozen `@dataclass` such as `ConnectorSpec` or
   `PhotonMono4UltraSpec`), passed to every part that uses them, never copied as loose numbers.
11. **Avoid coincident faces in booleans**: never cut or fuse a surface that lies exactly on another one (for example a
    plate opening with the same radius as a socket's bore). OpenCASCADE then splits the solid or returns an invalid one;
    make one of them end inside the other instead, and check `part.build().val().isValid()`.
12. **Show how parts go together**: `assemble(*components)` gives one `cq.Assembly` (`.save("x.step")` for a
    multi-part STEP file).
13. **Files open ready to print**: `part.export("x.stl", face_down=(0, 1, 0))` writes the part turned so that local
    direction points at the build plate, lying on z = 0. `part.print_problems(face_down)` lists every flat face wider
    than 3 mm that would print over nothing in that position (`component_framework/printing.py`); put it in the
    part's checks. It counts only edges that rest on material printed earlier, so a strip hanging between two ends
    (a long slot through a wall lying flat) is caught as a bridge.
14. **Moving parts are a `Slide`**: `Slide(part, direction, travel, riders)` (`component_framework/motion.py`) holds
    the one free value of a slide joint; `slide.set(v)` places the part and everything riding on it. Check the whole
    travel with `sweep_collisions(slide, {name: obstacle})`, write a moving picture with `export_motion_gif`, and play it
    in OCP CAD Viewer with `show_motion` (browser: `python3 -m ocp_vscode`, then http://localhost:3939/viewer).
    Clamped slides use `add_clamp_slot` (the wall), `add_captive_nut_hole` (the carriage) and `ClampBar` (a printed
    long washer) from `features/slides.py`.

Run the checks after touching `component_framework/`: `python3 tests/test_core.py` (from `sketch_scripts/`).

---

## 🖥️ Browser Preview

To start the live interactive viewer:
```bash
cq-server run sketch_scripts/projects/drone_gimbal.py
```
Open [http://localhost:5000](http://localhost:5000) in your browser.
