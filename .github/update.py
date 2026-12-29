"""Follow released LAPSE builds and the two images reviewed by Umbrel."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
UMBREL = "https://raw.githubusercontent.com/getumbrel/umbrel-apps/master"
RELEASE = "https://api.github.com/repos/Schwponaco-org/lapse/releases/latest"
LAPSE = "ghcr.io/schwponaco-org/lapse"
IMAGES = {
    "lapse": LAPSE,
    "transmission": "linuxserver/transmission",
    "tailscale": "tailscale/tailscale",
}
APPS = {"lapse": ("lapse",), "transmission": ("transmission", "tailscale")}
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"


def pin(compose, name):
    repo = re.escape(IMAGES[name])
    matches = re.findall(r"^ *image: +(" + repo + r"[:@]\S+) *$", compose, re.M)
    if len(matches) != 1:
        raise ValueError(f"Expected one {name} image")
    match = re.fullmatch(repo + rf":v?({VERSION})@sha256:[0-9a-f]{{64}}", matches[0])
    if not match:
        raise ValueError(f"Invalid tag or missing SHA-256 for {name}")
    return matches[0], match[1]


def digest(ref):
    raw = subprocess.check_output(
        ["docker", "buildx", "imagetools", "inspect", "--raw", ref], timeout=60
    )
    platforms = [item.get("platform", {}) for item in json.loads(raw)["manifests"]]
    if not {"amd64", "arm64"} <= {p.get("architecture") for p in platforms if p.get("os") == "linux"}:
        raise ValueError(f"Missing Linux amd64 or arm64 build for {ref}")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def latest_release():
    request = Request(RELEASE)
    if token := os.getenv("GITHUB_TOKEN"):
        request.add_unredirected_header("Authorization", f"Bearer {token}")

    for attempt in range(2):
        try:
            with urlopen(request, timeout=20) as response:
                return json.load(response)
        except HTTPError as error:
            remaining = error.headers.get("X-RateLimit-Remaining")
            reset = error.headers.get("X-RateLimit-Reset")
            retry = error.headers.get("Retry-After")
            print(f"GitHub API {error.code}, remaining={remaining}, reset={reset}, retry-after={retry}", flush=True)
            limited = error.code == 429 or (error.code == 403 and (remaining == "0" or retry))
            if attempt or not (limited or error.code in (500, 502, 503, 504)):
                raise
            delay = int(retry or 1)
            if remaining == "0" and reset:
                delay = max(delay, int(reset) - int(time.time()) + 1)
            elif limited and not retry:
                delay = 60
            if delay > 60:
                raise
            time.sleep(delay)


def upstream(name):
    if name == "lapse":
        release = latest_release()
        tag = release["tag_name"]
        if release["draft"] or release["prerelease"] or not re.fullmatch("v" + VERSION, tag):
            raise ValueError("Expected a stable LAPSE release")
        ref = f"{LAPSE}:{tag[1:]}"
        return ref + "@" + digest(ref)

    with urlopen(f"{UMBREL}/{name}/docker-compose.yml", timeout=20) as response:
        ref, _ = pin(response.read().decode(), name)
    if digest(ref) != ref.split("@")[1]:
        raise ValueError(f"Unexpected image digest for {name}")
    return ref


def update(app, compose, manifest, candidates):
    versions = {}
    original = compose
    for name in APPS[app]:
        old, before = pin(compose, name)
        new, after = pin("image: " + candidates[name], name)
        current, target = [tuple(map(int, v.split("."))) for v in (before, after)]
        if target < current or target[0] != current[0]:
            raise ValueError(f"Review {name} {before} → {after} manually")
        if name == "lapse" and before == after and new != old:
            raise ValueError("Review republished LAPSE tag manually")
        versions[name] = after
        compose = compose.replace(old, new)

    if compose == original:
        return compose, manifest

    # A VPN-only update must also show up in Umbrel.
    match = re.search(rf'^version: "({VERSION})(?:-patch\.([0-9]+))?"$', manifest, re.M)
    version = versions[app]
    if not match:
        raise ValueError("Unexpected package version")
    if version == match[1]:
        version += f"-patch.{int(match[2] or 0) + 1}"
    notes = " · ".join(f"{'LAPSE' if k == 'lapse' else k.title()} {v}" for k, v in versions.items())
    for key, value in (("version", version), ("releaseNotes", notes)):
        manifest, count = re.subn(rf'^{key}: "[^"\n]*"$', f'{key}: "{value}"', manifest, flags=re.M)
        if count != 1:
            raise ValueError(f"Expected one quoted {key}")
    return compose, manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    candidates = {name: upstream(name) for name in IMAGES}
    changes = {}
    for app in APPS:
        folder = ROOT / f"provin-{app}"
        paths = [folder / f for f in ("docker-compose.yml", "umbrel-app.yml")]
        current = tuple(p.read_text() for p in paths)
        result = update(app, *current, candidates)
        print(app, "update available" if result != current else "up to date")
        if result != current:
            changes.update(zip(paths, result))
    if not args.dry_run:
        for path, content in changes.items():
            path.write_text(content)
