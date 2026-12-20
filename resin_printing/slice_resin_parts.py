"""Slice resin parts for the Anycubic Photon Mono 4 Ultra without opening PrusaSlicer, ready to print.

    python3 slice_resin_parts.py rail.stl clamp_bar.stl socket_carriage.stl --name sliding_holder_parts
    python3 slice_resin_parts.py part.stl --pad-thickness 1.5          # a changed setting is remembered
    python3 slice_resin_parts.py --show-settings

What it does:
1. PrusaSlicer (its command line, from the Flatpak) slices every part on one plate, arranged side by side, each in
   the position its file opens in (our STLs are already in print position: nothing is rotated). It uses your
   PrusaSlicer profiles for the printer, the print and the resin (the ones selected in PrusaSlicer unless settings
   name others), with the support and pad settings below on top.
2. UVtools converts PrusaSlicer's file to the printer's own format (.pm4u). Your printer profile was made by UVtools:
   its notes name that format and carry the printer's lift heights, speeds and wait times, which UVtools applies.
3. It prints what it made: layers, print time, resin volume.

Settings (slicing_settings.json beside this file): each option given on the command line is stored there and used
from then on, until changed again. supports: "build_plate_only" (supports stand only on the build plate),
"everywhere" (they may also stand on the part), or "none". pad_mode: "below" (a base plate under the supports), "around" (the parts sit directly on the pad, zero
elevation: their bottom faces print flat, held by solid resin, not by support tips; supports still hold overhangs),
or "none"; pad_thickness mm.
"""

from __future__ import annotations
import argparse
import glob
import json
import zipfile
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(HERE, "slicing_settings.json")
DEFAULTS = {"supports": "build_plate_only", "pad_mode": "below", "pad_thickness": 1.0, "support_tree": "default",
            "elevation": 5.0, "support_density": 0, "tip_diameter": 0.0, "tip_penetration": 0.0, "tilt": 0.0,
            "bottom_exposure": 0.0, "bottom_layers": 0, "elephant_foot": 0.0, "bottom_chamfer": 0.0,
            "printer": "", "print_profile": "", "resin": "", "output_folder": ""}
PRUSA_CONFIG = os.path.expanduser("~/.var/app/com.prusa3d.PrusaSlicer/config/PrusaSlicer")
PRUSA = ["flatpak", "run", "--command=prusa-slicer", "com.prusa3d.PrusaSlicer"]
PLATE = (153.4, 87.0)                        # mm: the printer's screen, the largest plate a print can use
GAP = 8.0                                    # mm between parts on the plate: room for support bases and the pad's edge
EDGE = 4.0                                   # mm kept clear at the screen's edges (the pad reaches 1.6 mm past a part)
SLICE_TIME_LIMIT = 900                       # s: a stalled support generation stops instead of running forever


def uvtools() -> str:
    found = sorted(glob.glob(os.path.expanduser("~/.local/share/uvtools_*/squashfs-root/usr/bin/UVtoolsCmd")))
    if not found:
        sys.exit("UVtools not found in ~/.local/share/uvtools_*/ (the UVtoolsCmd command-line program)")
    return found[-1]


def load_settings() -> dict:
    stored = json.load(open(SETTINGS)) if os.path.exists(SETTINGS) else {}
    return {**DEFAULTS, **stored}


def selected_profiles(settings: dict) -> dict:
    """The printer, print and resin profile files: those named in the settings, else PrusaSlicer's current choice."""
    presets, section = {}, ""                # PrusaSlicer.ini starts with keys before any [section]: read it by hand
    for line in open(os.path.join(PRUSA_CONFIG, "PrusaSlicer.ini"), encoding="utf-8"):
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
        elif section == "presets" and " = " in line:
            key, value = line.split(" = ", 1)
            presets[key] = value
    names = {"printer": settings["printer"] or presets.get("printer", ""),
             "sla_print": settings["print_profile"] or presets.get("sla_print", ""),
             "sla_material": settings["resin"] or presets.get("sla_material", "")}
    files = {}
    for kind, name in names.items():
        path = os.path.join(PRUSA_CONFIG, kind, f"{name}.ini")
        if not os.path.exists(path):
            sys.exit(f"no PrusaSlicer {kind} profile named {name!r} ({path})")
        files[kind] = path
    return files


def read_stl(path: str):
    """Triangles of an STL file as an (n, 3, 3) array of mm."""
    import numpy as np
    data = open(path, "rb").read()
    count = int.from_bytes(data[80:84], "little")
    if len(data) == 84 + 50 * count:                                   # binary STL
        records = np.frombuffer(data[84:], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
        return records["v"].reshape(-1, 3, 3).astype(float)
    import re                                                         # text STL
    values = [float(v) for v in re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data.decode(errors="ignore")) for v in v]
    return np.array(values).reshape(-1, 3, 3)


def combine_parts(parts: list, out_path: str, tilt: float = 0.0) -> list:
    """All parts in one STL, laid out side by side in rows on the plate (each turned about the vertical
    only so its longer side runs along the plate's long side; never tipped; its lowest point on the plate), GAP apart; returns [(part, x, y)] of where each landed. (PrusaSlicer 2.9.8's own
    --merge crashes its command line for resin prints, so the layout is done here.)"""
    import numpy as np
    meshes = [(p, read_stl(p)) for p in parts]
    for i, (p, mesh) in enumerate(meshes):
        span = mesh.reshape(-1, 3).max(0) - mesh.reshape(-1, 3).min(0)
        if span[1] > span[0]:                                         # longer across than along: turn it 90 degrees
            mesh = np.stack([mesh[..., 1], -mesh[..., 0], mesh[..., 2]], axis=-1)
        if tilt:                                                      # tipped about the plate's long axis
            c, t = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
            mesh = np.stack([mesh[..., 0], c * mesh[..., 1] - t * mesh[..., 2], t * mesh[..., 1] + c * mesh[..., 2]], -1)
        meshes[i] = (p, mesh)
    meshes.sort(key=lambda m: -(m[1][..., 1].max() - m[1][..., 1].min()))      # deepest first
    usable = (PLATE[0] - 2 * EDGE, PLATE[1] - 2 * EDGE)
    rows, placed, triangles = [], [], []                              # rows: [y, depth, next free x]
    for path, mesh in meshes:
        low, high = mesh.reshape(-1, 3).min(0), mesh.reshape(-1, 3).max(0)
        width, depth = high[0] - low[0], high[1] - low[1]
        row = next((r for r in rows if r[2] + width <= usable[0] and depth <= r[1]), None)   # first row with room
        if row is None:
            row = [rows[-1][0] + rows[-1][1] + GAP if rows else 0.0, depth, 0.0]
            rows.append(row)
        triangles.append(mesh - low + np.array([row[2], row[0], 0.0]))
        placed.append((os.path.basename(path), round(row[2], 1), round(row[0], 1)))
        row[2] += width + GAP
    every = np.concatenate(triangles)
    extent = every.reshape(-1, 3).max(0)
    if extent[0] > usable[0] or extent[1] > usable[1]:
        sys.exit(f"the parts need {extent[0]:.0f} x {extent[1]:.0f} mm: more than the {usable[0]:.0f} x {usable[1]:.0f} mm "
                 f"the plate offers with {EDGE} mm kept clear at its edges; slice them in two goes")
    every -= np.array([extent[0] / 2, extent[1] / 2, 0.0])              # centred on the plate
    normals = np.cross(every[:, 1] - every[:, 0], every[:, 2] - every[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    records = np.zeros(len(every), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    records["n"], records["v"] = normals, every.reshape(-1, 9)
    with open(out_path, "wb") as f:
        f.write(b"parts combined by slice_resin_parts.py".ljust(80, b" ") + len(every).to_bytes(4, "little"))
        f.write(records.tobytes())
    return placed


def chamfer_bottom(sl1: str, size: float) -> None:
    """A 45 degree bevel round the bottom edge, made in the sliced layers: each of the first layers' outlines shrinks
    by however far below `size` mm it is, so a scraper finds an edge to get under. The parts stay unchanged."""
    import shutil
    import cv2
    import numpy as np
    z = zipfile.ZipFile(sl1)
    config = dict(l.split(" = ", 1) for l in z.read("config.ini").decode().splitlines() if " = " in l)
    layer = float(config.get("layerHeight", 0.05))
    names = sorted(n for n in z.namelist() if n.lower().endswith(".png") and not n.startswith("thumbnail"))
    first = cv2.imdecode(np.frombuffer(z.read(names[0]), np.uint8), cv2.IMREAD_GRAYSCALE)
    pixel = float(config.get("display_width", 153.408)) / max(first.shape)
    edited = {}
    for i, name in enumerate(names):
        inset = size - i * layer                     # mm this layer's outline moves in
        if inset <= 0:
            break
        r = max(1, round(inset / pixel))
        image = cv2.imdecode(np.frombuffer(z.read(name), np.uint8), cv2.IMREAD_GRAYSCALE)
        image = cv2.erode(image, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
        edited[name] = cv2.imencode(".png", image)[1].tobytes()
    out = sl1 + ".chamfered"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as w:
        for item in z.infolist():
            w.writestr(item, edited.get(item.filename, z.read(item.filename)))
    z.close()
    shutil.move(out, sl1)


def output_folder(parts: list, settings: dict) -> str:
    return os.path.abspath(settings["output_folder"] or os.path.join(os.path.dirname(os.path.abspath(parts[0])),
                                                                      "print_files"))


def slice_parts(parts: list, name: str, settings: dict, preview: bool = False) -> str:
    """Slices the parts on one plate and converts the result to .pm4u; returns its path. preview: the print file goes
    to print_files/previews/ (until --save), with <name>_preview.stl beside it: the print rebuilt from its layers."""
    parts = [os.path.abspath(p) for p in parts]
    out = output_folder(parts, settings)
    if preview:
        out = os.path.join(out, "previews")
    os.makedirs(out, exist_ok=True)
    profiles = selected_profiles(settings)
    sl1 = os.path.join(out, f"{name}.sl1")
    # The resin profile's "material_ow_..." lines set to nil (meaning: no override of the print profile's support
    # settings) make PrusaSlicer 2.9.8's support generator stall on some parts (found 19 Dec 2026 on the sliding holder
    # rail). Leaving them out changes nothing else, so a cleaned copy is loaded instead (in a folder the PrusaSlicer
    # Flatpak can see; removed afterwards). Your own profile is not touched.
    work = tempfile.mkdtemp(prefix=".slicing_", dir=HERE)
    resin = os.path.join(work, "resin.ini")
    with open(profiles["sla_material"], encoding="utf-8") as src, open(resin, "w", encoding="utf-8") as dst:
        dst.writelines(line for line in src if not (line.startswith("material_ow_") and line.strip().endswith("= nil")))
    profiles = {**profiles, "sla_material": resin}
    args = [*PRUSA, "--export-sla"]
    for path in profiles.values():
        args += ["--load", path]
    if settings["supports"] == "none":
        args += ["--no-supports-enable"]          # PrusaSlicer's on/off options take no value: --x or --no-x
    else:
        args += ["--supports-enable", "--support-tree-type", settings["support_tree"],
                 "--support-object-elevation", str(settings["elevation"]),
                 "--support-buildplate-only" if settings["supports"] == "build_plate_only" else "--no-support-buildplate-only"]
        tree = "branching" if settings["support_tree"] == "branching" else ""     # its tips have their own settings
        if settings["support_density"]:                # 0: the print profile's own value
            args += ["--support-points-density-relative", str(int(settings["support_density"]))]
        if settings["tip_diameter"]:
            args += [f"--{tree}support-head-front-diameter", str(settings["tip_diameter"])]
        if settings["tip_penetration"]:
            args += [f"--{tree}support-head-penetration", str(settings["tip_penetration"])]
    if settings["bottom_chamfer"] and (settings["supports"] != "none" or settings["pad_mode"] != "none"):
        sys.exit("the bottom chamfer is for parts sitting straight on the build plate: supports none and pad none "
                 "(otherwise it would eat into the pad)")
    if settings["elephant_foot"]:
        args += ["--elefant-foot-compensation", str(settings["elephant_foot"])]
    if settings["tilt"] and settings["pad_mode"] == "around":
        sys.exit("a tilted part cannot sit on a pad around it (only an edge would touch): choose pad below or none, "
                 "or tilt 0")
    if settings["pad_mode"] == "below" and settings["supports"] == "none":
        sys.exit("a pad below needs supports (it is the base they stand on): choose supports build_plate_only or "
                 "everywhere, or pad around / none")
    if settings["pad_mode"] == "none":
        args += ["--no-pad-enable"]
    else:                                     # below: under the supports; around: the parts sit on the pad itself
        args += ["--pad-enable", "--pad-wall-thickness", str(settings["pad_thickness"])]
        args += ["--pad-around-object"] if settings["pad_mode"] == "around" else ["--no-pad-around-object"]
    combined = os.path.join(work, f"{name}.stl")
    for part, x, y in combine_parts(parts, combined, settings["tilt"]):
        print(f"  {part} at ({x}, {y}) mm on the plate")
    args += ["--output", sl1, combined]
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=SLICE_TIME_LIMIT)
    except subprocess.TimeoutExpired:
        sys.exit(f"PrusaSlicer did not finish in {SLICE_TIME_LIMIT} s (a support-generation stall): nothing was made")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if result.returncode != 0 or not os.path.exists(sl1):
        sys.exit("PrusaSlicer failed:\n" + "\n".join(result.stdout.splitlines()[-15:] + result.stderr.splitlines()[-15:]))
    pm4u = os.path.join(out, f"{name}.pm4u")
    if os.path.exists(pm4u):
        os.remove(pm4u)
    if settings["bottom_chamfer"]:
        chamfer_bottom(sl1, settings["bottom_chamfer"])
    converted = subprocess.run([uvtools(), "convert", sl1, "pm4u", pm4u], capture_output=True, text=True)
    if converted.returncode != 0 or not os.path.exists(pm4u):
        sys.exit("UVtools could not convert it:\n" + converted.stdout[-2000:] + converted.stderr[-2000:])
    if preview:
        from preview_mesh import write_preview
        write_preview(sl1, os.path.join(out, f"{name}_preview.stl"))
    os.remove(sl1)                                   # PrusaSlicer's file was only the step in between
    # The printer checks the machine named in the file; the conversion leaves it blank, so it is set from the printer
    # profile's name (exactly what UVtools stores for this printer: "Anycubic Photon Mono 4 Ultra")
    machine = os.path.splitext(os.path.basename(selected_profiles(settings)["printer"]))[0]
    bottom = [f"BottomExposureTime={settings['bottom_exposure']}"] if settings["bottom_exposure"] else []
    bottom += [f"BottomLayerCount={int(settings['bottom_layers'])}"] if settings["bottom_layers"] else []
    subprocess.run([uvtools(), "set-properties", pm4u, f"MachineName={machine}", *bottom], capture_output=True,
                   check=True)                       # the layers' own exposures follow (checked with UVtools compare)
    return pm4u


def summary(pm4u: str) -> dict:
    """Layers, print time (s) and resin (ml) of a print file."""
    props = subprocess.run([uvtools(), "print-properties", pm4u], capture_output=True, text=True).stdout
    values = {}
    for line in props.splitlines():
        key, _, value = line.strip().partition(": ")
        if key in ("LayerCount", "PrintTime", "MaterialMilliliters", "MachineName"):
            values[key] = value
    return values


def report(pm4u: str) -> None:
    props = subprocess.run([uvtools(), "print-properties", pm4u], capture_output=True, text=True).stdout
    keep = ("ResolutionX", "ResolutionY", "LayerHeight", "LayerCount", "BottomLayerCount", "BottomExposureTime",
            "ExposureTime", "LiftHeight", "LiftSpeed", "RetractSpeed", "PrintTime", "MaterialMilliliters",
            "MachineName", "DisplayMirror")
    for line in props.splitlines():
        if line.split(":")[0].strip() in keep:
            print("  " + line.strip())


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("parts", nargs="*", help="STL files, already in print position")
    parser.add_argument("--name", help="name of the print file (default: the first part's name)")
    parser.add_argument("--supports", choices=["build_plate_only", "everywhere", "none"])
    parser.add_argument("--pad-mode", choices=["below", "around", "none"],
                        help="below: under the supports; around: the parts sit on the pad (flat bottoms); none")
    parser.add_argument("--pad", action=argparse.BooleanOptionalAction, help="older form: --pad = below, --no-pad = none")
    parser.add_argument("--use-pad", choices=["yes", "no"], help="older form of --pad / --no-pad")
    parser.add_argument("--preview", action="store_true", help="slice into print_files/previews/ with a preview mesh; "
                        "prints one JSON line (for the app); --save NAME then keeps it")
    parser.add_argument("--save", metavar="NAME", help="move the previewed print file NAME.pm4u into print_files/")
    parser.add_argument("--json", action="store_true", help="with --show-settings: as JSON (for the app)")
    parser.add_argument("--pad-thickness", type=float)
    parser.add_argument("--support-tree", choices=["default", "branching"])
    parser.add_argument("--elevation", type=float, help="mm the supports lift the parts above the pad")
    parser.add_argument("--support-density", type=int, help="support points, %% of the profile's normal amount "
                        "(more holds a flat first layer flatter); 0 = the profile's own")
    parser.add_argument("--tip-diameter", type=float, help="mm, where a support touches the part (smaller snaps off "
                        "more easily, leaves smaller marks); 0 = the profile's own")
    parser.add_argument("--tip-penetration", type=float, help="mm the tip reaches into the part; 0 = the profile's own")
    parser.add_argument("--bottom-exposure", type=float, help="s, the first layers' exposure (less: easier to "
                        "remove, too little: comes loose); 0 = the resin profile's own")
    parser.add_argument("--bottom-layers", type=int, help="how many first layers get the bottom exposure; 0 = as sliced")
    parser.add_argument("--elephant-foot", type=float, help="mm the first layers are shrunk so they do not spread into "
                        "a lip; 0 = the printer profile's own")
    parser.add_argument("--bottom-chamfer", type=float, help="mm, a 45 degree bevel round the bottom edge, made in the "
                        "sliced layers (supports none, pad none only); 0 = none")
    parser.add_argument("--tilt", type=float, help="degrees the parts are tipped about the plate's long axis (each "
                        "layer a thinner strip, so less shrink and peel force); 0 = as the file lies")
    parser.add_argument("--printer", help="PrusaSlicer printer profile name (default: PrusaSlicer's current one)")
    parser.add_argument("--print-profile", help="PrusaSlicer print profile name")
    parser.add_argument("--resin", help="PrusaSlicer resin (material) profile name")
    parser.add_argument("--output-folder", help="where print files go (default: print_files/ beside the first part)")
    parser.add_argument("--show-settings", action="store_true", help="print the stored settings and stop")
    args = parser.parse_args(argv)
    if args.use_pad is not None:
        args.pad = args.use_pad == "yes"
    if args.pad is not None and args.pad_mode is None:
        args.pad_mode = "below" if args.pad else "none"
    settings = load_settings()
    if args.save:
        if not args.parts and not settings["output_folder"]:
            sys.exit("--save needs the first part (to find its print_files/) or a stored output folder")
        folder = output_folder(args.parts or ["."], settings)
        source = os.path.join(folder, "previews", f"{args.save}.pm4u")
        if not os.path.exists(source):
            sys.exit(f"no previewed print file {source}")
        target = os.path.join(folder, f"{args.save}.pm4u")
        os.replace(source, target)
        preview_stl = os.path.join(folder, "previews", f"{args.save}_preview.stl")
        if os.path.exists(preview_stl):
            os.remove(preview_stl)
        print(json.dumps({"saved": target}))
        return
    changed = {k: v for k, v in vars(args).items() if k in DEFAULTS and v is not None}
    if changed:
        settings.update(changed)
        json.dump({k: settings[k] for k in DEFAULTS}, open(SETTINGS, "w"), indent=1)
        print("settings stored for next time:", ", ".join(f"{k} = {v}" for k, v in changed.items()))
    if args.show_settings and args.json:
        print(json.dumps({"settings": settings, "profiles": selected_profiles(settings)}))
        return
    if args.show_settings or not args.parts:
        print(json.dumps(settings, indent=1))
        print("profiles:", json.dumps(selected_profiles(settings), indent=1))
        return
    name = args.name or os.path.splitext(os.path.basename(args.parts[0]))[0]
    pm4u = slice_parts(args.parts, name, settings, preview=args.preview)
    if args.preview:
        print(json.dumps({"name": name, "print_file": pm4u,
                          "preview_stl": os.path.join(os.path.dirname(pm4u), f"{name}_preview.stl"),
                          "summary": summary(pm4u)}))
        return
    print(pm4u)
    report(pm4u)


if __name__ == "__main__":
    main()
