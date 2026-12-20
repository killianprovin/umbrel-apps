import re
import unittest

from scripts.update import APP, IMAGES, image, update

compose = (APP / "docker-compose.yml").read_text()
manifest = (APP / "umbrel-app.yml").read_text()
sources = {app: compose for app in IMAGES}
pin, version = image(compose, IMAGES["transmission"])


class Updates(unittest.TestCase):
    def change(self, new):
        return update(compose, manifest, dict(sources, transmission="    image: " + new))

    def test_identical(self):
        self.assertEqual(update(compose, manifest, sources), (compose, manifest))

    def test_patch_and_digest(self):
        major, minor, patch = version
        newer = f"{major}.{minor}.{patch+1}"
        for tag in [newer, ".".join(map(str, version))]:
            new = "linuxserver/transmission:" + tag + "@sha256:" + "1" * 64
            changed, metadata = self.change(new)
            self.assertEqual(changed, compose.replace(pin, new))
            previous = re.search(r'^version: "(\d+\.\d+\.)(\d+)"', manifest, re.M)
            self.assertIn(f'version: "{previous[1]}{int(previous[2])+1}"', metadata)
            self.assertIn("Transmission " + tag, metadata)
            self.assertEqual(update(changed, metadata, dict(sources, transmission=changed)),
                             (changed, metadata))

    def test_reject_unsafe(self):
        for new in [pin.split("@")[0], pin + "\n    image: " + pin, pin + ";echo",
                    pin.replace("linuxserver/", "other/"),
                    re.sub(r":\d+\.", ":999.", pin), re.sub(r":\d+\.", ":0.", pin)]:
            with self.subTest(new=new), self.assertRaises(ValueError):
                self.change(new)
