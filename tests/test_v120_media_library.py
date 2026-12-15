"""
Unit & Integration Tests for Telegram Most v1.2.0 Sprint 1:
MediaLibraryService (indexer, blake2s 8-char token protocol, Path Traversal Guard,
natural sorting, pagination, ConfigManager media_library settings, and Telegram UI builder).
100% Zero-Mock real filesystem tests using temporary directory trees.
"""

import os
import tempfile
import unittest
from pathlib import Path

from src.config_manager import ConfigManager, DEFAULT_CONFIG
from src.services.media_library import MediaLibraryService, MediaNode


class TestConfigManagerMediaLibrary(unittest.TestCase):
    """Tests media_library defaults, persistence, and migration in ConfigManager."""

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.cm = ConfigManager(custom_base_dir=self.tmp_dir.name)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_default_media_library_config(self):
        """Verifies default media_library roots, extensions, items_per_page, and fullscreen_on_launch."""
        ml = self.cm.get_media_library_config()
        self.assertTrue(ml["enabled"])
        self.assertEqual(
            ml["directories"],
            [str(Path.home() / "Videos"), str(Path.home() / "Downloads")],
        )
        self.assertEqual(
            ml["allowed_extensions"],
            [".mkv", ".mp4", ".avi", ".ts", ".m4v", ".mov"],
        )
        self.assertEqual(ml["items_per_page"], 6)
        self.assertTrue(ml["fullscreen_on_launch"])

    def test_update_and_reload_media_library_config(self):
        """Verifies updating and persisting media_library settings across ConfigManager reloads."""
        custom_dirs = [str(Path(self.tmp_dir.name) / "Movies")]
        ok = self.cm.update_media_library_config(
            {
                "directories": custom_dirs,
                "items_per_page": 4,
                "fullscreen_on_launch": False,
            }
        )
        self.assertTrue(ok)

        cm2 = ConfigManager(custom_base_dir=self.tmp_dir.name)
        ml2 = cm2.get_media_library_config()
        self.assertEqual(ml2["directories"], custom_dirs)
        self.assertEqual(ml2["items_per_page"], 4)
        self.assertFalse(ml2["fullscreen_on_launch"])


class TestMediaLibraryServiceCore(unittest.TestCase):
    """100% Zero-Mock filesystem tests for MediaLibraryService."""

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.tmp_dir.name).resolve()

        # Root 1: Movies & Series
        self.movies_root = self.base_path / "Фильмы"
        self.movies_root.mkdir(parents=True, exist_ok=True)

        # Create folders and files inside movies_root
        (self.movies_root / "Сериалы").mkdir()
        (self.movies_root / "Фильмы 2026").mkdir()
        (self.movies_root / ".hidden_folder").mkdir()

        # Movies in root
        (self.movies_root / "Интерстеллар (2014).mkv").write_bytes(b"MKV_DATA_1")
        (self.movies_root / "Начало (2010).mp4").write_bytes(b"MP4_DATA_2")
        (self.movies_root / "Джентльмены (2020).avi").write_bytes(b"AVI_DATA_3")
        (self.movies_root / "readme.txt").write_text("should be ignored", encoding="utf-8")
        (self.movies_root / "cover.jpg").write_bytes(b"JPG_IGNORED")
        (self.movies_root / ".DS_Store").write_bytes(b"HIDDEN_IGNORED")

        # Nested series with natural episode numbers (1, 2, 10)
        self.series_dir = self.movies_root / "Сериалы" / "Slow Horses" / "Сезон 6"
        self.series_dir.mkdir(parents=True, exist_ok=True)
        for ep_num in [10, 2, 1]:
            (self.series_dir / f"Эпизод {ep_num} - Секретный материал.mkv").write_bytes(b"EP_DATA")

        # Outside secret folder (for Path Traversal testing)
        self.outside_dir = self.base_path / "PrivateSecrets"
        self.outside_dir.mkdir(parents=True, exist_ok=True)
        self.outside_file = self.outside_dir / "secret_video.mkv"
        self.outside_file.write_bytes(b"SECRET_MKV")

        # Service configured with one non-existent root and one real root
        self.non_existent_root = str(self.base_path / "NonExistentDrive_Z")
        self.service = MediaLibraryService(
            directories=[self.non_existent_root, str(self.movies_root)],
            allowed_extensions=[".mkv", ".mp4", ".avi", ".ts", ".m4v", ".mov"],
            items_per_page=6,
            fullscreen_on_launch=True,
        )

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_auto_skips_nonexistent_roots(self):
        """Verifies non-existent roots are silently skipped and only valid roots are returned."""
        roots = self.service.get_valid_roots()
        self.assertEqual(len(roots), 1)
        self.assertEqual(roots[0], self.movies_root)

    def test_path_traversal_guard_blocks_outside_paths_and_dotdot(self):
        """Verifies strict Path(candidate).resolve(strict=True).is_relative_to(root) protection."""
        # Inside root -> allowed
        ok, resolved, root = self.service.is_path_allowed(self.series_dir)
        self.assertTrue(ok)
        self.assertEqual(resolved, self.series_dir)
        self.assertEqual(root, self.movies_root)

        # Outside root -> blocked
        ok_out, _, _ = self.service.is_path_allowed(self.outside_dir)
        self.assertFalse(ok_out)

        ok_file_out, _, _ = self.service.is_path_allowed(self.outside_file)
        self.assertFalse(ok_file_out)

        # Traversal via '..' from inside root to outside -> blocked
        traversal_path = self.movies_root / ".." / "PrivateSecrets"
        ok_trav, _, _ = self.service.is_path_allowed(traversal_path)
        self.assertFalse(ok_trav)
        with self.assertRaises(PermissionError):
            self.service.list_directory_nodes(traversal_path)

    def test_symlink_escape_blocked(self):
        """Verifies symlinks inside an allowed directory pointing outside the root are ignored and blocked."""
        symlink_path = self.movies_root / "escape_link.mkv"
        try:
            os.symlink(self.outside_file, symlink_path)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks not supported in this environment")

        # Direct check must reject the resolved target outside root
        ok, _, _ = self.service.is_path_allowed(symlink_path)
        self.assertFalse(ok)

        # Directory scan must skip the escaping symlink
        self.service.clear_cache()
        nodes = self.service.list_directory_nodes(self.movies_root)
        names = [n.name for n in nodes]
        self.assertNotIn("escape_link.mkv", names)

    def test_directory_listing_filters_extensions_and_sorts_naturally(self):
        """Verifies folders come first, non-video files/hidden files are excluded, and episodes sort naturally."""
        root_nodes = self.service.list_directory_nodes(self.movies_root)
        names = [n.name for n in root_nodes]
        self.assertEqual(
            names,
            [
                "Сериалы",
                "Фильмы 2026",
                "Джентльмены (2020).avi",
                "Интерстеллар (2014).mkv",
                "Начало (2010).mp4",
            ],
        )
        self.assertTrue(root_nodes[0].is_dir)
        self.assertTrue(root_nodes[1].is_dir)
        self.assertFalse(root_nodes[2].is_dir)

        # Check natural sorting in Season 6 (1, 2, 10 instead of 1, 10, 2)
        ep_nodes = self.service.list_directory_nodes(self.series_dir)
        ep_names = [n.name for n in ep_nodes]
        self.assertEqual(
            ep_names,
            [
                "Эпизод 1 - Секретный материал.mkv",
                "Эпизод 2 - Секретный материал.mkv",
                "Эпизод 10 - Секретный материал.mkv",
            ],
        )

    def test_blake2s_8char_token_indexing_and_callback_data_under_64_bytes(self):
        """Verifies 8-char deterministic blake2s tokens and ensures all callback_data <= 24 bytes."""
        deep_dir = (
            self.movies_root
            / "Очень Длинное Название Папки Сериала На Русском Языке 2026"
            / "Сезон 01 Полный Дубляж UltraHD"
        )
        deep_dir.mkdir(parents=True, exist_ok=True)
        long_file = (
            deep_dir
            / "Серия_01_Сверхдлинное_название_эпизода_с_кириллицей_BDRip_2160p_HDR10.mkv"
        )
        long_file.write_bytes(b"MKV")

        nodes = self.service.list_directory_nodes(deep_dir)
        self.assertEqual(len(nodes), 1)
        file_node = nodes[0]

        self.assertEqual(len(file_node.node_id), 8)
        int(file_node.node_id, 16)

        resolved_node = self.service.resolve_node(file_node.node_id)
        self.assertIsNotNone(resolved_node)
        self.assertEqual(resolved_node.path, long_file.resolve())

        dir_token = self.service.compute_node_id(deep_dir.resolve())
        text, markup = self.service.build_directory_view(node_id=dir_token, page=1)
        self.assertIn("Сезон 01", text)
        for row in markup["inline_keyboard"]:
            for btn in row:
                cb_bytes = len(btn["callback_data"].encode("utf-8"))
                self.assertLessEqual(
                    cb_bytes,
                    24,
                    f"callback_data '{btn['callback_data']}' exceeded 24 bytes ({cb_bytes}B)",
                )
                self.assertLessEqual(cb_bytes, 64)

    def test_pagination_across_multiple_pages(self):
        """Verifies pagination math, page clamping, and navigation buttons."""
        many_dir = self.movies_root / "Фильмы 2026"
        for i in range(1, 15):  # 14 movies, 6 per page -> 3 pages (6, 6, 2)
            (many_dir / f"Фильм_{i:02d}.mkv").write_bytes(b"DATA")

        self.service.clear_cache()
        dir_nodes = self.service.list_directory_nodes(self.movies_root)
        films2026_node = [n for n in dir_nodes if n.name == "Фильмы 2026"][0]

        text_p1, markup_p1 = self.service.build_directory_view(
            node_id=films2026_node.node_id, page=1
        )
        self.assertIn("(Стр. 1/3)", text_p1)
        rows_p1 = markup_p1["inline_keyboard"]
        self.assertEqual(len(rows_p1), 9)
        nav_p1 = rows_p1[6]
        self.assertEqual(len(nav_p1), 2)
        self.assertEqual(nav_p1[0]["text"], "1 / 3")
        self.assertEqual(nav_p1[1]["callback_data"], f"med:d:{films2026_node.node_id}:2")

        text_p2, markup_p2 = self.service.build_directory_view(
            node_id=films2026_node.node_id, page=2
        )
        self.assertIn("(Стр. 2/3)", text_p2)
        nav_p2 = markup_p2["inline_keyboard"][6]
        self.assertEqual(len(nav_p2), 3)
        self.assertEqual(nav_p2[0]["callback_data"], f"med:d:{films2026_node.node_id}:1")
        self.assertEqual(nav_p2[1]["text"], "2 / 3")
        self.assertEqual(nav_p2[2]["callback_data"], f"med:d:{films2026_node.node_id}:3")

        text_p3, markup_p3 = self.service.build_directory_view(
            node_id=films2026_node.node_id, page=3
        )
        self.assertIn("(Стр. 3/3)", text_p3)
        rows_p3 = markup_p3["inline_keyboard"]
        self.assertEqual(len(rows_p3), 5)


if __name__ == "__main__":
    unittest.main()


    def test_add_and_remove_directory_and_management_menus(self):
        """Verifies adding, removing, and building interactive management menus."""
        service = MediaLibraryService(directories=[self.tmp_dir.name])
        self.assertEqual(len(service.raw_directories), 1)

        # Add
        sub_dir = Path(self.tmp_dir.name) / "NewFolder"
        sub_dir.mkdir()
        ok = service.add_directory(sub_dir)
        self.assertTrue(ok)
        self.assertEqual(len(service.raw_directories), 2)

        # Add duplicate
        self.assertFalse(service.add_directory(sub_dir))

        # Build Add Menu
        text_add, markup_add = service.build_add_menu()
        self.assertIn("Добавление папки", text_add)
        self.assertTrue(any(row[0]["callback_data"] == "med:r:1" for row in markup_add["inline_keyboard"]))

        # Build Remove Menu
        text_rem, markup_rem = service.build_remove_menu()
        self.assertIn("Удаление каталога", text_rem)
        self.assertEqual(len(markup_rem["inline_keyboard"]), 3) # 2 dirs + 1 back row

        # Remove
        rem_ok = service.remove_directory(sub_dir)
        self.assertTrue(rem_ok)
        self.assertEqual(len(service.raw_directories), 1)
