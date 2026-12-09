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
stage_spec = importlib.util.spec_from_file_location("stage", HERE / "Stage-LinuxMatched.py")
stage = importlib.util.module_from_spec(stage_spec)
stage_spec.loader.exec_module(stage)


class PlacementBoundaryTests(unittest.TestCase):
    def test_allocator_helper_pin_precedes_execution_and_refuses_changed_body(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "LinuxLibraryServerAllocator.ps1"
            path.write_bytes(b"verified-control")
            binding = stage.pin(path)
            stage.check(path, binding["sha256"])
            path.write_bytes(b"different-control")
            with self.assertRaisesRegex(ValueError, "pinned input differs"):
                stage.check(path, binding["sha256"])
        source = (HERE / "Stage-LinuxMatched.py").read_text()
        verify = "Require-Hash $packet.server_allocator_helper.path $packet.server_allocator_helper.sha256"
        self.assertLess(source.index(verify), source.index(". $packet.server_allocator_helper.path"))
        self.assertIn('packet["server_allocator_helper"] = pin(repo /', source)
        self.assertIn('pin(exit_reader), SERVER_ALLOCATOR, packet["server_allocator_helper"]', source)

    def test_allocator_mapping_requires_pinned_server_body_and_stock_clients(self):
        binding = {"path": "/usr/lib/x86_64-linux-gnu/libjemalloc.so.2",
                   "device": [8, 29], "inode": 123}
        stock = "1234-5678 r-xp 00000000 08:1d 456 /usr/lib/x86_64-linux-gnu/libc.so.6\n"
        allocator = "5678-9012 r-xp 00000000 08:1d 123 " + binding["path"] + "\n"
        actual = placement.allocator_maps(stock + allocator, binding, "server")
        self.assertEqual(len(actual), 1)
        self.assertEqual(actual[0]["inode"], 123)
        self.assertEqual(actual[0]["device"], [8, 29])
        for role in ("client-en", "client-de"):
            self.assertEqual(placement.allocator_maps(stock, binding, role), [])
            with self.assertRaisesRegex(RuntimeError, "stock client"):
                placement.allocator_maps(stock + allocator, binding, role)
        for changed in ("", allocator.replace("r-xp", "r--p")):
            with self.assertRaisesRegex(RuntimeError, "missing the pinned executable"):
                placement.allocator_maps(stock + changed, binding, "server")
        for changed in (
                allocator.replace("08:1d", "08:1e"),
                allocator.replace("123 /usr", "124 /usr"),
                allocator.replace("/usr/lib/", "/other/"),
                allocator.rstrip() + " (deleted)\n",
                allocator.replace("libjemalloc.so.2", "renamed.so")):
            with self.assertRaisesRegex(RuntimeError, "unadmitted allocator mapping"):
                placement.allocator_maps(stock + changed, binding, "server")
        with self.assertRaises(ProcessLookupError):
            placement.allocator_maps("", binding, "server")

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

    def test_server_main_not_dormant_named_worker_gets_update_cpu(self):
        with tempfile.TemporaryDirectory() as directory:
            proc = Path(directory)
            names = {40: "factorio", 41: "GameUpdate", 42: "Network", 43: "other"}
            masks = {tid: {0, 4} for tid in names}
            for tid, name in names.items():
                task = proc / "40" / "task" / str(tid)
                task.mkdir(parents=True)
                (task / "comm").write_text(name)
            def assign(tid, mask):
                masks[tid] = set(mask)
            with patch.object(placement, "PROC", proc), patch.object(placement.os, "sched_getaffinity", masks.get, create=True), patch.object(placement.os, "sched_setaffinity", assign, create=True):
                self.assertFalse(placement.snapshot(40, (1, 5), False, False, 1, server_main=True)[0])
                self.assertTrue(all(mask == {1, 5} for mask in masks.values()))
                isolated, report = placement.snapshot(40, (1, 5), True, False, 1, server_main=True)
                self.assertTrue(isolated)
                self.assertEqual(masks, {40: {1}, 41: {5}, 42: {5}, 43: {5}})
                self.assertEqual(report["40"], {"name": "factorio", "mask": [1]})
                self.assertEqual(report["41"], {"name": "GameUpdate", "mask": [5]})
                self.assertTrue(placement.snapshot(40, (1, 5), True, True, 1, server_main=True)[0])
                masks[41] = {1}
                with self.assertRaisesRegex(RuntimeError, "affinity changed"):
                    placement.snapshot(40, (1, 5), True, True, 1, server_main=True)
                self.assertEqual(masks[41], {1}, "an after-marker helper drift must not be repaired")
                masks[41] = {5}
                main = proc / "40/task/40/comm"
                main.write_text("other")
                with self.assertRaisesRegex(RuntimeError, "main TID=PID identity differs"):
                    placement.snapshot(40, (1, 5), True, True, 1, server_main=True)
                main.write_text("factorio")
                (proc / "40/task/42/comm").write_text("GameUpdate")
                with self.assertRaisesRegex(RuntimeError, "pool identity differs"):
                    placement.snapshot(40, (1, 5), True, True, 1, server_main=True)

    def test_server_scheduler_bracket_requires_main_runtime_not_named_worker(self):
        with tempfile.TemporaryDirectory() as directory:
            proc = Path(directory)
            masks = {"40": {"name": "factorio", "mask": [1]}, "41": {"name": "GameUpdate", "mask": [5]}}
            affinity = {40: {1}, 41: {5}}
            def task(tid, name, started, counters):
                root = proc / "40" / "task" / str(tid)
                root.mkdir(parents=True, exist_ok=True)
                (root / "comm").write_text(name)
                (root / "stat").write_text(f"{tid} ({name}) " + " ".join(["S"] + ["0"] * 18 + [str(started)]))
                (root / "schedstat").write_text(" ".join(str(v) for v in counters))
            task(40, "factorio", 123, (100, 20, 2))
            task(41, "GameUpdate", 124, (12, 0, 1))
            with patch.object(placement, "PROC", proc), patch.object(placement.os, "sched_getaffinity", affinity.get, create=True):
                pre = dict(placement.server_scheduler_snapshot(40, 123, masks), time_ns=1)
                self.assertEqual(pre["scheduler"], {"40": ["100", "20", "2"]})
                self.assertEqual(pre["server_named_worker"]["schedstat"], ["12", "0", "1"])
                task(40, "factorio", 123, (121, 21, 3))
                post = dict(placement.server_scheduler_snapshot(40, 123, masks), time_ns=2)
                placement.assert_server_scheduler_progress(pre, post, 40, 123, marker=True)
                task(41, "GameUpdate", 124, (13, 0, 2))
                named_only = dict(placement.server_scheduler_snapshot(40, 123, masks), time_ns=3)
                placement.assert_server_scheduler_progress(post, named_only, 40, 123, marker=False)
                with self.assertRaisesRegex(RuntimeError, "lacks advancing main runtime"):
                    placement.assert_server_scheduler_progress(post, named_only, 40, 123, marker=True)
                task(40, "factorio", 123, (118, 22, 4))
                backwards = dict(placement.server_scheduler_snapshot(40, 123, masks), time_ns=4)
                with self.assertRaisesRegex(RuntimeError, "counters moved backwards"):
                    placement.assert_server_scheduler_progress(named_only, backwards, 40, 123, marker=True)
                task(40, "factorio", 125, (150, 25, 5))
                with self.assertRaisesRegex(RuntimeError, "thread identity changed"):
                    placement.server_scheduler_snapshot(40, 123, masks)
                task(40, "factorio", 123, (150, 25, 5))
                task(41, "GameUpdate", 126, (14, 0, 3))
                drift = dict(placement.server_scheduler_snapshot(40, 123, masks), time_ns=5)
                with self.assertRaisesRegex(RuntimeError, "thread identity changed across observation"):
                    placement.assert_server_scheduler_progress(named_only, drift, 40, 123, marker=True)
                affinity[41] = {1}
                with self.assertRaisesRegex(RuntimeError, "scheduler thread affinity changed"):
                    placement.server_scheduler_snapshot(40, 123, masks)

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
