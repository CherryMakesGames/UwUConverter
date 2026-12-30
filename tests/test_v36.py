import os
import pathlib
import tempfile
import threading
import unittest
from unittest.mock import patch

import batch_converter
import conversion_pool


class ParallelTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = pathlib.Path(temp.name) / "inputs"
        self.folder.mkdir()

    def files(self, count):
        for index in range(count):
            (self.folder / f"{index}.png").write_bytes(bytes(index + 1))

    def test_budget(self):
        for cpus, expected in [(None, 1), (1, 1), (3, 1), (7, 3), (12, 6)]:
            with patch.object(os, "process_cpu_count", return_value=cpus, create=True), \
                 patch.object(os, "sched_getaffinity", return_value=set(range(12)), create=True):
                self.assertEqual(conversion_pool.cpu_budget(), expected)

    @patch("conversion_pool.cpu_budget", return_value=2)
    def test_bound_and_coordinator(self, budget):
        self.files(8)
        coordinator = threading.get_ident()
        barrier = threading.Barrier(2, timeout=5)
        workers = set()
        progress = []

        def dispatch(source, target, category, fmt):
            workers.add(threading.get_ident())
            barrier.wait()
            target.write_bytes(b"ok")

        def report(data):
            self.assertEqual(threading.get_ident(), coordinator)
            if data["current_file"]:
                progress.append(data["processed"])

        with patch.object(batch_converter, "dispatch_conversion", dispatch):
            stats = batch_converter.batch_convert_folder(self.folder, "batch_image_beside_jpg", report)
        self.assertEqual(len(workers), 2)
        self.assertEqual(stats["converted"], 8)
        self.assertEqual(stats["matched"], 8)
        self.assertEqual(progress[-8:], list(range(1, 9)))

    @patch("conversion_pool.cpu_budget", return_value=2)
    def test_cancel_stops_submission(self, budget):
        self.files(8)
        cancel = threading.Event()

        def dispatch(source, target, category, fmt):
            cancel.set()
            target.write_bytes(b"ok")

        with patch.object(batch_converter, "dispatch_conversion", dispatch):
            stats = batch_converter.batch_convert_folder(
                self.folder, "batch_image_folder_jpg", cancel_event=cancel)
        self.assertTrue(stats["cancelled"])
        self.assertIn(stats["converted"], (1, 2))
        self.assertEqual(stats["converted"], stats["processed"])

    @patch("conversion_pool.cpu_budget", return_value=3)
    def test_conflict_runs_on_caller(self, budget):
        self.files(1)
        (self.folder / "0.webp").write_bytes(b"other")
        caller = threading.get_ident()
        prompts = []

        def resolve(source, target):
            prompts.append(threading.get_ident())
            return "skip"

        def dispatch(source, target, category, fmt):
            target.write_bytes(source.read_bytes())

        with patch.object(batch_converter, "dispatch_conversion", dispatch):
            stats = batch_converter.batch_convert_folder(
                self.folder, "batch_image_folder_jpg", conflict_callback=resolve)
        self.assertEqual(prompts, [caller])
        self.assertEqual((stats["converted"], stats["skipped"]), (1, 1))

    def test_replace_checks_duplicates_before_deletion(self):
        self.files(2)
        (self.folder / "extra.png").write_bytes(bytes(1))

        def dispatch(source, target, category, fmt):
            target.write_bytes(b"ok")

        with patch.object(batch_converter, "dispatch_conversion", dispatch), \
             patch("duplicate_detection.get_bool", return_value=True):
            stats = batch_converter.batch_convert_folder(self.folder, "batch_image_replace_jpg")
        self.assertEqual((stats["converted"], stats["skipped"], stats["failed"]), (2, 1, 0))
        self.assertEqual(len(list(self.folder.glob("*.png"))), 1)
