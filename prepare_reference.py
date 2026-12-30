"""Copy and verify reference files from a separately obtained pinned checkout."""
from hashlib import sha256
from pathlib import Path
import argparse
import shutil
import subprocess

PIN = "bbf62bc062c414a93d293769867ca0a9adfae2ae"
HASHES = {
    "scene.npz": "04d32013c179d2f3272e0d4bb07e473465a25f9193ab30be94ae449903fd22cc",
    "eval.py": "9130a1f182bdc7e12cc4635c536236ebbe925ad14209e1d6a874ff2af6d86205",
    "365b.py": "03f54aafa3c4c2de609832a572a0e46242929403bbbad74af00d6ce09f8cab3b",
    "365b-thick.py": "856e02999b8ace66e52a9cb970f21fcc03d5f7cbc7e811b0c8d4696e3ff6c19e",
}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    source = p.parse_args().checkout.resolve()
    head = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if head != PIN:
        raise SystemExit(f"Expected upstream commit {PIN}; got {head}")
    for name, digest in HASHES.items():
        path = source / "unitree" / name
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Hash mismatch: {name}; check checkout and Git LFS fetch.")
    dest = Path(__file__).resolve().parent / "reference"
    dest.mkdir(exist_ok=True)
    for name in HASHES:
        path = dest / name
        if path.exists() and sha256(path.read_bytes()).hexdigest() != HASHES[name]:
            raise SystemExit(f"Refusing to overwrite a different local dependency: {path.name}")
    for name in HASHES:
        shutil.copyfile(source / "unitree" / name, dest / name)
    print("Pinned reference files verified and copied.")
