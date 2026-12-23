import ast
import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "screen_center_colors.py"
LIBRARY = ROOT / "automator.py"


def load_script():
    spec = importlib.util.spec_from_file_location("screen_center_colors", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules["screen_center_colors"] = module
    spec.loader.exec_module(module)
    return module


def top_level_names(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(node.name)
    return names


class ScreenCenterCropTests(unittest.TestCase):
    def test_file_contains_every_automator_function_and_no_local_import(self):
        source = SCRIPT.read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.extend(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.append(node.module.split(".")[0])
        self.assertNotIn("automator", imported)
        for line in source.splitlines():
            stripped = line.strip()
            self.assertFalse(stripped.startswith("import automator"))
            self.assertFalse(stripped.startswith("from automator"))

        missing = [name for name in top_level_names(LIBRARY) if name not in top_level_names(SCRIPT)]
        self.assertEqual(missing, [])
        self.assertIn("beginning", top_level_names(SCRIPT))
        self.assertIn("main_loop", top_level_names(SCRIPT))
        self.assertIn("main", top_level_names(SCRIPT))
        self.assertIn('SCRIPT_VERSION = "1.0.0"', source)
        self.assertIn('if __name__ == "__main__":', source)
        self.assertIn("raise SystemExit(main())", source)
        self.assertIn("MB_TOPMOST", source)
        self.assertIn("MB_SYSTEMMODAL", source)
        self.assertLess(source.find("1. BEGINNING"), source.find("2. MAIN LOOP"))
        self.assertLess(source.find("2. MAIN LOOP"), source.find("3. FUNCTIONS"))
        lines = source.splitlines()
        missing = [
            index + 1
            for index, line in enumerate(lines)
            if line.lstrip().startswith("def ") and "function version:" not in lines[index - 1]
        ]
        self.assertEqual(missing, [])

    def test_centered_half_crop_uses_one_based_edges(self):
        script = load_script()
        startx, starty, sizex, sizey = script.center_crop_box(100, 80)
        self.assertEqual((startx, starty, sizex, sizey), (26, 21, 50, 40))

        data = np.zeros((80, 100, 3), dtype=np.uint8)
        data[:, :] = (1, 1, 1)
        data[20, 25] = (10, 20, 30)
        data[59, 74] = (40, 50, 60)
        image = script.image_from_rgb(100, 80, data)
        crop = script.cropimage(image, startx, starty, sizex, sizey)
        try:
            self.assertEqual(script.imagegetwidth(crop), 50)
            self.assertEqual(script.imagegetheight(crop), 40)
            self.assertEqual(script.getpixel(crop, 1, 1), "10,20,30")
            self.assertEqual(script.getpixel(crop, 50, 40), "40,50,60")
        finally:
            script.discardimage(crop)
            script.discardimage(image)
        self.assertTrue(crop.discarded)
        self.assertTrue(image.discarded)

    def test_run_shows_crop_pixels_then_discards(self):
        script = load_script()
        data = np.zeros((80, 100, 3), dtype=np.uint8)
        data[:, :] = (1, 1, 1)
        data[20, 25] = (10, 20, 30)
        data[59, 74] = (40, 50, 60)
        backend = script.MemoryBackend()
        backend.set_screen_image(script.image_from_rgb(100, 80, data))
        script.set_backend(backend)
        shown = []
        discarded = []
        original_discard = script.discardimage

        def tracking_discard(image):
            discarded.append(image)
            original_discard(image)

        script.show_message_box = shown.append
        script.discardimage = tracking_discard
        try:
            script.beginning()
        finally:
            script.set_backend(None)
        self.assertEqual(len(shown), 1)
        self.assertIn("Crop first pixel (1,1): 10,20,30", shown[0])
        self.assertIn("Crop last pixel (50,40): 40,50,60", shown[0])
        self.assertEqual(len(discarded), 2)
        self.assertTrue(all(image is not None and image.discarded for image in discarded))
        self.assertFalse(backend.default_screen.discarded)

    def test_capture_failure_is_shown_and_is_not_silent(self):
        script = load_script()
        backend = script.MemoryBackend()
        script.set_backend(backend)
        shown = []
        script.show_message_box = lambda text, error=False: shown.append((text, error))
        original_platform = script.sys.platform
        script.sys.platform = "win32"
        try:
            status = script.main()
        finally:
            script.sys.platform = original_platform
            script.set_backend(None)
        self.assertEqual(status, 1)
        self.assertEqual(len(shown), 1)
        self.assertTrue(shown[0][1])
        self.assertIn("Screen center colors failed:", shown[0][0])
        self.assertIn("memory backend has no screen image", shown[0][0])


if __name__ == "__main__":
    unittest.main()
