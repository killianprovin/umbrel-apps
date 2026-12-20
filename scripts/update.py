"""Follow the two images pinned by the official Umbrel store, within each major."""
import re
from pathlib import Path
from urllib.request import urlopen

APP = Path(__file__).resolve().parents[1] / "provin-transmission"
STORE = "https://raw.githubusercontent.com/getumbrel/umbrel-apps/master"
IMAGES = {"transmission": "linuxserver/transmission", "tailscale": "tailscale/tailscale"}


def image(text, name):
    lines = re.findall(r"^ *image: +(" + re.escape(name) + r"[:@]\S+) *$", text, re.M)
    if len(lines) != 1:
        raise ValueError(f"Expected exactly one {name} image")
    match = re.fullmatch(re.escape(name) + r":v?(\d+\.\d+\.\d+)@sha256:[a-f0-9]{64}", lines[0])
    if not match:
        raise ValueError(f"Missing digest or unexpected tag for {name}")
    return lines[0], tuple(map(int, match[1].split(".")))


def update(compose, manifest, sources):
    original = compose
    versions = []
    for app, name in IMAGES.items():
        old, current = image(compose, name)
        new, candidate = image(sources[app], name)
        if candidate < current or candidate[0] != current[0]:
            raise ValueError(f"Review the version change for {name} manually")
        compose = compose.replace(old, new)
        versions.append(f"{app.title()} {'.'.join(map(str, candidate))}")
    if compose == original:
        return compose, manifest
    manifest, count = re.subn(r'^version: "(\d+\.\d+\.)(\d+)"$',
                              lambda m: f'version: "{m[1]}{int(m[2])+1}"', manifest, flags=re.M)
    notes = 'releaseNotes: "' + ' · '.join(versions) + '"'
    manifest, notes_count = re.subn(r'^releaseNotes: .*$', notes, manifest, flags=re.M)
    if count != 1 or notes_count != 1:
        raise ValueError("Unexpected manifest format")
    return compose, manifest


if __name__ == "__main__":
    sources = {}
    for app in IMAGES:
        with urlopen(f"{STORE}/{app}/docker-compose.yml", timeout=20) as response:
            sources[app] = response.read().decode()
    files = [APP / "docker-compose.yml", APP / "umbrel-app.yml"]
    for path, content in zip(files, update(*[p.read_text() for p in files], sources)):
        path.write_text(content)
