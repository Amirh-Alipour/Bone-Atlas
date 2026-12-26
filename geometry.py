from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree

import numpy as np

BASE = "https://raw.githubusercontent.com/opensim-org/opensim-models/d9b05d470b1a481c222372c85b75772faf8f7792/Geometry/"
DIGEST = {
    "fibula": "232998f27b1bdfbfc37014a949889f3abd05b982462cabe86815659bbad5178a",
    "femur": "2bf9d3edb7861f6b392f0ef547ad912b186a56ccaf262df3a6b7b45910791a57",
    "tibia": "b6659ff17e79f85493047499d218bbb3677b0e80ca259953d74a332457779fd4",
}


def mesh(name):
    path = Path(__file__).parent / "data" / f"{name}_r.vtp"
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        raw = path.read_bytes()
    else:
        with urlopen(BASE + path.name, timeout=30) as response:
            raw = response.read()
    if sha256(raw).hexdigest() != DIGEST[name]:
        raise ValueError(
            f"Unexpected data for {path.name}. Check source and line endings."
        )
    if not path.exists():
        path.write_bytes(raw)
    root = ElementTree.fromstring(raw)
    vertices = np.fromstring(root.findtext(".//Points/DataArray"), sep=" ").reshape(
        -1, 3
    )
    faces = np.fromstring(
        root.findtext(".//Polys/DataArray[@Name='connectivity']"), sep=" ", dtype=int
    ).reshape(-1, 3)
    return (vertices - vertices.mean(axis=0)) * 1000, faces


def sample(surface, n, rng):
    vertices, faces = surface
    a, b, c = vertices[faces].transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    triangles = rng.choice(len(area), n, p=area / area.sum())
    weights = rng.dirichlet(np.ones(3), n)
    return np.einsum("ni,nij->nj", weights, vertices[faces[triangles]])
