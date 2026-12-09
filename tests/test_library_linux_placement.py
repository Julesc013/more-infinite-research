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
                with self.assertRaisesRegex(RuntimeError, "identity not unique"):
                    placement.snapshot(41, (2, 6), True, True)


if __name__ == "__main__":
    unittest.main()
