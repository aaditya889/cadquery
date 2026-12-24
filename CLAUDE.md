# CLAUDE.md — the cadquery repository

Read this before designing or changing any part here.

## Every part is built with the library in `scripts/sketch_scripts/`

The library is the point of this repository: each new part should make the next one faster. Never write a part in
plain CadQuery beside it. Read `scripts/sketch_scripts/README.md` first, and its principles.

- **Parts are `Component`s** (`component_framework`): parameters in `__init__`, geometry in `_build()`, ports registered
  with `add_port()`.
- **Features go wherever you point** (`component_framework/surface_features.py`): write every feature (spring,
  groove, slot, pattern, text ...) as `@surface_feature def add_x(part, frame, **options)` with defaults for every
  option. It then works as `part.faces(">Z").add_x()`, as `add_x(selection)` and as
  `add_x(face_or_port_or_plane_or_location, part=part)`. Never tie a feature to one host shape. Components go onto
  faces with `.add_component(...)`. `frame_of()` turns any place into a frame.
- **Reusable geometry goes into the library**, not into one project: features in `features/`, machines in
  `hardware/machines.py` with ports at their datums, fasteners from `hardware/standards.get_fastener()`.
- **Every number is a named, tunable setting**, tagged MEASURED (with a date), CHOSEN, or MEASURE.
  - A project's settings live in one file (e.g. `pcb_exposure_fixtures/fixture_settings.py`).
  - A machine's numbers live in its library spec (e.g. `PhotonMono4UltraSpec`).
- **Separate, reprintable modules**: a part that may need refitting (an adapter to a machine) is its own file.
- **Sturdy by default**: no thin sections without a stated reason; every deliberate gap or loose fit is explained.
- **Checks on the real solids**: clearances by intersecting solids, `isValid()`, one solid per part.
  - A failed check never leaves a printable-looking file behind.
  - Avoid coincident faces in booleans (README principle 11).
- **Print position is part of the design**: each part's face-down direction is a named setting; export with
  `face_down=` so the STL opens ready to print, and include `print_problems()` in its checks. Never leave the
  orientation to a chat instruction.
- **Moving parts are checked over their whole travel**: model the joint as a `Slide`, put the travel limits in
  settings or derive them from the geometry, run `sweep_collisions` in the part's checks, and write the motion GIF.
- **Run `python3 scripts/sketch_scripts/tests/test_core.py` after touching the library**, and add a test for every new
  feature.
- **Open items** are listed in `scripts/sketch_scripts/component_framework_bugs_and_fixes.md`: keep it current.

## adiapp

Parts are rebuilt from Iophyx: the action **Build an exposure fixture** in `~/atelier/init_machine/iophyx_data/registry/pcb_fabrication.yaml`.
- A new part script, a renamed part or a new option updates that registry file in the same change.
- Instructions for the user are written in adiapp terms (section, action, fields), with the terminal command as a note.

## The library guide is part of every library change
`scripts/sketch_scripts/cadquery_library_guide.md` explains every module in depth (course style: symbols defined per
section, every formula derived, worked examples computed with the library, exercises). Any change to
`component_framework/`, `features/`, `hardware/` or `sketches/` updates the guide in the same change, and the README
map if a file is added. Render-check it: `node nodemcu/projects/drone_esp32/documentation/design_calculations_and_document_checks/katex_render_check.js <markdown-it@14 folder> <guide>`
(markdown-it@14: ~/.local/share/iophyx/tools/pdf_packages-14.3.2/node_modules/markdown-it).
