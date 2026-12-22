import json
import tempfile
import unittest
from pathlib import Path

from automator.backend import set_backend
from automator.backend.memory import MemoryBackend
from automator.capture import getwindowimage
from automator.config import loadsettings
from automator.delays import DelayQueue
from automator.image import discardimage, loadsavedimages, saveimage
from automator.inputctl import bezier_points, mouseclick
from automator.search import imagesearch
from tests.helpers import blit, solid


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class SettingsAndInputTests(unittest.TestCase):
    def tearDown(self):
        set_backend(None)

    def test_load_settings_file_and_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "a.json").write_text(
                json.dumps({"delay_min_ms": 10, "maxbadpixels": 2}),
                encoding="utf-8",
            )
            (folder / "b.json").write_text(
                json.dumps({"dry_run": True, "saved_images_dir": "needles"}),
                encoding="utf-8",
            )
            merged = loadsettings(str(folder))
            self.assertEqual(merged["delay_min_ms"], 10)
            self.assertEqual(merged["maxbadpixels"], 2)
            self.assertTrue(merged["dry_run"])
            self.assertEqual(merged["saved_images_dir"], "needles")
            single = loadsettings(str(folder / "a.json"))
            self.assertEqual(single["delay_min_ms"], 10)
            self.assertEqual(single["coordspace"], "window")

    def test_settings_reject_cases_and_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text(json.dumps({"cases": [], "dry_run": True}), encoding="utf-8")
            with self.assertRaises(ValueError):
                loadsettings(str(path))

    def test_delay_queue_fires_when_counter_expires(self):
        clock = FakeClock()
        queue = DelayQueue(clock=clock)
        queue.schedule(100, "first")
        queue.schedule(250, "second")
        self.assertEqual(queue.pop_due(), [])
        clock.now = 100
        self.assertEqual(queue.pop_due(), ["first"])
        clock.now = 249
        self.assertEqual(queue.pop_due(), [])
        clock.now = 250
        self.assertEqual(queue.pop_due(), ["second"])
        self.assertEqual(queue.pending(), 0)

    def test_library_capture_search_and_click(self):
        backend = MemoryBackend()
        set_backend(backend)
        frame = solid(8, 8, (0, 0, 0))
        needle = solid(2, 2, (12, 34, 56))
        blit(frame, needle, 4, 5)
        backend.set_window_image(frame, {"title": "demo"})

        with tempfile.TemporaryDirectory() as tmp:
            saved_dir = Path(tmp) / "saved_images"
            saved_dir.mkdir()
            saveimage(needle, str(saved_dir / "mark.png"))
            saved = loadsavedimages(str(saved_dir))
            captured = getwindowimage({"title": "demo"})
            try:
                matches = imagesearch(captured, saved["mark"], maxfindingstobreak=1)
                self.assertEqual(matches, {1: "4,5"})
                mouseclick("left", 4, 5, coordspace="window", hold_ms=0)
                kinds = [event[0] for event in backend.events]
                self.assertIn("mouse", kinds)
            finally:
                discardimage(captured)
                discardimage(saved["mark"])

        discardimage(frame)
        discardimage(needle)

    def test_bezier_path_keeps_endpoints(self):
        path = bezier_points((1, 1), (40, 20), steps=12, arch=8, speed="easeinout", jitter=0)
        self.assertEqual(path[0], (1, 1))
        self.assertEqual(path[-1], (40, 20))
        self.assertGreater(len(path), 2)


if __name__ == "__main__":
    unittest.main()
