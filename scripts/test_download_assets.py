"""Offline checks, including Pillow verification of the downloaded animations.

Run after fetching the media: python -m unittest scripts.test_download_assets
"""
from contextlib import redirect_stdout
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

if __package__:
    from . import download_assets as dl
else:
    import download_assets as dl


class DownloaderTests(unittest.TestCase):
    def test_matching_detail_media_only(self):
        html = r'''
            /media/naiwa/naiwa-44-poster.webp
            /media/naiwa/nw53-copy.gif
            https://other.example/media/naiwa/nw44-copy.gif
            https:\/\/naiwahub.com\/media\/naiwa\/nw44-view.webp
            http://naiwahub.com/media/naiwa/nw44-clean-f5c0-copy.gif
            /media/naiwa/nw44-clean-f5c0-copy.gif
        '''
        with patch.object(dl, "fetch", return_value=html.encode()):
            self.assertEqual(list(dl.candidates("naiwa-44", "", "")), [
                dl.MEDIA + "nw44-clean-f5c0-copy.gif", dl.MEDIA + "nw44-view.webp"])

    def test_zip_rejects_escape_before_writing(self):
        with TemporaryDirectory() as folder:
            buf = BytesIO()
            with ZipFile(buf, "w") as archive:
                archive.writestr("frog/valid", b"ok")
                archive.writestr("../invalid", b"bad")
            with self.assertRaises(ValueError):
                dl.extract_kit(buf.getvalue(), Path(folder) / "kit", False)
            self.assertFalse(list(Path(folder).iterdir()))

    def test_damage_repaired_without_network(self):
        with TemporaryDirectory() as folder:
            buf = BytesIO()
            with ZipFile(buf, "w") as archive:
                archive.writestr("frog/valid", b"ok")
            path = Path(folder) / "kit"
            dl.extract_kit(buf.getvalue(), path, False)
            (path / "frog/valid").write_bytes(b"xx")
            dl.extract_kit(buf.getvalue(), path, False)
            self.assertEqual((path / "frog/valid").read_bytes(), b"ok")

    def test_fallback_skip_and_failed_force(self):
        source = dl.ASSETS / "memes" / "calm_down.webp"
        if not source.exists():
            self.skipTest("requires downloaded WebP sample")
        sample = source.read_bytes()
        with TemporaryDirectory() as folder, patch.object(dl, "ASSETS", Path(folder)), \
                patch.object(dl, "fetch") as fetch, redirect_stdout(StringIO()) as log:
            fetch.side_effect = [OSError("missing GIF"), b"", sample]
            args = ("demo", "naiwa-44", "nw44-copy.gif", "")
            self.assertTrue(dl.meme(*args, False))
            self.assertEqual(fetch.call_args_list[0].args[0], dl.MEDIA + "nw44-copy.gif")
            self.assertIn("demo.gif", log.getvalue())
            fetch.reset_mock()
            self.assertTrue(dl.meme(*args, False))
            fetch.assert_not_called()
            fetch.side_effect = None
            fetch.return_value = b"<html>no image</html>"
            self.assertFalse(dl.meme(*args, True))
            self.assertFalse((Path(folder) / "memes/demo.gif").exists())
            self.assertEqual((Path(folder) / "memes/demo.webp").read_bytes(), sample)
            self.assertIn(dl.detail_page("naiwa-44"), log.getvalue())

    def test_real_assets_decode(self):
        from PIL import Image, ImageSequence

        seen = set()
        for name in dl.MEMES:
            with self.subTest(meme=name):
                choices = [dl.ASSETS / "memes" / (name + ext) for ext in (".gif", ".webp")]
                path = next((p for p in choices if p.is_file()), None)
                self.assertIsNotNone(path, "run python scripts/download_assets.py first")
                data = path.read_bytes()
                digest = sha256(data).digest()
                self.assertNotIn(digest, seen)
                seen.add(digest)
                with Image.open(path) as im:
                    self.assertGreater(im.n_frames, 1)
                    self.assertEqual(im.n_frames, dl.frame_count(data, path.suffix))
                    frames = [sha256(f.convert("RGBA").tobytes()).digest()
                              for f in ImageSequence.Iterator(im)]
                    self.assertEqual(im.n_frames, len(frames))
                    self.assertGreater(len(set(frames)), 1)
                    print(path.name, im.n_frames, "帧")


if __name__ == "__main__":
    unittest.main()
