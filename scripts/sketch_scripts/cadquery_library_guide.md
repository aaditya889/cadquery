# The CadQuery Library: A Complete Guide

This guide explains everything the library in `cadquery/scripts/sketch_scripts/` does, why it is built the way it is,
and the mathematics behind each piece. It is written so that you can use any part of the library without asking
anyone. `README.md` in the same folder is the short map; this is the long explanation.

**How to read it.** Sections 1 to 3 are the foundation (parts, frames, placing things). Sections 4 to 7 are the tools
you use every day (features, ready-made components, printing, moving parts). Sections 8 to 11 cover the supporting
modules. Section 12 lists what the library cannot do yet. Every section defines its own symbols in a small table,
even when an earlier section already did, so you can start reading anywhere.

**What you will be able to do after reading it:**

1. Build a part as a `Component` with named ports, and place it on another part by naming two ports.
2. Put any feature (a spring, a slot, a nut pocket, a scale, another part) on any flat face with one call.
3. Write a new feature yourself in about ten lines and have it work everywhere.
4. Export a part already turned the way it must print, and prove it has no unsupported overhangs.
5. Model a part that slides, check it for collisions over its whole travel, and watch it move.
6. Understand how a CAD program moves parts under joints, and how this library will grow to do the same.

All commands are run from `cadquery/scripts/sketch_scripts/` unless a section says otherwise.

---

## 1. The idea: parts as code

**Jargon used in this section**

| Term | Meaning |
|---|---|
| CadQuery | A Python library for building 3D solids. It wraps OpenCASCADE, the geometry engine underneath FreeCAD. |
| OpenCASCADE (OCCT) | The engine that computes solids, their unions and cuts, and their faces and edges. |
| Solid | A closed 3D body: what a printer can make. |
| `cq.Workplane` | CadQuery's main object. It holds one or more shapes plus a "current plane" to draw on. Most library functions take and return one. |
| Boolean operation | Combining solids: union (fuse), cut (subtract), intersect (keep only the overlap). |
| Parametric | Every size is a named number. Change the number, rebuild, and the whole part follows. |

A part in this library is a Python class that knows how to build its own solid from its parameters. Nothing is drawn
by hand, so a part can be rebuilt at any size, checked automatically, and reused in another project.

The library follows four rules that everything else rests on:

1. **Every number is a named parameter.** A measured number says when and how it was measured; a chosen number says
   why. A project keeps its numbers in one settings file (for example `pcb_exposure_fixtures/fixture_settings.py`).
2. **A part never moves its own geometry.** It is built once in its own coordinates; where it sits is a separate
   placement (Section 2).
3. **A feature can go anywhere.** Point at a face, a port or a plane and ask for the feature (Section 4).
4. **Every part checks itself.** Each project's build script runs checks (collisions, print overhangs, valid solids)
   and refuses to write a printable file if a check fails.

**The folder map** (the full tree is in `README.md`):

| Folder | What it holds |
|---|---|
| `component_framework/` | The engine: `Component`, ports, placing, features, assemblies, printing, motion. |
| `features/` | Ready-made features and components: springs, sockets, pins, slides, scales, bosses, plates. |
| `hardware/` | Standard parts (fastener and bearing sizes) and models of real machines (the resin printer). |
| `sketches/` | 2D profiles to extrude (rounded rectangles, channels, bolt circles). |
| `operations/` | Older operations kept for existing parts (rectangular slots). |
| `projects/` | Whole designs: the drone gimbal stand, the propeller dynamometer. |
| `tests/test_core.py` | The library's checks: `python3 tests/test_core.py`. |

---

## 2. Frames, ports and placement

This section explains how the library knows where things are. Everything else depends on it.

**Symbols used in this section**

| Symbol | Meaning |
|---|---|
| $\mathbf{p}$ | A point, as a column of coordinates $(x, y, z)$ in millimetres. |
| $R$ | A rotation: a 3 by 3 matrix whose columns are three perpendicular unit directions. |
| $\mathbf{t}$ | A translation: a shift by a vector, in millimetres. |
| $T$ | A rigid transform: a rotation followed by a shift, $T(\mathbf{p}) = R\,\mathbf{p} + \mathbf{t}$. |
| $T_1 T_2$ | Composition: apply $T_2$ first, then $T_1$. |
| $T^{-1}$ | The inverse: the transform that undoes $T$. |
| $L$ | A component's placement (its `location`), a rigid transform. |
| $P$ | A port's frame in its component's own coordinates, a rigid transform. |
| $H$ | The face-to-face flip: a half turn about the port's own x axis. |

### 2.1 What a frame is

A **frame** is a point plus three perpendicular unit directions attached to it: its x direction, its y direction and
its z direction (called the **normal** when the frame sits on a surface, because it points straight out of it). A
frame is exactly the information you need to say "put something here, facing this way, turned like this".

A frame is the same thing as a rigid transform. The transform that carries the world's own frame (origin at
$(0,0,0)$, axes along x, y, z) onto a frame $T$ is

$$
T(\mathbf{p}) = R\,\mathbf{p} + \mathbf{t},
$$

where the columns of $R$ are the frame's x, y and z directions written in world coordinates, and $\mathbf{t}$ is the
frame's origin. Intuition: a point given in the frame's own coordinates (so many millimetres along its x, its y, its
z) is found in the world by walking those distances along the frame's three directions ($R\,\mathbf{p}$) starting
from the frame's origin ($+\,\mathbf{t}$).

**Composition.** If $T_2$ places something inside a frame, and $T_1$ places that frame in the world, the thing ends up
at

$$
T_1\big(T_2(\mathbf{p})\big) = R_1 (R_2\,\mathbf{p} + \mathbf{t}_2) + \mathbf{t}_1 = (R_1 R_2)\,\mathbf{p} + (R_1\,\mathbf{t}_2 + \mathbf{t}_1).
$$

So composing two rigid transforms gives another rigid transform, with rotation $R_1 R_2$ and shift
$R_1\,\mathbf{t}_2 + \mathbf{t}_1$. We write it $T_1 T_2$. Order matters: $T_1 T_2$ means "first $T_2$, then $T_1$".
CadQuery's `cq.Location` stores exactly such a transform, and `a * b` in Python is $T_a T_b$.

**Inverse.** Solving $\mathbf{q} = R\,\mathbf{p} + \mathbf{t}$ for $\mathbf{p}$ gives
$\mathbf{p} = R^{\mathsf{T}}(\mathbf{q} - \mathbf{t})$, because a rotation matrix's inverse is its transpose (its
columns are perpendicular unit vectors, so $R^{\mathsf{T}} R$ is the identity). So $T^{-1}$ has rotation
$R^{\mathsf{T}}$ and shift $-R^{\mathsf{T}}\mathbf{t}$. In Python: `location.inverse`.

### 2.2 Ports

A **port** (`component_framework/ports.py`, class `Port`) is a named frame on a part: "the bottom face's centre", "the
bolt hole's axis", "where the microscope's seat is". A part registers its ports while it builds, in its own
coordinates:

```python
self.add_port("seat", origin=(0, 0, 3.0), normal=(0, 0, 1), x_dir=(1, 0, 0))
```

- `origin`: the frame's point.
- `normal`: its z direction. On a face, point it out of the part.
- `x_dir`: its x direction. Give it whenever the part's rotation about the normal matters (a slot, a bolt pattern).
  Without it, CadQuery picks a fixed default for that normal, which is repeatable but rarely what you mean.

A port is stored as one `cq.Location` and never changes. `port.origin`, `port.normal_vector`, `port.x_dir` and
`port.plane` are computed from it when asked for. (An earlier version stored them separately and converted through
Euler angles, which lost the x direction; see `component_framework_bugs_and_fixes.md`.)

### 2.3 Components and placement

A **component** (`component_framework/base.py`, class `Component`) is a part class. You write `_build()`, which returns
the solid in the part's own coordinates and registers its ports. The library caches the result:

```python
class Washer(Component):
    def __init__(self, outer=7.0, inner=3.4, thickness=0.5, name="washer"):
        super().__init__(name)
        self.outer, self.inner, self.thickness = outer, inner, thickness

    def _build(self):
        self.add_port("bottom", origin=(0, 0, 0), normal=(0, 0, -1), x_dir=(1, 0, 0))
        self.add_port("top", origin=(0, 0, self.thickness), normal=(0, 0, 1), x_dir=(1, 0, 0))
        return cq.Workplane("XY").circle(self.outer / 2).circle(self.inner / 2).extrude(self.thickness)
```

Each component has exactly one **placement**, `location` (a rigid transform $L$). Its solid and its ports are never
moved. When you ask where something is, the library computes it:

| Call | Gives |
|---|---|
| `part.build()` | the solid in its own coordinates (cached; `build(force_rebuild=True)` rebuilds solid and ports together) |
| `part.world()` | the solid placed: every point $\mathbf{p}$ becomes $L(\mathbf{p})$ |
| `part.local_port("seat")` | the port in the part's own coordinates, $P$ |
| `part.port("seat")` | the port placed in the world, $L P$ |
| `part.ports` | all ports, placed |
| `part.translate(v)`, `part.rotate(a, b, angle)` | change $L$ (shift; turn about the world axis through points a and b, in degrees) |

Two rules: call `self.build()` (never `self._build()`) if `__init__` should build eagerly; and inside a parent part's
`_build`, place children relative to the parent's **local** ports (`self.local_port(...)`), so the child is placed in
the parent's own coordinates.

### 2.4 Mating: placing a part by naming two ports

`child.mate("foot", to=base, to_port="top")` places `child` so its port `foot` lands exactly on `base`'s port `top`.

**Derivation.** Let the target frame (the base's port, placed) be $T$, and the child's port in the child's own
coordinates be $P$. After placing the child with $L$, its port sits at $L P$. We want that to equal the target:

$$
L P = T \quad\Longrightarrow\quad L = T P^{-1}.
$$

Multiplying both sides on the right by $P^{-1}$ isolates $L$. Intuition: $P^{-1}$ first moves the child so that its
port sits on the world's origin, axes aligned; then $T$ carries that origin onto the target frame, bringing the port
with it.

**Face to face.** Two parts touching face to face have **opposite** normals: the base's top looks up, the child's
bottom looks down. Without a correction, $L P = T$ would make the child's normal point the same way as the target's,
so the child would sit inside the base. With `invert=True` the library inserts the flip $H$, a half turn about the
port's own x axis, which reverses z (the normal) and y and keeps x:

$$
L = T\,H\,P^{-1}.
$$

Keeping x is deliberate: the two parts stay turned the same way about the shared normal, so a slot that runs along x
on one still runs along x on the other.

Only `child.location` changes. Repeating a mate gives the same result, because $L$ is computed from scratch each time,
never accumulated.

**Worked example** (computed with the library). A peg 4 x 4 x 10 mm has a port `foot` at its bottom centre, $(0,0,-5)$,
normal $-z$, x along $+x$. The target frame is the point $(10, 0, 0)$ on a wall facing $+x$, with x along $+y$. After
`peg.mate("foot", to=target, invert=True)` the library reports the foot at $(10, 0, 0)$ with normal $(-1, 0, 0)$:
opposite the wall's normal, so the peg stands on the wall. The peg's body spans x from 10 to 20 mm, which is out of
the wall, not into it.

### 2.5 Shared dimensions

When several parts share a dimension (a connector's cross-section, a printer's measured sizes), it lives in one frozen
`@dataclass` passed to every part that uses it, for example `ConnectorSpec` in `hardware/parts.py` or
`PhotonMono4UltraSpec` in `hardware/machines.py`. Change it once and every part follows. Never copy such numbers into
a second place.

---

## 3. Turning anything into a place: `frame_of`

Features and mates both need a frame. `frame_of(target)` (`component_framework/ports.py`) turns anything that marks a
place into one, so every feature and every mate accepts all of these:

| You pass | The frame is |
|---|---|
| a `cq.Location` or `cq.Plane` | used exactly as given (the most precise choice) |
| a `Port` | its frame |
| a `Component` and a port name | that port, placed in the world |
| a `cq.Face` | see below |
| a `cq.Workplane` with faces selected, e.g. `part.faces(">Z")` | its first selected face, as a face (features use every selected face; see Section 4) |
| a `cq.Workplane` with no face selected | its current plane |

**Symbols used in this section**

| Symbol | Meaning |
|---|---|
| $\mathbf{n}$ | The face's normal at the chosen point: a unit vector pointing out of the solid. |
| $\mathbf{a}$ | The requested x direction (`along`), any length, not necessarily in the face. |
| $\mathbf{a}_\parallel$ | The part of $\mathbf{a}$ that lies in the face's plane. |
| $\xi, \eta$ | A curved face's own surface coordinates (for a cylinder: angle around it and height along it). |

**A face's frame.**

- **Origin, flat face:** the face's centre of area.
- **Origin, curved face:** the middle of the face's own surface coordinates, $\xi$ and $\eta$ each halfway along their
  ranges. (The centre of area of a curved face is generally not on the face: for a full cylinder it is on the axis,
  inside the hole, where no normal exists. Using it failed with an OpenCASCADE projection error until 18 Dec 2026.)
- **Normal:** out of the solid at that point.
- **x direction:** along `along` if you give one, otherwise along the face's longest straight edge; if the face has no
  straight edge, CadQuery's default for that normal.

**Why `along` is projected.** The direction you pass may point partly out of the face. Only its in-face part can be
an x direction, so the library removes the part along the normal:

$$
\mathbf{a}_\parallel = \mathbf{a} - \mathbf{n}\,(\mathbf{a} \cdot \mathbf{n}).
$$

Derivation: $\mathbf{a} \cdot \mathbf{n}$ is how much of $\mathbf{a}$ points along the unit normal, so
$\mathbf{n}(\mathbf{a}\cdot\mathbf{n})$ is that component as a vector; subtracting it leaves a vector perpendicular to
$\mathbf{n}$ (check: $\mathbf{a}_\parallel \cdot \mathbf{n} = \mathbf{a}\cdot\mathbf{n} - (\mathbf{a}\cdot\mathbf{n})(\mathbf{n}\cdot\mathbf{n}) = 0$,
since $\mathbf{n}\cdot\mathbf{n} = 1$). If $\mathbf{a}$ was exactly along the normal, nothing is left, and the default
x direction is used.

**Which to use.** Selecting a face (`part.faces(">Z")`) is quickest, and right when "the middle of that face" is what
you mean. When the exact point matters (a scale's zero, a bolt's axis), give a `cq.Location` built from your numbers,
or a port. That is what the fixture projects do.

---

## 4. Surface features: anything, anywhere, in one call

A **surface feature** is an operation done at a place on a part: cut a slot, add a spring, engrave a scale. The
library's decorator `@surface_feature` (`component_framework/surface_features.py`) turns one function into a feature
that can be called four ways:

```python
part = part.faces(">Z").add_spring_finger()                   # 1. select a face, call: CadQuery style
part = add_spring_finger(part.faces(">Z"), reach=0.4)         # 2. as a function; the part is found from the selection
part = add_spring_finger(port_or_face_or_plane, part=part)    # 3. any place; say which part
part = part.faces(">X or <X").add_spring_finger()             # 4. several faces selected: one feature on each
```

Every option has a default, so the shortest call works. `along=(1, 0, 0)` in any form sets the feature's x direction
where the place leaves it open (Section 3).

### 4.1 Writing a new feature

A feature is one function that receives the part and a frame and returns the new part. Build the cutter or the added
shape in the **frame's own coordinates**: origin on the surface, z pointing out of the part, so "into the part" is
$-z$. Then move it with `.moved(frame)`:

```python
from component_framework.surface_features import surface_feature

@surface_feature
def add_groove(part, frame, length=20.0, width=2.0, depth=1.0):
    """A groove along the frame's x, centred on the place, `depth` into the part."""
    cutter = cq.Workplane("XY").box(length, width, depth + 0.01, centered=(True, True, False)).translate((0, 0, -depth))
    return part.cut(cq.Workplane(obj=cutter.val().moved(frame)))
```

That is all. The decorator adds the four calling forms and registers `part.faces(...).add_groove()` as a method.
Notice the `+ 0.01`: the cutter pokes 0.01 mm out of the surface, so its top face never lies exactly on the part's face
(Section 10.2 explains why that matters).

### 4.2 The features in the library

| Feature | File | What it does |
|---|---|---|
| `add_spring_finger` | `features/flexures.py` | Cuts a strip free in the surface, fixed at one end, with a pad near its free end that stands out of the surface. Whatever presses on the surface bends it slightly, so the pad holds it without play. Options: `length`, `width`, `thickness`, `gap` (free space behind), `slit` (cut either side), `reach` (how far the pad stands out), `pad_length`, `pad_inset`. Strain: Section 5.3. |
| `add_rectangular_slot` | `operations/slots.py` | A rectangular pocket: `length` along x, `width` across, `depth` in. |
| `add_clamp_slot` | `features/slides.py` | A long slot with round ends for a slide's clamping bolts: round-end centres `length` apart, the bolt's clearance wide, `depth` deep (more than the wall, to cut through). |
| `add_captive_nut_hole` | `features/slides.py` | A bolt's clearance hole `depth` deep, with a hex nut pocket whose near face is `nut_at` deep, reached by a chute running `entry` along the frame's y to the face the nut drops in from. The flats face the chute's walls, so the nut slides in and cannot turn. `allowance` (default 0.3 mm) is added to the nut's size and thickness, because resin prints pockets small. `hole` sets a closer-fitting hole so the bolt, not the loose nut, sets the position. |
| `add_linear_scale` | `features/scales.py` | An engraved ruler. See 4.3. |
| `add_component` | `component_framework/surface_features.py` | Puts any `Component` on the place by one of its ports (default: its first) and fuses it with the part. `invert=True` mates face to face. Example: `part.faces(">Z").add_component(LocatingPin(4, 3))`. |

### 4.3 The engraved scale, in detail

`add_linear_scale(place, part=..., start, stop, step=1.0, unit=1.0, ...)` cuts lines and numbers into a flat face, to be
read against an index on a moving part (the sliding microscope holder's rail is the first use).

**Symbols used in this subsection**

| Symbol | Meaning |
|---|---|
| $v$ | A value on the scale (for the rail: a blank's length in mm). |
| $s$ | `step`: the value between neighbouring lines. |
| $k$ | The line's index, $k = v / s$ rounded. |
| $u$ | `unit`: millimetres of face per unit of value; negative to count the other way. |
| $x_v$ | Where value $v$'s line sits, along the frame's x, in mm from the frame's origin. |

**Where each line goes.** The frame's origin is where the value 0 would be, on the face, at the edge the lines grow
from. Value $v$ sits at

$$
x_v = u\,v .
$$

With $u = 1$ the scale reads in millimetres along the frame's x; with $u = -1$ it counts the other way (the rail uses
this so the numbers read the right way up from the front of the printer while longer boards lie to the left).

**Which lines are long.** Line $k$ is `long` (default 3.5 mm) with its number written beyond its end when
$k$ is a multiple of `long_every` (default 10); `mid` (2.5 mm) when a multiple of `mid_every` (5); otherwise `short`
(1.5 mm). Lines are `line_width` wide (0.4 mm) and `depth` deep (0.4 mm); numbers are `text_height` tall (1.8 mm) in a
bold font. These defaults are sized for resin parts read by eye: 0.4 mm is about 23 of the screen's 0.017 mm pixels, so a
line prints cleanly, and 1.8 mm digits are the smallest that stay legible.

**What to choose for an index.** The scale is read against an edge or a mark on the moving part. On the rail it is
the end face of the carriage's hook; the holder's checks assert that the standard 75 mm blank reads exactly 75 there.
Do the same for any new scale: compute the index's position and assert it.

**Precision.** A printed scale reads to about half a line spacing, so 0.5 mm with 1 mm lines. A vernier (a second,
slightly different scale on the moving part that lets you read a tenth of a line) is possible but only worth it where
nothing finer sets the final position. On the microscope holder the live picture does that, so the scale only gets
the hole into the picture on the first try.

**Placing it by selecting a face.** `part.faces(">Z").add_linear_scale(start=-10, stop=10)` puts value 0 at the face's
centre and the lines along its longest edge. For a scale whose zero must sit at an exact point, pass a
`cq.Location(cq.Plane(origin=..., xDir=..., normal=...))`.

**Limits.**

- Flat faces only. On a curved face it no longer crashes, but the lines are straight cuts at one point of the curve,
  so they do not wrap around it. A dial on a cylinder needs a curved version (Section 12).
- The numbers use CadQuery's text, which needs a system font. Fontconfig may print "Cannot load default config file";
  the text is still made.

---

## 5. Ready-made components

These are `Component`s: they have their own ports and can be mated, or put on a face with `add_component`.

### 5.1 `LocatingPin` (`features/locating.py`)

A short pin that drops into a hole so one part sits in the same place on another every time. Port `base` (where it
joins its part, normal $+z$) and `tip`.

**Why one pin is round and the other a diamond.** Two round pins in two holes **over-constrain** the part: each pin
fixes position in two directions, so together they fix four numbers, while a part lying on a flat surface has only
three freedoms there (shift in x, shift in y, turn about the normal). If the two holes' spacing differs from the two
pins' spacing by more than the clearance, the part will not go on. The fix is to let the second pin hold only one
direction: the turn. A **diamond pin** is cut narrow along the line joining it to the round pin, so it can shift along
that line and touches its hole only across it.

**Symbols used in this subsection**

| Symbol | Meaning |
|---|---|
| $D_\text{h}$ | The hole's diameter. |
| $w$ | The diamond pin's width along the line to the round pin (`diamond_width`). |
| $\Delta$ | The largest spacing error the diamond pin tolerates. |

Along the joining line the pin is $w$ wide in a hole $D_\text{h}$ wide, so it can sit off centre by up to half the difference
either way:

$$
\Delta = \frac{D_\text{h} - w}{2}.
$$

Example: a 7.9 mm hole and a 4 mm wide diamond tolerate 1.95 mm of spacing error, far more than a print or a drilled
hole will ever be out.

### 5.2 `DropInSocket` and `SpringFingers` (`features/locating.py`)

A ring that holds a round instrument (the microscope) with nothing to clamp: it drops in and lifts out. The
instrument's narrow end passes through a **seat** (a bore narrower than its body) and its widening body rests on the
seat's edge, which also centres it. A **guide** bore above keeps it upright. Ports: `bottom`, `seat` (where the body
rests, normal $+z$), `top`.

A guide wide enough to drop into always has some play, so the instrument can rock. `SpringFingers` removes the play:
`count` fingers (default 3) cut in the guide's wall at its top, their pads reaching in to `contact_diameter`, a little
smaller than the instrument. The instrument bends each finger outwards slightly, and three fingers pressing inwards
centre it. The constructor refuses a finger that does not fit the wall, sits below the seat, or does not reach in.

### 5.3 How stiff a spring finger is, and how much it strains

A finger is a **cantilever**: a beam fixed at one end and loaded at the other. Resin cracks if it is stretched too far,
so the useful number is the **strain**: how much the material is stretched, as a fraction of its length.

**Symbols used in this subsection**

| Symbol | Meaning |
|---|---|
| $\ell$ | The finger's free length (root to tip), mm. |
| $t$ | Its thickness in the bending direction, mm. |
| $b$ | Its width, mm. |
| $\delta$ | How far the tip is bent, mm. |
| $F$ | The force at the tip, N. |
| $E$ | The material's Young's modulus: stress per unit strain, N/mm². |
| $I$ | The second moment of area of the cross-section, $b t^3 / 12$, mm⁴: how the section's shape resists bending. |
| $M$ | The bending moment at the root, N·mm. |
| $\sigma$ | The largest stress, at the root's surface, N/mm². |
| $\varepsilon$ | The largest strain, a pure number. |
| $D_\text{i}$ | The instrument's diameter. |
| $D_\text{c}$ | The fingers' contact diameter. |

**Step 1, the tip deflection.** Standard beam theory (Euler-Bernoulli: plane sections stay plane, small deflections)
gives the tip deflection of a cantilever under a tip force as

$$
\delta = \frac{F\,\ell^3}{3 E I} \quad\Longrightarrow\quad F = \frac{3 E I\,\delta}{\ell^3}.
$$

Intuition: the force's lever arm grows along the beam, and the curvature it causes adds up twice more on the way to the
tip, which is where the cube of length comes from.

**Step 2, the stress at the root.** The moment is largest at the root, $M = F\,\ell$. Bending stress grows linearly from
the middle of the section to its surface, which lies $t/2$ from the middle, so at the surface
$\sigma = M\,(t/2) / I$:

$$
\sigma = \frac{F\,\ell\,t}{2 I}.
$$

**Step 3, the strain.** Strain is stress over modulus, $\varepsilon = \sigma / E$. Substituting $F$ from step 1:

$$
\varepsilon = \frac{\ell\,t}{2 E I}\cdot\frac{3 E I\,\delta}{\ell^3} = \frac{3\,t\,\delta}{2\,\ell^2}.
$$

$E$, $I$ and $b$ cancel: the strain depends only on the shape. That is why `SpringFinger.strain()` and
`SpringFingers.strain()` need no material data. Thinner and longer fingers strain less; the length counts squared.

**Step 4, the deflection a socket causes.** The instrument pushes each pad out from the contact circle to its own
surface, so

$$
\delta = \frac{D_\text{i} - D_\text{c}}{2}.
$$

**Worked example** (the microscope holder): $\ell = 12$ mm, $t = 1.2$ mm, contact circle 30.0 mm, microscope body
30.28 mm at its widest. Then $\delta = 0.14$ mm and

$$
\varepsilon = \frac{3 \times 1.2 \times 0.14}{2 \times 12^2} = 0.00175 = 0.175\ \%.
$$

Keep it under about 1 % for printed resin; 0.175 % leaves a wide margin, and the finger springs back fully.

**Limits of this model.** It assumes small deflection, a perfectly fixed root and a uniform finger; the real root
flexes a little, so the real strain is slightly lower. Resin also creeps (slowly deforms under constant load), so the
grip fades over months; the fingers still centre the instrument.

### 5.4 `ClampBar` (`features/slides.py`)

A printed long washer under a slide's two bolt heads. A bolt head alone bears on two thin ledges either side of a slot,
about 1 mm wide, which resin crushes and cracks; the bar spreads the load along the slot. Parameters: `spacing` between
its holes, `fastener`, `thickness`, `width`, `end_margin`. Ports `wall_face` (the face on the wall, normal $-z$),
`bolt_1`, `bolt_2`.

### 5.5 Others

| Component | File | Purpose |
|---|---|---|
| `SpringFinger` | `features/flexures.py` | The finger itself (Section 4.2 uses it). Ports `root`, `tip`, `pad`. |
| `BearingHousing` | `features/mounts.py` | A cup for a ball bearing (`get_bearing("608")`), with a lip and a shaft hole. |
| `ScrewBoss` | `features/mounts.py` | A post with a hole for a heat-set insert, a tapped thread or a clearance hole. |
| `MountingPlate` | `features/plates.py` | A rounded plate with corner holes and an optional centre hole. |

---

## 6. Printable by construction

A part is only finished when it prints. The library makes the print position part of the design and checks it.

### 6.1 How a resin printer builds, and what fails

A resin printer builds the part upside down, hanging from the build plate. Each layer is cured by light through the
vat's transparent film, then peeled off the film as the plate rises. Two consequences:

- **A face that looks back at the plate with empty space under it has nothing to grow from.** Its first layers are
  films held only at their edges, and each peel bends or tears them. Narrow ledges survive (a layer spans a few
  millimetres on its own); wide ones come out ragged or missing. This is called an **overhang** (held on one side) or a
  **bridge** (held at both ends).
- **A round hole lying sideways prints fine.** Its top is an arch: each layer overhangs the previous one only slightly,
  except near the very top, where the flat part is narrow. This is why the check ignores curved faces.

### 6.2 `print_position`: turning a part to print

`print_position(solid, face_down)` (`component_framework/printing.py`) turns the solid so that the direction
`face_down` (in the part's own coordinates) points at the build plate, then puts it on $z = 0$, centred in x and y, as
a slicer expects.

**Symbols used in this subsection**

| Symbol | Meaning |
|---|---|
| $\mathbf{d}$ | The unit direction that must point at the plate (`face_down`, normalised). |
| $\mathbf{g}$ | Straight down, $(0, 0, -1)$: towards the plate in the slicer's coordinates. |
| $\mathbf{r}$ | The axis to turn about. |
| $\theta$ | The angle to turn by. |

The shortest turn that carries $\mathbf{d}$ onto $\mathbf{g}$ is about the axis perpendicular to both, by the angle
between them:

$$
\mathbf{r} = \mathbf{d} \times \mathbf{g}, \qquad \theta = \arccos(\mathbf{d}\cdot\mathbf{g}).
$$

Why: the cross product is perpendicular to both vectors, so turning about it keeps the turn in the plane that contains
them; the dot product of two unit vectors is the cosine of the angle between them. Two special cases have no cross
product: $\mathbf{d}$ already pointing down (no turn) and $\mathbf{d}$ pointing straight up (a half turn about x).

Use it through `part.export(path, face_down=(0, 1, 0))`: the STL then opens in the slicer ready to print, and nobody
has to remember which way it goes.

### 6.3 `unsupported_faces`: finding what would print over nothing

`unsupported_faces(oriented, max_width=3.0, steepest=45.0)` looks at every **flat** face of a part already in print
position and reports those that look back at the plate (within `steepest` degrees of straight down), are not on the
plate, and span more than `max_width` mm between the edges that hold them up. Use it through
`part.print_problems(face_down)`, which returns a list of plain sentences, empty when all is well. Every fixture
script puts it in its checks.

**Which edges hold a face up.** An edge holds the face if there is solid just outside the face and slightly towards
the plate: the face then grows out of a wall printed before it. The check probes a point 0.2 mm outward from the
edge's middle and 0.2 mm towards the plate; if that point is inside the solid, the edge counts. An edge that opens
into air holds nothing.

**Symbols used in this subsection**

| Symbol | Meaning |
|---|---|
| $A$ | The face's area, mm². |
| $h$ | The total length of the face's edges that are held, mm. |
| $W$ | The face's **span**: how far its material must reach from a held edge, mm. |
| $\lambda$, $\beta$ | The long and short sides of a rectangular face, mm. |

**The span formula.**

$$
W = \frac{2A}{h}.
$$

It is built to give the right answer for the three ways a face can be held:

- **Held along both long sides** (a slot's roof between two walls), $h = 2\lambda$:
  $W = 2\lambda\beta / 2\lambda = \beta$, the gap between the walls, which is the distance the layer must bridge.
- **Held along one side** (a ledge), $h = \lambda$: $W = 2\lambda\beta/\lambda = 2\beta$, twice the ledge's reach. A ledge is worse than a
  bridge of the same width, because nothing holds its far edge, and the factor 2 says so.
- **Held only at its two short ends** (a bridge along its length), $h = 2\beta$: $W = 2\lambda\beta/2\beta = \lambda$, the bridge's length.

A face held nowhere (an island) gives $h = 0$, an infinite span, and is always reported.

**Worked examples** (computed with the library): a slab 30 x 10 mm held up by a 2 mm pillar at each end has an
underside of $26 \times 10 = 260$ mm² held along two 10 mm edges, so $W = 2 \times 260 / 20 = 26$ mm, a bridge 26 mm
long: reported. With only one pillar, the underside is $28 \times 10 = 280$ mm² held along one 10 mm edge, so
$W = 56$ mm, twice its 28 mm reach: reported.

**Limits.** Curved faces are skipped (see 6.1). The threshold of 3 mm and 45 degrees suits this printer's resin; a
different machine may need others. The check finds faces over nothing; it does not judge suction (a hollow cup whose
open end faces the film) or thin walls, which are checked separately where they matter (for example `MIN_NUT_WALL` in
the fixtures).

---

## 7. Moving parts

This section first explains how CAD programs move parts in general, then what this library does today, then how it
will grow. The general part is the one you will need for future mechanisms (the gimbal, a hinge, a lead screw).

### 7.1 Degrees of freedom and joints

**Symbols used in this subsection**

| Symbol | Meaning |
|---|---|
| $\mu$ | The mechanism's mobility: how many independent values you can still change. |
| $N$ | The number of bodies, counting the fixed ground as one. |
| $J$ | The number of joints. |
| $f_i$ | The freedoms joint $i$ leaves. |

A rigid body loose in space has **six degrees of freedom**: three shifts (along x, y, z) and three turns (about x, y,
z). A **joint** is a rule between two bodies that removes some of them. A **mate** in Fusion or Onshape, a **joint** in
FreeCAD and build123d, a **constraint** in CadQuery all mean this.

| Joint | Freedoms left | Example |
|---|---|---|
| Fixed (rigid) | 0 | a bolted bracket |
| Slider (prismatic) | 1 shift | a carriage on a rail |
| Hinge (revolute) | 1 turn | a gimbal ring, a lid |
| Cylindrical | 1 shift and 1 turn about the same axis | a shaft in a plain bearing |
| Screw (helical) | 1 value: turn and shift tied by the lead | a lead screw |
| Planar | 2 shifts and 1 turn | a part sliding on a table |
| Ball (spherical) | 3 turns | a ball joint |

**Counting what is left.** Each body except ground starts with 6 freedoms; each joint takes away $6 - f_i$. So

$$
\mu = 6\,(N - 1) - \sum_{i=1}^{J} (6 - f_i) = 6\,(N - 1 - J) + \sum_{i=1}^{J} f_i .
$$

This is the **Grübler-Kutzbach** count. Example, the 3-axis gimbal stand: ground (the base) plus 3 moving bodies
(outer ring, inner ring, drone), so $N = 4$, joined by 3 hinges ($J = 3$, each $f_i = 1$):
$\mu = 6(4 - 1 - 3) + 3 = 3$, the three angles. Limits: the count trusts that no joint is redundant; special geometry
(parallel hinges, for example) can give more freedom than it predicts.

### 7.2 Open chains and closed loops

- **Open chain (a tree):** each body hangs off exactly one parent, back to ground. The gimbal is one:
  base, yaw hinge, outer ring, pitch hinge, inner ring, roll hinge, drone. Every body's placement is the product of
  the transforms along its chain (Section 2.1), each joint contributing a transform that depends on its value. This
  is **forward kinematics**: exact, instant, no solving.
- **Closed loop:** the bodies form a ring (a four-bar linkage, a scissor lift, a crank driving a slider). The joint
  values then depend on each other, because the loop must close. A **solver** finds them: it writes every joint as
  equations in the bodies' positions and corrects a guess repeatedly (Newton's method, or least squares) until all
  equations hold. Dragging a part in a CAD program fixes one value and re-solves the rest.
- **Couplings:** gears, belts and screws tie one joint's value to another's by a ratio (one turn of a 2 mm lead screw
  moves its nut 2 mm).

**Kinematics** is positions only: where everything is for given joint values. **Dynamics** adds mass, force, torque,
friction and time: how it actually moves. CAD programs do kinematics; physics engines do dynamics.

### 7.3 What the common tools do

| Tool | Joints | Moves parts | Cost |
|---|---|---|---|
| CadQuery `Assembly.constrain` + `solve()` | point, axis, plane constraints | solves **one** still position (casadi/IPOPT least squares); no animation | free |
| build123d | rigid, revolute, linear, cylindrical, ball joints on parts | places a chain for given joint values | free |
| FreeCAD 1.1 Assembly workbench (installed) | fixed, revolute, cylindrical, slider, ball, and more | drag by mouse; a STEP file from CadQuery carries no joints, so they are added there by hand | free |
| MuJoCo (used for the drone) | hinge, slide, ball, free | dynamics: forces, motors, contacts, fast and accurate | free |
| Gazebo | via its model format | dynamics plus rich sensors (cameras, lidar), ROS 2, PX4 and ArduPilot simulation | free |

Our plan: CAD-side kinematics in this library; forces in MuJoCo; Gazebo only when we need simulated cameras or lidar,
ROS 2 or PX4.

### 7.4 What this library does today: `Slide`

`Slide(part, direction, travel, riders=(), name)` (`component_framework/motion.py`) is a slider joint with its one free
value set directly, which is forward kinematics for one joint.

**Symbols used in this subsection**

| Symbol | Meaning |
|---|---|
| $\hat{\mathbf{e}}$ | The slide's direction, made unit length. |
| $q$ | The slide's value: how far along it, in mm, from where the parts were when the `Slide` was made. |
| $L_0$ | A moving part's placement when the `Slide` was made. |
| $S(q)$ | The shift by $q\,\hat{\mathbf{e}}$. |

`slide.set(q)` places the part and every rider at

$$
L(q) = S(q)\,L_0 ,
$$

the starting placement followed by a shift along the slide. Riders are everything that moves with the part (bolts, a
clamp bar, the microscope's outline); they may be components or plain solids. `set` refuses a value outside `travel`.
`slide.solids_at(q)` gives every moving solid at $q$ without moving anything.

**`sweep_collisions(slide, obstacles, step=1.0, clearance=0.0)`** moves the slide through its whole travel in steps of
`step` mm (both ends included) and tests every moving solid against every obstacle (`{name: solid or component}`):

- `clearance = 0`: a hit is an overlap of more than `tolerance` (0.01 mm³), so faces that only touch pass, as a clamp
  face should.
- `clearance > 0`: a hit is anything closer than that, for parts that slide past each other and must not rub.

It first compares bounding boxes (grown by the clearance) and skips pairs that cannot touch, which makes long sweeps
fast. It returns one sentence per collision with the ranges where it happens, for example "socket 2: rider 3 comes
within 0.49 mm of the printer at -1.6 to 11.5 mm along its travel", or nothing.

**Why the step matters.** The sweep only looks at the sampled positions. A thin part can pass right through a thin
obstacle between two samples. Rule: the step must be smaller than the thinnest wall or part involved. 1 mm suits the
fixtures, whose thinnest relevant parts are a few millimetres.

**Seeing it move.**

- `export_motion_gif(path, fixed, slides)`: a line-drawing GIF going there and back; every fixture build writes one.
- `show_motion(fixed, slides)`: OCP CAD Viewer, playing the motion with a slider to move it by hand. In the app:
  **PCB fabrication** → **Show a fixture moving**. By hand: `python3 -m ocp_vscode --port 3939`, open
  http://localhost:3939/viewer, then call `show_motion`.

**The clamped slide** (`features/slides.py`): a wall gets `add_clamp_slot`, the carriage gets `add_captive_nut_hole`
for each bolt, a `ClampBar` sits under the heads. Loose, the two bolts in one slot keep the carriage level and let it
slide; tightened, they pull it flat against the wall. On the microscope holder the carriage also hangs by a hook on the
rail's top edge, so its height is set by its weight before anything is tightened.

### 7.5 How it will grow

Planned, not built yet:

- a `Joint` family on ports: fixed, slider, hinge, cylindrical, ball, screw;
- a `Mechanism` holding the joint tree: places every part from the joint values, sweeps any set of joints for
  collisions, and animates them (rotation tracks for hinges, shift tracks for sliders);
- couplings (gear, belt and screw ratios);
- export to MuJoCo's model format, for forces;
- closed loops last, through a solver.

The gimbal stand would be its first use.

---

## 8. Machines and measured numbers (`hardware/machines.py`)

A **machine model** is just enough geometry of a real machine to place and check fixtures on it, with ports at the
machine's own datums (its locating holes, screws, mounting points). Fixtures attach by port name, so correcting a
measured number moves every fixture with it.

`PhotonMono4Ultra` (with `PhotonMono4UltraSpec`) is the resin printer with vat and plate removed. Its frame: origin at
the centre of the screen's visible window, on the frame's top surface; seen from behind the printer, $+x$ towards the
printer's left, $+y$ towards its front, $+z$ up. Ports: `screen`, `seat_hole_round`, `seat_hole_diamond`, `knob_screw`,
`arm_mount`, `tongue_front_top`, `lit_corner`.

Every number in the spec says how it was found. Two corrections show why that matters:

- **Arm position, 17 Dec 2026.** The caliper readings put the arm 5.49 mm and 3.35 mm off. A file that lights a
  numbered grid under each microscope socket (`adipcbexposure --socket-finder`) measured the error through the
  microscope itself, and the spec now carries the measured values.
- **Knob, 17 Dec 2026.** The model was a full disc at the knob's widest point; a measured gap showed how far its lobes
  reach forward once tightened, and the model is now cut there (`knob_front_reach`).

The lesson for new machines: model the worst case first, then replace each assumption with a measurement as soon as
one exists.

---

## 9. Standard hardware (`hardware/standards.py`)

`get_fastener("M3")` and `get_bearing("608")` return frozen records. Never type a hole size by hand.

| Fastener field | Meaning |
|---|---|
| `clearance_hole` | a normal through hole for printed parts (M3: 3.4 mm) |
| `close_hole` | a tight through hole (M3: 3.2 mm) |
| `tap_hole` | a hole to cut a thread into (M3: 2.5 mm) |
| `head_dia`, `head_height` | socket head cap screw head |
| `nut_width`, `nut_thickness` | hex nut across flats, and thickness (M3: 5.5 and 2.4 mm) |
| `insert_hole`, `insert_depth` | heat-set insert pilot hole |

Sizes from M2 to M6 and the common bearings (608, 624 and others) are in the tables.

---

## 10. Sketches, booleans and robustness

### 10.1 Sketches first (`sketches/`)

Draw most of a part as a 2D `cq.Sketch` (`rounded_rect`, `chamfered_rect`, `slotted_hole`, `regular_polygon`,
`trapezoid`, `u_channel`, `l_profile`, `i_beam`, `circle_sketch`; patterns `bolt_circle_pattern`, `slotted_grille`,
`hex_grid_pattern`), round its corners in 2D, then extrude. 2D fillets do not fail; 3D fillets on complex solids often
do.

### 10.2 Booleans (`component_framework/booleans.py`)

| Function | Does |
|---|---|
| `fuse_all(a, b, ...)` | one watertight solid from any mix of workplanes, shapes, assemblies and components |
| `find_junction_edges(fused, a, b)` | the edges where `a` and `b` meet in the fused part, to fillet the seam |
| `place_on(base, part, plane, sink=0)` | moves a part onto a plane and fuses it (older; `mate` is preferred) |
| `to_shape`, `to_workplane`, `duplicate` | conversions and a deep copy |
| `CustomSelector(predicate)` | select faces or edges with any Python test |

**Never let two surfaces coincide in a boolean.** If a cut's face lies exactly on a face of the part (a hole the same
radius as a bore, a pocket exactly as deep as a plate), OpenCASCADE has to decide which side every point is on with
zero margin, and it may split the solid or return an invalid one. Make one surface end inside the other (by 0.01 mm
or more), and check `part.build().val().isValid()`.

---

## 11. Assemblies, viewing and tests

- `assemble(*components, colours=...)` gives one `cq.Assembly` from the components' own solids and placements (nothing
  copied); `export_assembly(path, *components)` writes a multi-part STEP file. Every fixture project writes one.
- `export_assembly_description(folder, name, printed=[(component, print_file)], context=[...], commands={...})`
  writes `<name>.assembly.json` and `<name>_assembly/<part>.stl`: every part in its assembled position, with its
  print-ready file, colour, and the commands that rebuild the assembly or show it moving. The iophyx app reads it to
  show a fixture as one assembly whose parts are printed one by one. Reference parts (`context`, such as the printer)
  are shown but never printed.
- `features.chamfer_plate_edge(part, face_down, size)` chamfers (45°) the outside edge of the face a part prints
  on, straight on the build plate, so a scraper gets under it and the first layers' spread leaves no lip.
- `show(*things)` displays anything in cq-server or OCP CAD Viewer without the colour and tessellation problems of
  showing an assembly directly.
- `python3 tests/test_core.py` runs the library's checks (16 at the time of writing): ports keep their x direction,
  mates are exact and repeatable, rebuilds keep solid and ports together, features attach to any place, the print
  check finds bridges, the slide sweep reports the right ranges, the clamp features and the scale cut what they should.
  Run it after any change to `component_framework/` or `features/`; add a test with every new feature.

---

## 12. What it cannot do yet

| Limitation | Effect | What to do |
|---|---|---|
| Scales and features on curved faces | they are placed at the face's middle but cut straight, not following the curve | flat faces only for now; a wrapped scale (a dial) is a planned feature |
| Only one kind of joint (`Slide`) | hinges, screws and chains cannot be swept or animated yet | Section 7.5 |
| The print check skips curved faces and does not judge suction or thin walls | those are checked by hand or by project-specific checks | keep `MIN_NUT_WALL`-style checks in projects |
| The sweep samples positions | a collision thinner than the step can be missed | keep the step below the thinnest part |
| `sketch_scripts/__init__.py` imports a module `core` that no longer exists | importing the folder as a package fails; scripts that put the folder on the path and import its modules work | use the module imports, as every project does |
| `operations/slots.create_rectangular_slot` and `place_on` are the older style | they work, but do not take every kind of place | prefer `add_rectangular_slot` and `mate` |

---

## 13. Exercises

1. Write a feature `add_counterbore(part, frame, fastener="M3")` that cuts a clearance hole with a head pocket, test it
   on a top face and a side face, and add a test that checks the volume removed.
2. A finger is 10 mm long and 1.0 mm thick; the instrument is 0.4 mm wider than the contact circle. Compute the strain
   and say whether it is safe for resin. (Answer: $\delta = 0.2$ mm, $\varepsilon = 3 \times 1.0 \times 0.2 / (2 \times 100) = 0.3$ %; safe.)
3. A ledge 20 mm long and 4 mm deep, held along its long side, prints at the default limit of 3 mm. Is it reported?
   (Answer: $W = 2 \times 80 / 20 = 8$ mm, so yes. Held along both long sides it would be 4 mm, still reported; a
   ledge needs to be under 1.5 mm deep, or supported.)
4. Mate a `LocatingPin` onto the top face of a `MountingPlate` with `add_component`, then with `mate`, and show both
   give the same placement.
5. Count the mobility of a four-bar linkage (four bodies including ground, four hinges) with the Grübler-Kutzbach
   formula. (Answer: $6(4 - 1 - 4) + 4 = -2$ in space, which is wrong for a real four-bar: its hinges are all
   parallel, which is exactly the special geometry the count cannot see. In the plane the count is
   $3(N - 1 - J) + \sum f_i = 3(4 - 1 - 4) + 4 = 1$, the correct answer.)
