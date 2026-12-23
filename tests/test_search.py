import unittest

from automator import (
    discardimage,
    imagesearch,
    imagesearchfindmostsimilar,
    imagesearchfindmostsimilar_details,
)
from tests.helpers import blit, paint, solid


class ImageSearchTests(unittest.TestCase):
    def tearDown(self):
        for image in getattr(self, "_images", []):
            discardimage(image)

    def keep(self, *images):
        self._images = list(images)
        return images

    def test_exact_match_returns_one_based_table(self):
        haystack = solid(20, 20, (0, 0, 0))
        needle = solid(3, 3, (255, 0, 0))
        blit(haystack, needle, 15, 15)
        self.keep(haystack, needle)
        matches = imagesearch(haystack, needle)
        self.assertEqual(matches, {1: "15,15"})

    def test_partial_match_maxbadpixels(self):
        haystack = solid(10, 10, (0, 0, 0))
        needle = solid(2, 2, (10, 20, 30))
        blit(haystack, needle, 4, 5)
        paint(haystack, 4, 5, (0, 0, 0))
        self.keep(haystack, needle)
        self.assertEqual(imagesearch(haystack, needle, maxbadpixels=0), {})
        self.assertEqual(imagesearch(haystack, needle, maxbadpixels=1), {1: "4,5"})

    def test_channel_variation_and_budget(self):
        haystack = solid(8, 8, (0, 0, 0))
        needle = solid(2, 1, (100, 100, 100))
        blit(haystack, needle, 3, 3)
        paint(haystack, 3, 3, (105, 100, 100))
        paint(haystack, 4, 3, (100, 108, 100))
        self.keep(haystack, needle)
        self.assertEqual(
            imagesearch(haystack, needle, variationR=10, variationG=10, variationB=10),
            {1: "3,3"},
        )
        self.assertEqual(
            imagesearch(
                haystack,
                needle,
                variationR=10,
                variationG=10,
                variationB=10,
                maxvariationedpixels=1,
                maxbadpixels=0,
            ),
            {},
        )
        allowed = imagesearch(
            haystack,
            needle,
            variationR=10,
            variationG=10,
            variationB=10,
            maxvariationedpixels=1,
            maxbadpixels=1,
        )
        self.assertIn("3,3", allowed.values())

    def test_transparent_colors(self):
        haystack = solid(6, 6, (1, 2, 3))
        needle = solid(2, 2, (9, 9, 9))
        paint(needle, 2, 2, (255, 0, 255))
        blit(haystack, needle, 2, 2)
        paint(haystack, 3, 3, (7, 7, 7))
        self.keep(haystack, needle)
        self.assertEqual(imagesearch(haystack, needle), {})
        self.assertEqual(
            imagesearch(haystack, needle, transsmall="255,0,255"),
            {1: "2,2"},
        )

        haystack2 = solid(6, 6, (1, 2, 3))
        needle2 = solid(2, 1, (4, 4, 4))
        paint(haystack2, 4, 4, (50, 50, 50))
        paint(haystack2, 5, 4, (4, 4, 4))
        self._images.extend([haystack2, needle2])
        self.assertEqual(
            imagesearch(haystack2, needle2, transbig="50,50,50"),
            {1: "4,4"},
        )
        self.assertEqual(imagesearch(haystack, needle, transsmall=[], transbig=[]), {})
        self.assertEqual(
            imagesearchfindmostsimilar(haystack, needle, transsmall="255,0,255"),
            {1: "2,2"},
        )

    def test_search_area_clamped_and_direction(self):
        haystack = solid(12, 8, (0, 0, 0))
        needle = solid(2, 2, (1, 2, 3))
        blit(haystack, needle, 2, 2)
        blit(haystack, needle, 9, 2)
        self.keep(haystack, needle)
        left_first = imagesearch(haystack, needle)
        self.assertEqual(left_first[1], "2,2")
        self.assertEqual(left_first[2], "9,2")
        right_first = imagesearch(haystack, needle, searchdirection="topright", maxfindingstobreak=1)
        self.assertEqual(right_first, {1: "9,2"})
        clamped = imagesearch(
            haystack,
            needle,
            bigimagesearchareastartx=0,
            bigimagesearchareastarty=-4,
            bigimagesearchareaendx=99,
            bigimagesearchareaendy=99,
            maxfindingstobreak=1,
        )
        self.assertEqual(clamped, {1: "2,2"})
        limited = imagesearch(
            haystack,
            needle,
            bigimagesearchareastartx=8,
            bigimagesearchareastarty=1,
            bigimagesearchareaendx=12,
            bigimagesearchareaendy=8,
        )
        self.assertEqual(limited, {1: "9,2"})

    def test_most_similar_keeps_fewest_bad_pixels(self):
        haystack = solid(10, 6, (0, 0, 0))
        needle = solid(2, 2, (8, 8, 8))
        blit(haystack, needle, 2, 2)
        paint(haystack, 2, 2, (0, 0, 0))
        blit(haystack, needle, 6, 2)
        self.keep(haystack, needle)
        details = imagesearchfindmostsimilar_details(haystack, needle)
        self.assertEqual(details["matches"], {1: "6,2"})
        self.assertEqual(details["badpixels"], 0)
        public = imagesearchfindmostsimilar(haystack, needle)
        self.assertEqual(public, {1: "6,2"})

    def test_most_similar_ignores_transparent_and_instant_stop(self):
        haystack = solid(20, 20, (3, 3, 3))
        needle = solid(15, 15, (9, 9, 9))
        # 23 matching pixels is 10% of 225 rounded as in the spec example.
        for i in range(23):
            paint(needle, (i % 15) + 1, (i // 15) + 1, (1, 2, 3))
        blit(haystack, needle, 1, 1)
        # A later perfect copy should not be required once 10% is reached at (1,1)
        # if the first candidate already has 23 matches... first candidate is the
        # solid 3,3,3 region, which matches 0 needle pixels except we painted 23
        # needle pixels to 1,2,3 and placed that needle at 1,1, so (1,1) has 225 matches.
        self.keep(haystack, needle)
        details = imagesearchfindmostsimilar_details(
            haystack,
            needle,
            minimalsimilaritytoinstantmatchPCT=10,
        )
        self.assertEqual(details["x"], 1)
        self.assertEqual(details["y"], 1)
        self.assertGreaterEqual(details["matched"], 23)
        self.assertEqual(details["candidates"], 1)

        haystack2 = solid(18, 16, (0, 0, 0))
        needle2 = solid(15, 15, (7, 7, 7))
        # Place a candidate with exactly 23 matching pixels at origin (1,1):
        # haystack stays black; paint 23 pixels of the needle color.
        for i in range(23):
            paint(haystack2, (i % 15) + 1, (i // 15) + 1, (7, 7, 7))
        details2 = imagesearchfindmostsimilar_details(
            haystack2,
            needle2,
            minimalsimilaritytoinstantmatchPCT=10,
        )
        self.assertEqual(details2["matched"], 23)
        self.assertEqual(details2["compared"], 225)
        self.assertEqual(details2["candidates"], 1)
        discardimage(haystack2)
        discardimage(needle2)

        haystack3 = solid(6, 4, (1, 1, 1))
        needle3 = solid(2, 1, (5, 5, 5))
        paint(needle3, 2, 1, (255, 0, 255))
        paint(haystack3, 3, 2, (5, 5, 5))
        paint(haystack3, 4, 2, (0, 9, 0))
        self._images.extend([haystack3, needle3])
        details3 = imagesearchfindmostsimilar_details(
            haystack3,
            needle3,
            transsmall=["255,0,255"],
        )
        self.assertEqual(details3["matches"], {1: "3,2"})
        self.assertEqual(details3["compared"], 1)
        self.assertEqual(details3["badpixels"], 0)

    def test_most_similar_maxfindingstobreak_counts_candidates(self):
        haystack = solid(8, 3, (0, 0, 0))
        needle = solid(1, 1, (4, 4, 4))
        paint(haystack, 8, 1, (4, 4, 4))
        self.keep(haystack, needle)
        details = imagesearchfindmostsimilar_details(
            haystack,
            needle,
            maxfindingstobreak=3,
        )
        self.assertEqual(details["candidates"], 3)
        self.assertNotEqual(details["matches"], {1: "8,1"})
        full = imagesearchfindmostsimilar_details(haystack, needle)
        self.assertEqual(full["matches"], {1: "8,1"})


if __name__ == "__main__":
    unittest.main()
