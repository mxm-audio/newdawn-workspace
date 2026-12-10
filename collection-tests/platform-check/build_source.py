"""Builds the check's own sound source (`source/`, AGENTS.md) for one platform and packs it as a
release archive is packed, for `check.py run --source`.

    python3 build_source.py --out <folder> [--windows]

On Linux it builds Linux's, linked against glibc `ws.LINUX_GLIBC` with zig as the releases are, or
with `--windows` Windows', cross-compiled with cargo-xwin; on the Mac, macOS's, a `.clap` bundle.
Writes `mxm-check-source-<version>-<platform>.zip` and `source.json`, its entry as a release
manifest lists a plugin (id, name, version, file, SHA-256, and the workspace's commit).
"""

import argparse
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parent.parent
SOURCE = HERE / "source"
sys.path.insert(0, str(WORKSPACE))
import ws  # noqa: E402  (the workspace tool: its build environments)

NAME = "mxm-check-source"
ID = "dk.mxm.check.source"


def version():
    for line in (SOURCE / "Cargo.toml").read_text().splitlines():
        if line.startswith("version"):
            return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit("no version in source/Cargo.toml")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--windows", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    mac = sys.platform == "darwin"
    if args.windows:
        platform, triple, env = "windows-x64", ws.WINDOWS_TARGET, ws.windows_cross_env()
    elif mac:
        platform, triple, env = "macos-universal", None, {}
    else:
        platform, triple = "linux-x64", ws.LINUX_TARGET
    target = ws.build_dir(SOURCE / "target" / platform)
    if platform == "linux-x64":
        env = ws.linux_zig_env(target)
    command = [ws.cargo_program(), "build", "--release"] + (["--target", triple] if triple else [])
    subprocess.run(command, cwd=SOURCE, check=True,
                   env={**ws.cargo_env(), **env, "CARGO_TARGET_DIR": str(target)})
    built = target / (triple or "") / "release" / {
        "linux-x64": "libmxm_check_source.so", "windows-x64": "mxm_check_source.dll",
        "macos-universal": "libmxm_check_source.dylib"}[platform]
    if platform == "linux-x64":
        too_new = ws.too_new_for_linux([built])
        if too_new:
            raise SystemExit(f"refused: the source {too_new}")

    v = version()
    stem = f"{NAME}-{v}-{platform}"
    staged = out / stem
    shutil.rmtree(staged, ignore_errors=True)
    staged.mkdir()
    if mac:
        # A macOS CLAP is a bundle: the library in Contents/MacOS, named by its Info.plist.
        bundle = staged / f"{NAME}.clap" / "Contents"
        (bundle / "MacOS").mkdir(parents=True)
        shutil.copy2(built, bundle / "MacOS" / NAME)
        with open(bundle / "Info.plist", "wb") as f:
            plistlib.dump({"CFBundleExecutable": NAME, "CFBundleIdentifier": ID, "CFBundleName": NAME,
                           "CFBundlePackageType": "BNDL", "CFBundleShortVersionString": v,
                           "CFBundleVersion": v}, f)
        subprocess.run(["codesign", "--force", "--sign", "-", str(staged / f"{NAME}.clap")], check=True)
    else:
        shutil.copy2(built, staged / f"{NAME}.clap")

    archive = out / f"{stem}.zip"
    archive.unlink(missing_ok=True)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(staged.rglob("*")):
            info = zipfile.ZipInfo.from_file(path, path.relative_to(out).as_posix())
            if path.is_dir():
                z.writestr(info, "")
            else:
                z.writestr(info, path.read_bytes(), zipfile.ZIP_DEFLATED)
    shutil.rmtree(staged)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=WORKSPACE, capture_output=True, text=True).stdout.strip()
    entry = {"id": ID, "name": NAME, "kind": "plugin", "formats": ["clap"], "repository": "newdawn-workspace",
             "commit": commit, "dirty": bool(ws.state(WORKSPACE)["dirty"]),
             "version": v, "file": archive.name, "size": archive.stat().st_size,
             "sha256": hashlib.sha256(archive.read_bytes()).hexdigest()}
    (out / "source.json").write_text(json.dumps(entry, indent=2) + "\n")
    print(f"Made {archive}")


if __name__ == "__main__":
    main()
