import tempfile
import unittest
from pathlib import Path

from automator.image import (
    cropimage,
    discardimage,
    getpixel,
    imagegetheight,
    imagegetwidth,
    loadimage,
    loadsavedimages,
    saveimage,
)
from tests.helpers import paint, solid


class ImageApiTests(unittest.TestCase):
    def test_one_based_pixels_and_default_origin(self):
        image = solid(3, 2, (0, 0, 0))
        paint(image, 1, 1, (10, 20, 30))
        paint(image, 2, 1, (40, 50, 60))
        paint(image, 3, 2, (70, 80, 90))
        self.assertEqual(getpixel(image), "10,20,30")
        self.assertEqual(getpixel(image, 1, 1), "10,20,30")
        self.assertEqual(getpixel(image, 2, 1), "40,50,60")
        self.assertEqual(getpixel(image, 3, 2), "70,80,90")
        self.assertEqual(imagegetwidth(image), 3)
        self.assertEqual(imagegetheight(image), 2)
        with self.assertRaises(IndexError):
            getpixel(image, 0, 1)
        discardimage(image)

    def test_crop_copies_region(self):
        image = solid(4, 4, (1, 1, 1))
        paint(image, 2, 3, (9, 8, 7))
        crop = cropimage(image, 2, 3, 2, 2)
        self.assertEqual(imagegetwidth(crop), 2)
        self.assertEqual(imagegetheight(crop), 2)
        self.assertEqual(getpixel(crop, 1, 1), "9,8,7")
        paint(crop, 1, 1, (0, 0, 0))
        self.assertEqual(getpixel(image, 2, 3), "9,8,7")
        discardimage(crop)
        discardimage(image)

    def test_discard_releases_memory(self):
        image = solid(2, 2, (5, 5, 5))
        discardimage(image)
        self.assertTrue(image.discarded)
        self.assertIsNone(image.data)
        with self.assertRaises(RuntimeError):
            getpixel(image, 1, 1)
        discardimage(image)

    def test_save_and_load_roundtrip(self):
        image = solid(3, 2, (11, 22, 33))
        paint(image, 3, 2, (200, 10, 10))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tile.png"
            saveimage(image, str(path))
            loaded = loadimage(str(path))
            self.assertEqual(getpixel(loaded, 1, 1), "11,22,33")
            self.assertEqual(getpixel(loaded, 3, 2), "200,10,10")
            catalog = loadsavedimages(tmp)
            self.assertIn("tile", catalog)
            discardimage(loaded)
            discardimage(catalog["tile"])
        discardimage(image)


if __name__ == "__main__":
    unittest.main()
