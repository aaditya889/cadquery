"""
component_framework/assembly.py — Placed components as one cq.Assembly: a multi-part STEP file, colours, and a view of
how the parts sit together, from the same `location`s that `mate()` sets.
"""

from __future__ import annotations
import os
import cadquery as cq


def assemble(*components, name: str = "assembly", colours: dict | None = None) -> cq.Assembly:
    """
    One cq.Assembly holding each component's local solid at its `location` (nothing is copied or moved).
    Children are named after the components (made unique with a number if two share a name).
    colours: optional {component name: colour name or (r, g, b)} for viewers and STEP.
    """
    assembly, used = cq.Assembly(name=name), {}
    for component in components:
        base = component.name or component.__class__.__name__
        used[base] = used.get(base, 0) + 1
        child = base if used[base] == 1 else f"{base}_{used[base]}"
        colour = (colours or {}).get(base)
        assembly.add(component.build(), name=child, loc=component.location,
                     color=cq.Color(*colour) if isinstance(colour, tuple) else cq.Color(colour) if colour else None)
    return assembly


def export_assembly(path: str, *components, name: str = "assembly", colours: dict | None = None) -> str:
    """Writes the components as one multi-part STEP file (parent folders created) and returns its path."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    assemble(*components, name=name, colours=colours).save(path)
    return path


def export_assembly_description(folder: str, name: str, printed: list, context: list = (), commands: dict | None = None,
                                colours: dict | None = None) -> str:
    """Describes an assembly for viewers that show it as one object and print its parts one by one (the iophyx app):
    writes <folder>/<name>_assembly/<part>.stl for every part in its ASSEMBLED position, and <folder>/<name>.assembly.json:

        {"name": ..., "parts": [{"name": ..., "print_file": "<the part's print-ready STL>", "assembled_file": ...,
         "colour": ...}], "context": [{"name": ..., "assembled_file": ...}],     # shown, not printed (the printer ...)
         "commands": {"build": ..., "show_motion": ...}}                          # run from <folder>

    printed: [(component, its print-ready STL file name)]; context: components shown for reference only.
    Paths in the file are relative to <folder>. Returns the description's path."""
    import json
    out = os.path.join(folder, f"{name}_assembly")
    os.makedirs(out, exist_ok=True)
    colours = colours or {}

    def placed(component):
        label = component.name or component.__class__.__name__
        path = os.path.join(out, f"{label}.stl")
        cq.exporters.export(component.world(), path)
        return label, os.path.relpath(path, folder)
    parts = []
    for component, print_file in printed:
        label, assembled = placed(component)
        parts.append({"name": label, "print_file": print_file, "assembled_file": assembled,
                      "colour": colours.get(label, "")})
    context_parts = []
    for component in context:
        label, assembled = placed(component)
        context_parts.append({"name": label, "assembled_file": assembled, "colour": colours.get(label, "")})
    description = {"name": name, "parts": parts, "context": context_parts, "commands": commands or {}}
    path = os.path.join(folder, f"{name}.assembly.json")
    json.dump(description, open(path, "w"), indent=1)
    return path
