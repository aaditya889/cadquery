"""A 3D preview of a sliced resin print: the parts, supports and pad exactly as the printer will cure them, rebuilt from
the sliced layer images (not from the original models), as an STL the app's model view can show.

    write_preview(sl1_file, "preview.stl", voxel=0.4)

Each layer image (one per 0.05 mm) is shrunk so one pixel covers `voxel` mm, every few layers are taken so one step is
also about `voxel` mm, and a voxel is solid when more than half of its area cures. Every face between a solid voxel and
an empty one becomes two triangles. 0.4 mm keeps the file small and still shows a 1.2 mm support pillar as three voxels.
"""

from __future__ import annotations
import io
import zipfile

import cv2
import numpy as np


def layer_stack(sl1_path: str, voxel: float) -> tuple:
    """(solid voxels as a z, y, x boolean array; pixel size mm; layer step mm) from a PrusaSlicer .sl1 file."""
    z = zipfile.ZipFile(sl1_path)
    names = sorted(n for n in z.namelist() if n.lower().endswith(".png") and not n.startswith("thumbnail"))
    config = dict(line.split(" = ", 1) for line in z.read("config.ini").decode().splitlines() if " = " in line)
    layer_height = float(config.get("layerHeight", 0.05))
    width_mm = float(config.get("display_width", 153.408))
    every = max(1, round(voxel / layer_height))
    slices, pixel = [], None
    for name in names[::every]:
        image = cv2.imdecode(np.frombuffer(z.read(name), np.uint8), cv2.IMREAD_GRAYSCALE)
        if pixel is None:
            pixel = width_mm / max(image.shape)
        scale = pixel / voxel
        small = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        slices.append(small > 127)
    return np.array(slices), voxel, layer_height * every


def surface_triangles(solid: np.ndarray, size_xy: float, size_z: float) -> np.ndarray:
    """(n, 3, 3) triangles, mm, of every face between a solid voxel and an empty neighbour."""
    padded = np.pad(solid, 1)
    triangles = []
    # for each axis and direction: faces where the voxel is solid and its neighbour that way is empty
    for axis in range(3):
        for step in (1, -1):
            neighbour = np.roll(padded, -step, axis=axis)
            faces = np.argwhere(padded & ~neighbour)
            if not len(faces):
                continue
            corner = faces.astype(float) - 1                         # undo the padding (z, y, x voxel indices)
            if step == 1:
                corner[:, axis] += 1
            u, v = [a for a in range(3) if a != axis]
            quad = np.repeat(corner[:, None, :], 4, axis=1)
            quad[:, 1, u] += 1
            quad[:, 2, u] += 1
            quad[:, 2, v] += 1
            quad[:, 3, v] += 1
            if step == -1:
                quad = quad[:, ::-1]
            triangles += [quad[:, [0, 1, 2]], quad[:, [0, 2, 3]]]
    tris = np.concatenate(triangles)                                  # (n, 3, [z, y, x]) in voxels
    return np.stack([tris[..., 2] * size_xy, -tris[..., 1] * size_xy, tris[..., 0] * size_z], axis=-1)


def write_preview(sl1_path: str, out_stl: str, voxel: float = 0.4) -> int:
    """Writes the preview STL; returns its triangle count."""
    solid, size_xy, size_z = layer_stack(sl1_path, voxel)
    tris = surface_triangles(solid, size_xy, size_z)
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    records = np.zeros(len(tris), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    records["n"], records["v"] = normals, tris.reshape(-1, 9)
    with open(out_stl, "wb") as f:
        f.write(b"print preview from sliced layers".ljust(80, b" ") + len(tris).to_bytes(4, "little"))
        f.write(records.tobytes())
    return len(tris)
