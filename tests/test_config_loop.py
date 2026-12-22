import json
import tempfile
import unittest
from pathlib import Path

from automator.backend import set_backend
from automator.backend.memory import MemoryBackend
from automator.config import load_config
from automator.delays import DelayQueue
from automator.image import discardimage, saveimage
from automator.inputctl import bezier_points
from automator.loop import run_loop
from tests.helpers import blit, paint, solid


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class ConfigDelayLoopTests(unittest.TestCase):
    def tearDown(self):
        set_backend(None)

    def test_load_config_file_and_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "a.json").write_text(
                json.dumps({"cases": [{"name": "one"}], "loop": {"max_iterations": 2}}),
                encoding="utf-8",
            )
            (folder / "b.json").write_text(
                json.dumps({"cases": [{"name": "two"}], "dry_run": True}),
                encoding="utf-8",
            )
            merged = load_config(str(folder))
            self.assertEqual([c["name"] for c in merged["cases"]], ["one", "two"])
            self.assertTrue(merged["dry_run"])
            single = load_config(str(folder / "a.json"))
            self.assertEqual(single["loop"]["max_iterations"], 2)
            self.assertEqual(single["capture"]["mode"], "window")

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

    def test_loop_compares_acts_and_discards_frame(self):
        backend = MemoryBackend()
        set_backend(backend)
        frame = solid(8, 8, (0, 0, 0))
        paint(frame, 1, 1, (255, 255, 255))
        needle = solid(2, 2, (12, 34, 56))
        blit(frame, needle, 4, 5)
        backend.set_window_image(frame, {"title": "demo"})

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            saved = root / "saved_images"
            saved.mkdir()
            saveimage(needle, str(saved / "mark.png"))
            config_path = root / "run.json"
            config_path.write_text(
                json.dumps(
                    {
                        "saved_images_dir": str(saved),
                        "reload_while_running": False,
                        "dry_run": False,
                        "coordspace": "window",
                        "capture": {"mode": "window", "target": {"title": "demo"}},
                        "loop": {"interval_ms": 0, "max_iterations": 1},
                        "cases": [
                            {
                                "name": "mark",
                                "when": {"type": "imagesearch", "needle": "saved:mark"},
                                "then": [
                                    {"action": "click", "at": "match", "bezier": False},
                                    {
                                        "action": "schedule",
                                        "after_ms": 0,
                                        "then": [{"action": "log", "message": "delayed"}],
                                    },
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            ctx = run_loop(str(config_path))
            self.assertEqual(ctx.iteration, 1)
            self.assertIsNone(ctx.frame)
            self.assertIn("delayed", ctx.log)
            kinds = [event[0] for event in backend.events]
            self.assertIn("mouse", kinds)
            discardimage(ctx.saved["mark"])

        discardimage(frame)
        discardimage(needle)

    def test_bezier_path_keeps_endpoints(self):
        path = bezier_points((1, 1), (40, 20), steps=12, arch=8, speed="easeinout", jitter=0)
        self.assertEqual(path[0], (1, 1))
        self.assertEqual(path[-1], (40, 20))
        self.assertGreater(len(path), 2)


if __name__ == "__main__":
    unittest.main()
