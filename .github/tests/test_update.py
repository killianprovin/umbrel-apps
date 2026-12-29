import hashlib
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from update import APPS, IMAGES, ROOT, digest, latest_release, pin, update, upstream


def image(name, version, char="a"):
    tag = "v" + version if name == "tailscale" else version
    return f"{IMAGES[name]}:{tag}@sha256:" + char * 64


class Updates(unittest.TestCase):
    def sample(self, app, **changes):
        sources = {key: image(key, "2.3.4") for key in APPS[app]}
        compose = "\n".join(f"    image: {ref}" for ref in sources.values())
        manifest = 'version: "2.3.4"\nreleaseNotes: "Previous"\n'
        candidates = sources | changes
        result = update(app, compose, manifest, candidates)
        self.assertEqual(update(app, *result, candidates), result)
        return result

    def test_packages(self):
        for app, names in APPS.items():
            folder = ROOT / f"provin-{app}"
            compose = (folder / "docker-compose.yml").read_text()
            manifest = (folder / "umbrel-app.yml").read_text()
            versions = {key: pin(compose, key) for key in names}
            self.assertIn(f"id: {folder.name}\n", manifest)
            self.assertIn('version: "' + versions[app][1], manifest)
            for name in names:
                newer = {k: v[0] for k, v in versions.items()}
                major = versions[name][1].split(".")[0]
                newer[name] = image(name, major + ".9999.1")
                updated, metadata = update(app, compose, manifest, newer)
                self.assertEqual(updated, compose.replace(versions[name][0], newer[name]))
                self.assertNotEqual(manifest, metadata)
                self.assertEqual(update(app, updated, metadata, newer), (updated, metadata))

    def test_lapse(self):
        _, manifest = self.sample("lapse", lapse=image("lapse", "2.4.0"))
        self.assertEqual(manifest, 'version: "2.4.0"\nreleaseNotes: "LAPSE 2.4.0"\n')

    def test_vpn_or_reviewed_rebuild(self):
        for key in ("transmission", "tailscale"):
            _, manifest = self.sample("transmission", **{key: image(key, "2.3.4", "b")})
            self.assertIn('version: "2.3.4-patch.1"', manifest)
        compose, manifest = self.sample("transmission", tailscale=image("tailscale", "2.4.0"))
        candidates = dict(transmission=image("transmission", "2.3.4"), tailscale=image("tailscale", "2.4.1"))
        compose, manifest = update("transmission", compose, manifest, candidates)
        self.assertIn('version: "2.3.4-patch.2"', manifest)
        candidates["transmission"] = image("transmission", "2.3.5")
        _, manifest = update("transmission", compose, manifest, candidates)
        self.assertIn('version: "2.3.5"', manifest)
        self.assertIn("Transmission 2.3.5 · Tailscale 2.4.1", manifest)

    def test_unsafe_changes(self):
        ref = image("lapse", "2.3.5")
        for bad in (ref.split("@")[0], ref + ";echo", ref + "\n  image: " + ref,
                    ref.replace("schwponaco-org", "other"), image("lapse", "2.3.4", "b"),
                    image("lapse", "2.3.3"), image("lapse", "3.0.0"), image("lapse", "2.3.5-rc1")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.sample("lapse", lapse=bad)

    @patch("update.subprocess.check_output")
    def test_registry(self, inspect):
        def index(*arches):
            entries = [{"platform": {"os": "linux", "architecture": arch}} for arch in arches]
            return json.dumps({"manifests": entries}).encode()
        inspect.return_value = index("amd64")
        with self.assertRaises(ValueError):
            digest("test")
        inspect.return_value = index("amd64", "arm64", "unknown")
        self.assertEqual(digest("test"), "sha256:" + hashlib.sha256(inspect.return_value).hexdigest())

    @patch.dict("os.environ", GITHUB_TOKEN="test")
    @patch("update.time.sleep")
    @patch("update.urlopen")
    def test_rate_limit(self, fetch, sleep):
        error = HTTPError("https://api.github.com", 403, "rate limit", {"Retry-After": "5"}, None)
        fetch.side_effect = [error, error]
        with self.assertRaises(HTTPError):
            latest_release()
        sleep.assert_called_once_with(5)
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(fetch.call_args.args[0].get_header("Authorization"), "Bearer test")

    @patch("update.urlopen")
    @patch("update.digest")
    def test_sources(self, checksum, fetch):
        body = fetch.return_value.__enter__.return_value
        checksum.return_value = "sha256:" + "a" * 64
        body.read.return_value = b'{"tag_name":"v2.3.5","prerelease":false,"draft":false}'
        self.assertEqual(upstream("lapse"), image("lapse", "2.3.5"))
        body.read.return_value = b'{"tag_name":"v2.3.6","prerelease":true,"draft":false}'
        with self.assertRaises(ValueError):
            upstream("lapse")
        body.read.return_value = ("image: " + image("tailscale", "2.3.5")).encode()
        self.assertEqual(upstream("tailscale"), image("tailscale", "2.3.5"))
        checksum.return_value = "sha256:" + "b" * 64
        with self.assertRaises(ValueError):
            upstream("tailscale")
