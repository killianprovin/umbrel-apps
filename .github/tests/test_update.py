import hashlib
import json
import unittest
from io import BytesIO
from unittest.mock import call, patch
from urllib.error import HTTPError

from update import APPS, IMAGES, ROOT, digest, latest_release, main, pin, update, upstream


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
        self.assertEqual(manifest, 'version: "2.4.0"\nreleaseNotes: "Updated LAPSE from 2.3.4 to '
                         '[2.4.0](https://github.com/Schwponaco-org/lapse/releases/tag/v2.4.0)."\n')

    def test_vpn_or_reviewed_rebuild(self):
        for key in ("transmission", "tailscale"):
            _, manifest = self.sample("transmission", **{key: image(key, "2.3.4", "b")})
            self.assertIn('version: "2.3.4-patch.1"', manifest)
            self.assertIn(f"Refreshed the {key.title()} image", manifest)
        compose, manifest = self.sample("transmission", tailscale=image("tailscale", "2.4.0"))
        candidates = dict(transmission=image("transmission", "2.3.4"), tailscale=image("tailscale", "2.4.1"))
        compose, manifest = update("transmission", compose, manifest, candidates)
        self.assertIn('version: "2.3.4-patch.2"', manifest)
        self.assertIn("Transmission remains at 2.3.4.", manifest)
        self.assertIn("https://github.com/tailscale/tailscale/releases/tag/v2.4.1", manifest)
        candidates["transmission"] = image("transmission", "2.3.5")
        _, manifest = update("transmission", compose, manifest, candidates)
        self.assertIn('version: "2.3.5"', manifest)
        self.assertIn("https://github.com/transmission/transmission/releases/tag/2.3.5", manifest)
        self.assertIn("Tailscale remains at 2.4.1.", manifest)

    @patch("pathlib.Path.write_text")
    @patch("update.upstream")
    def test_select_app(self, source, write):
        def candidate(name):
            app = "lapse" if name == "lapse" else "transmission"
            compose = (ROOT / f"provin-{app}/docker-compose.yml").read_text()
            return image(name, pin(compose, name)[1].split(".")[0] + ".9999.1")

        source.side_effect = candidate
        for app, names in APPS.items():
            main(["--dry-run", "--app", app])
            self.assertEqual(source.call_args_list, [call(name) for name in names])
            source.reset_mock()
        write.assert_not_called()
        main([])
        self.assertEqual(source.call_args_list, [call(name) for name in IMAGES])
        self.assertEqual(write.call_count, 4)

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
        fetch.side_effect = [HTTPError("url", 403, "Forbidden", {"Retry-After": "5"}, None) for _ in range(2)]
        with self.assertRaises(HTTPError):
            latest_release()
        sleep.assert_called_once_with(5)
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(fetch.call_args.args[0].get_header("Authorization"), "Bearer test")

    @patch("update.time.sleep")
    @patch("update.urlopen")
    def test_forbidden(self, fetch, sleep):
        for headers in ({}, {"Retry-After": "61"}):
            fetch.side_effect = HTTPError("url", 403, "Forbidden", headers, None)
            with self.assertRaises(HTTPError):
                latest_release()
        sleep.assert_not_called()
        error = HTTPError("url", 403, "Forbidden", {}, BytesIO(b"secondary rate limit"))
        fetch.side_effect = [error, BytesIO(b"{}")]
        self.assertEqual(latest_release(), {})
        self.assertTrue(error.closed)
        sleep.assert_called_once_with(60)

    @patch.dict("os.environ", GITHUB_TOKEN="test")
    @patch("update.time.sleep")
    @patch("update.urlopen")
    @patch("update.digest")
    def test_umbrel_retry(self, checksum, fetch, sleep):
        ref = image("tailscale", "2.4.0")
        checksum.return_value = ref.split("@")[1]
        fetch.side_effect = [TimeoutError(), BytesIO(f"image: {ref}".encode())]
        self.assertEqual(upstream("tailscale"), ref)
        sleep.assert_called_once_with(1)
        self.assertIsNone(fetch.call_args.args[0].get_header("Authorization"))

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
