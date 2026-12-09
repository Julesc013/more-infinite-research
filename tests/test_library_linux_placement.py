"""Focused nonnative controls for the reviewed Linux placement gate."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent / "fixtures/library-paired-browser/qualification"
spec = importlib.util.spec_from_file_location("placement", HERE / "Observe-LinuxPlacement.py")
placement = importlib.util.module_from_spec(spec)
spec.loader.exec_module(placement)


class PlacementBoundaryTests(unittest.TestCase):
    def test_restart_ignores_prior_invocation_markers_until_own_header(self):
        initial = b"   0.000 2026-12-09 12:21:28; Factorio 2.0.77 (build 84539, linux64, full, space-age)\n[MIR5_LIBRARY_PAIRED_BROWSER_JOIN] MIR5English 1\n[MIR5_LIBRARY_PROFILE] first_open Duration: 40ms\n"
        restart = b"   0.000 2026-12-09 12:22:45; Factorio 2.0.77 (build 84539, linux64, full, space-age)\n"
        self.assertEqual(placement.invocation_body(initial, 1), initial)
        self.assertEqual(placement.invocation_body(initial, 2), b"")
        self.assertEqual(placement.invocation_body(initial + restart, 2), restart)
        self.assertNotIn(placement.MARK, placement.invocation_body(initial + restart, 2))
        own = restart + b"[MIR5_LIBRARY_PROFILE] reopen Duration: 15ms\n"
        self.assertEqual(placement.invocation_body(initial + own, 2), own)
        with self.assertRaisesRegex(RuntimeError, "additional native log invocation"):
            placement.invocation_body(initial + restart + restart, 2)
        self.assertTrue(placement.joined_role("client-en", b"", initial))
        self.assertFalse(placement.joined_role("client-de", initial, initial))
        self.assertFalse(placement.joined_role("client-en", initial, restart))

    def test_real_linux_client_update_pool_is_pinned_as_a_complete_class(self):
        with tempfile.TemporaryDirectory() as directory:
            proc = Path(directory)
            names = {40: "factorio", 41: "llvmpipe-0", **{tid: "GameUpdate" for tid in range(42, 52)}}
            masks = {tid: {0, 4} for tid in names}
            for tid, name in names.items():
                task = proc / "40" / "task" / str(tid)
                task.mkdir(parents=True)
                (task / "comm").write_text(name)
            def assign(tid, mask):
                masks[tid] = set(mask)
            with patch.object(placement, "PROC", proc), patch.object(placement.os, "sched_getaffinity", masks.get, create=True), patch.object(placement.os, "sched_setaffinity", assign, create=True):
                self.assertFalse(placement.snapshot(40, (2, 6), False, False, 10, tuple(range(8)))[0])
                self.assertTrue(all(mask == set(range(8)) for mask in masks.values()))
                isolated, _ = placement.snapshot(40, (2, 6), True, False, 10)
                self.assertTrue(isolated)
                self.assertTrue(all(masks[tid] == {2} for tid in range(42, 52)))
                self.assertEqual(masks[40], {6})
                self.assertEqual(masks[41], {6})
                self.assertTrue(placement.snapshot(40, (2, 6), True, True, 10)[0])
                with self.assertRaisesRegex(RuntimeError, "pool identity differs"):
                    placement.snapshot(40, (2, 6), True, True, 1)
                masks[45] = {2, 6}
                with self.assertRaisesRegex(RuntimeError, "measured thread affinity changed"):
                    placement.snapshot(40, (2, 6), True, True, 10)

    def test_role_pair_then_isolated_update_and_opposing_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            proc = Path(directory)
            for pid, name in ((41, "factorio"), (42, "GameUpdate"), (43, "llvmpipe-0")):
                task = proc / "41" / "task" / str(pid)
                task.mkdir(parents=True)
                (task / "comm").write_text(name)
            masks = {tid: {0, 4} for tid in (41, 42, 43)}

            def assign(tid, mask):
                masks[tid] = set(mask)
            with patch.object(placement, "PROC", proc), patch.object(placement.os, "sched_getaffinity", masks.get, create=True), patch.object(placement.os, "sched_setaffinity", assign, create=True):
                ready, _ = placement.snapshot(41, (2, 6), False, False)
                self.assertFalse(ready)
                self.assertEqual(masks, {41: {2, 6}, 42: {2, 6}, 43: {2, 6}})
                ready, report = placement.snapshot(41, (2, 6), True, False)
                self.assertTrue(ready)
                self.assertEqual(masks, {41: {6}, 42: {2}, 43: {6}})
                self.assertEqual(report["42"]["name"], "GameUpdate")
                self.assertTrue(placement.snapshot(41, (2, 6), True, True)[0])
                masks[43] = {2}
                with self.assertRaisesRegex(RuntimeError, "affinity changed"):
                    placement.snapshot(41, (2, 6), True, True)
                self.assertEqual(masks[43], {2}, "a measured adverse must not be silently repaired")
                (proc / "41" / "task" / "42" / "comm").write_text("unknown")
                with self.assertRaisesRegex(RuntimeError, "pool identity differs"):
                    placement.snapshot(41, (2, 6), True, True)


if __name__ == "__main__":
    unittest.main()
