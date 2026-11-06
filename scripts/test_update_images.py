import json
from pathlib import Path
import tempfile
import unittest

from update_images import update_images


class UpdateImagesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "Kustomization"
        self.original = {
            "resources": ["keep.yaml"],
            "images": [
                {"name": "board-app-backend", "newName": "gon22/board-app-backend", "newTag": "old"},
                {"name": "board-app-frontend", "newName": "gon22/board-app-frontend", "newTag": "old"},
            ],
        }
        self.path.write_text(json.dumps(self.original))

    def test_both_tags_change_and_other_settings_survive(self):
        tag = "sha-" + "a" * 40
        self.assertTrue(update_images(self.path, tag))
        result = json.loads(self.path.read_text())
        self.assertEqual([image["newTag"] for image in result["images"]], [tag, tag])
        self.assertEqual(result["resources"], ["keep.yaml"])
        self.assertFalse(update_images(self.path, tag))

    def test_bad_tags_leave_file_untouched(self):
        before = self.path.read_bytes()
        for tag in ["latest", "sha-abc", "sha-" + "A" * 40, "sha-" + "g" * 40]:
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                update_images(self.path, tag)
            self.assertEqual(self.path.read_bytes(), before)

    def test_partial_or_unexpected_image_list_is_rejected(self):
        self.original["images"].pop()
        self.path.write_text(json.dumps(self.original))
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            update_images(self.path, "sha-" + "b" * 40)
        self.assertEqual(self.path.read_bytes(), before)

    def test_unexpected_owner_leaves_file_untouched(self):
        self.original["images"][1]["newName"] = "other/board-app-frontend"
        self.path.write_text(json.dumps(self.original))
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            update_images(self.path, "sha-" + "c" * 40)
        self.assertEqual(self.path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
