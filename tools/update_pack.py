"""Keep the pack's pinned versions current and build the Thunderstore zip.

  python -I tools/update_pack.py            show what is out of date, change nothing
  python -I tools/update_pack.py --apply    update manifest.json and CHANGELOG.md, then build
  python -I tools/update_pack.py --build    build dist/<name>-<version>.zip from the current files

The pack holds every package of the team in this community, except the ones in EXCLUDED. Thunderstore dependencies are exact versions, so a new
mod version needs a new pack version: patch when versions change, minor when a mod joins or leaves. The version isn't
bumped again while the current one is still unpublished. Publish the mod first: a dependency has to exist.
"""
import argparse
import json
import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

TEAM = "AviDKaos"
COMMUNITY = "how-to-fish"
LOADER = ("BepInEx", "BepInExPack")
API = "https://thunderstore.io"
# Team packages that stay out of the pack on purpose: DevToolsUnlocked is a cheat/testing tool.
EXCLUDED = {"DevToolsUnlocked"}

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "thunderstore" / "manifest.json"
ICON = ROOT / "thunderstore" / "icon.png"
README = ROOT / "README.md"
CHANGELOG = ROOT / "CHANGELOG.md"


def fetch(path):
    """The JSON at this API path, or None on a 404.

    Uses curl because Python's OpenSSL rejects the certificate chain thunderstore.io serves here as expired, while
    curl validates it against the Windows certificate store.
    """
    command = ["curl", "-sS", "-L", "--compressed", "-A", "VanillaLikeQoLPack-tools", "-w", r"\n%{http_code}", API + path]
    result = subprocess.run(command, capture_output=True)
    if result.returncode != 0:
        sys.exit(f"Couldn't reach {API + path}: {result.stderr.decode(errors='replace').strip()}")
    body, _, status = result.stdout.rpartition(b"\n")
    if status == b"404":
        return None
    if status != b"200":
        sys.exit(f"{API + path} answered {status.decode()}")
    return json.loads(body)


def split_dependency(dependency):
    team, name, version = dependency.rsplit("-", 2)
    return team, name, version


def read_manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def write_text(path, text):
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def wanted_dependencies(manifest):
    """Returns (dependency strings at their latest versions, team mods the mod managers can't see yet).

    The community list is cached and can lag behind an upload by hours, so it's only used to find mods. Versions come
    from the per-package API, which is current. The mod managers read that same list, hence the second value.
    """
    listed = {p["name"]: p for p in fetch(f"/c/{COMMUNITY}/api/v1/package/") if p["owner"] == TEAM}
    pinned = {name for team, name, _ in map(split_dependency, manifest["dependencies"]) if team == TEAM}
    names = (pinned | set(listed)) - {manifest["name"]} - EXCLUDED

    wanted, unlisted = [], []
    for name in sorted(names):
        package = fetch(f"/api/experimental/package/{TEAM}/{name}/")
        if package is None or package["is_deprecated"]:
            print(f"Leaving out {name}: it's deleted or deprecated")
            continue
        wanted.append(f"{TEAM}-{name}-{package['latest']['version_number']}")
        if name not in listed:
            unlisted.append(name)

    loader = fetch(f"/api/experimental/package/{LOADER[0]}/{LOADER[1]}/")
    return [f"{LOADER[0]}-{LOADER[1]}-{loader['latest']['version_number']}"] + wanted, unlisted


def changes_between(old, new):
    """Changelog lines, and whether a package joined or left."""
    before = {f"{t}-{n}": (n, v) for t, n, v in map(split_dependency, old)}
    after = {f"{t}-{n}": (n, v) for t, n, v in map(split_dependency, new)}
    lines, membership = [], False
    for key, (name, version) in after.items():
        if key not in before:
            lines.append(f"Added {name} {version}")
            membership = True
        elif before[key][1] != version:
            lines.append(f"{name} {before[key][1]} → {version}")
    for key, (name, version) in before.items():
        if key not in after:
            lines.append(f"Removed {name}")
            membership = True
    return lines, membership


def bumped(version, minor):
    major, mid, patch = map(int, version.split("."))
    return f"{major}.{mid + 1}.0" if minor else f"{major}.{mid}.{patch + 1}"


def add_to_changelog(version, lines, new_section):
    text = CHANGELOG.read_text(encoding="utf-8")
    bullets = "".join(f"- {line}\n" for line in lines)
    first = text.index("\n## ") + 1
    if new_section:
        text = f"{text[:first]}## {version}\n\n{bullets}\n{text[first:]}"
    else:
        second = text.find("\n## ", first)
        end = len(text) if second < 0 else second
        text = f"{text[:end].rstrip()}\n{bullets}{text[end:]}"
    write_text(CHANGELOG, text)


def check_package(manifest):
    """Thunderstore's upload rules, and what this pack promises. Returns the problems found."""
    problems = []
    if not re.fullmatch(r"[a-zA-Z0-9_]+", manifest["name"]):
        problems.append("name can only have letters, numbers and _")
    if not re.fullmatch(r"\d+\.\d+\.\d+", manifest["version_number"]):
        problems.append("version_number must be Major.Minor.Patch")
    if len(manifest["description"]) > 250:
        problems.append(f"description has {len(manifest['description'])} characters, the limit is 250")
    if MANIFEST.read_bytes().startswith(b"\xef\xbb\xbf"):
        problems.append("manifest.json must not start with a BOM")

    dependencies = manifest["dependencies"]
    if not any(d.startswith("-".join(LOADER) + "-") for d in dependencies):
        problems.append("the loader is missing from dependencies")
    if len({d.rsplit("-", 1)[0] for d in dependencies}) != len(dependencies):
        problems.append("a package appears twice in dependencies")

    readme = README.read_text(encoding="utf-8")
    changelog = CHANGELOG.read_text(encoding="utf-8")
    for dependency in dependencies:
        if not re.fullmatch(r"[a-zA-Z0-9_]+-[a-zA-Z0-9_]+-\d+\.\d+\.\d+", dependency):
            problems.append(f"bad dependency string {dependency}")
            continue
        team, name, version = split_dependency(dependency)
        if fetch(f"/api/experimental/package/{team}/{name}/{version}/") is None:
            problems.append(f"{dependency} isn't on Thunderstore")
        if team == TEAM and name not in readme:
            problems.append(f"README.md doesn't mention {name}")
    if f"## {manifest['version_number']}\n" not in changelog:
        problems.append(f"CHANGELOG.md has no section for {manifest['version_number']}")

    if not ICON.exists():
        problems.append("thunderstore/icon.png is missing (tools/make_icon.py draws it)")
    else:
        head = ICON.read_bytes()[:24]
        if head[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", head[16:24]) != (256, 256):
            problems.append("icon.png must be a 256x256 PNG")
    return problems


def build(manifest):
    problems = check_package(manifest)
    if problems:
        sys.exit("Not building:\n" + "".join(f"  - {p}\n" for p in problems))

    out = ROOT / "dist" / f"{manifest['name']}-{manifest['version_number']}.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as package:
        for path in (MANIFEST, ICON, README, CHANGELOG):
            # A fixed date, so the same files always make the same zip.
            info = zipfile.ZipInfo(path.name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            package.writestr(info, path.read_bytes())
    print(f"Packaged dist/{out.name}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--apply", action="store_true", help="update the pack files and build")
    action.add_argument("--build", action="store_true", help="only build the zip")
    args = parser.parse_args()

    manifest = read_manifest()
    if args.build:
        build(manifest)
        return

    wanted, unlisted = wanted_dependencies(manifest)
    for name in unlisted:
        print(f"Wait before uploading: {name} isn't in the community list yet, so mod managers can't install it")
    lines, membership = changes_between(manifest["dependencies"], wanted)
    if not lines:
        print(f"Up to date: {manifest['name']} {manifest['version_number']}")
        return
    for line in lines:
        print(line)
    if not args.apply:
        print("Run with --apply to update the pack")
        return

    version = manifest["version_number"]
    published = fetch(f"/api/experimental/package/{TEAM}/{manifest['name']}/{version}/") is not None
    if published:
        manifest["version_number"] = bumped(version, membership)
    manifest["dependencies"] = wanted
    write_text(MANIFEST, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    add_to_changelog(manifest["version_number"], lines, published)
    print(f"{manifest['name']} is now {manifest['version_number']}")
    if membership:
        print("A mod joined or left: update the mod table, the controls and the description in the README and manifest")
    build(manifest)


if __name__ == "__main__":
    main()
