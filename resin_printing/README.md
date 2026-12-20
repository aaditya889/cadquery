# resin_printing

`slice_resin_parts.py`: parts in, a ready-to-print `.pm4u` file for the Anycubic Photon Mono 4 Ultra out, without
opening PrusaSlicer. App: **3D parts → Slice parts for the resin printer** (and **Show the resin slicing settings**).

    python3 slice_resin_parts.py a.stl b.stl c.stl --name my_print --supports build_plate_only --pad --pad-thickness 1

- Uses your PrusaSlicer profiles (printer, print, resin: the ones selected in PrusaSlicer), with the supports and pad
  settings in `slicing_settings.json`. Any option given is stored there and used from then on.
- Lays the parts out side by side itself (each kept in its print position), slices with PrusaSlicer's command line,
  converts with UVtools, and sets the machine name the printer checks. The file goes to `print_files/` beside the
  first part.

Two PrusaSlicer 2.9.8 problems it works around (found 19 Dec 2026):
- the resin profile's `material_ow_... = nil` lines (meaning "no override") make support generation stall on some
  parts (the sliding holder rail): a cleaned copy of the profile is used; your own profile is not changed;
- `--merge` (several parts on one plate) crashes the command-line slicer for resin prints: the layout is done here.
