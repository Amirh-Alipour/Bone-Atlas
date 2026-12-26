import json
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from transfer import stl

BASE = "https://raw.githubusercontent.com/Kevin-Mattheus-Moerman/BodyParts3D/2c83c698788cff57f6317bddcf712e7acfbea7d8/assets/BodyParts3D_data/stl/"


def main():
    parser = ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--local", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    root = Path(__file__).parent / "atlas"
    for name, item in json.loads((root / "sources.json").read_text()).items():
        file = item["id"] + ".stl"
        if args.local:
            raw = (args.local / file).read_bytes()
        else:
            with urlopen(BASE + file, timeout=45) as response:
                raw = response.read()
        if sha256(raw).hexdigest() != item["sha256"]:
            raise ValueError(file)
        path = args.out / file
        path.write_bytes(raw)
        v, t = stl(path)
        np.savez_compressed(args.out / (name + ".npz"), v=v, t=t.astype("uint16"))
        with np.load(root / (name + ".npz")) as stored:
            np.testing.assert_array_equal(v, stored["v"])
            np.testing.assert_array_equal(t, stored["t"])
        print(name, len(v), len(t))


if __name__ == "__main__":
    main()
