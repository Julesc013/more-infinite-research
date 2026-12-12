"""Focused nonnative controls for the reviewed Linux placement gate."""
import importlib.util
import hashlib
import json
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
    def test_current_matched_stage_uses_frozen_candidate_and_preserves_prior_admission(self):
        register = (HERE.parent / "candidate-archives.lua").read_text(encoding="utf-8")
        expected = "D168AF32E49BA4B60623908438A504671B851BE7C5003DBB3E9A97391F49283A"
        self.assertEqual(stage.CANDIDATE, expected)
        self.assertEqual(stage.CANDIDATE_PATH.name, "more-infinite-research_5.0.20060.zip")
        self.assertIn(f'{{ version = "5.0.20060", sha256 = "{expected}" }}', register)
        self.assertIn('{ version = "5.0.20059", sha256 = "7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B" }', register)
        info = json.loads((HERE.parent / "arm-mir5/info-560.json").read_text(encoding="utf-8"))
        self.assertIn("more-infinite-research = 5.0.20060", info["dependencies"])
        self.assertEqual(stage.JOB, "mir560-f200-library-matched-jules-r02")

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
        self.assertIn('packet["owned_process_stat_reader"] = pin(repo /', source)
        self.assertIn('packet["server_allocator_helper"], packet["owned_process_stat_reader"]', source)

    def test_exact_prior_fixed_first_open_actor_projection(self):
        canonical = (HERE.parent / "control.lua").read_bytes()
        # The prior actor is a retained external body, not the function under
        # test. Independently reconstitute its three known guard lines and
        # require its pre-existing exact archive-member digest.
        needle = b'      start_initial(state)\n'
        self.assertEqual(canonical.count(needle), 1)
        fixed = canonical.replace(needle, (
            b'      if game.tick < 6000 then return end\n'
            b'      if game.tick ~= 6000 then fail("clients were not ready at the fixed first-open tick") end\n'
            b'      log("[MIR5_LIBRARY_FIXED_FIRST_OPEN_TICK] " .. tostring(game.tick))\n'
        ) + needle)
        expected = "3F9AD27243E20A4F93877D3CFFEA7DBB4D0A18DFDB69D8D803F63BDC2D34CE18"
        self.assertEqual(expected, stage.FIXED_ACTOR["sha256"])
        self.assertEqual(expected, hashlib.sha256(fixed).hexdigest().upper())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "retained-control.lua"
            path.write_bytes(fixed)
            with patch.object(stage, "FIXED_ACTOR", {"path": str(path), "sha256": expected}):
                self.assertEqual(fixed, stage.fixed_first_open_actor(canonical))
                changed = canonical.replace(b"local CLIENT_SETTLE_TICKS = 120", b"local CLIENT_SETTLE_TICKS = 121")
                self.assertNotEqual(canonical, changed)
                with self.assertRaisesRegex(ValueError, "retained fixed-first-open actor has other differences"):
                    stage.fixed_first_open_actor(changed)
                path.write_bytes(fixed + b"\n")
                with self.assertRaisesRegex(ValueError, "pinned input differs"):
                    stage.fixed_first_open_actor(canonical)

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

    def test_all_six_allocator_mapping_is_explicit_and_exact(self):
        binding = {"path": "/usr/lib/x86_64-linux-gnu/libjemalloc.so.2", "device": [8, 29], "inode": 123}
        stock = "1234-5678 r-xp 00000000 08:1d 456 /usr/lib/x86_64-linux-gnu/libc.so.6\n"
        allocator = "5678-9012 r-xp 00000000 08:1d 123 " + binding["path"] + "\n"
        for role in placement.ROLES:
            with self.subTest(role=role):
                self.assertEqual(1, len(placement.allocator_maps(stock + allocator, binding, role, "all-six")))
                with self.assertRaisesRegex(RuntimeError, "missing the pinned executable"):
                    placement.allocator_maps(stock, binding, role, "all-six")
                with self.assertRaisesRegex(RuntimeError, "unadmitted allocator mapping"):
                    placement.allocator_maps(allocator.replace("123 /usr", "124 /usr"), binding, role, "all-six")

    def test_fixed_first_open_marker_requires_verified_live_placement(self):
        fixed = b"[MIR5_LIBRARY_FIXED_FIRST_OPEN_TICK] 6000\n"
        profile = b"[MIR5_LIBRARY_PROFILE] first_open Duration: 5ms\n"
        unplaced = {"phase": "initial", "last": None, "markers": 0}
        placed = dict(unplaced, last={"time_ns": 10})
        # A server marker makes the peer read-only even if the peer has
        # not yet observed its own marker. Never bind it after the event.
        with self.assertRaisesRegex(RuntimeError, "preceded peer placement"):
            placement.marker_gate(unplaced, b"", fixed, True)
        self.assertEqual((0, False, True, True), placement.marker_gate(placed, b"", fixed, True))
        self.assertEqual((1, True, True, True), placement.marker_gate(placed, fixed + profile, fixed, True))
        self.assertEqual((0, False, False, False), placement.marker_gate(unplaced, b"", b"", True))
        with self.assertRaisesRegex(RuntimeError, "without fixed first-open"):
            placement.marker_gate(placed, profile, fixed, True)
        for wrong in (fixed.replace(b"6000", b"6001"), fixed + fixed):
            with self.assertRaisesRegex(RuntimeError, "fixed first-open tick identity differs"):
                placement.marker_gate(placed, wrong, fixed, True)
        with self.assertRaisesRegex(RuntimeError, "fixed first-open tick identity differs"):
            placement.marker_gate(dict(placed, phase="restart"), fixed, b"", True)
        with self.assertRaisesRegex(RuntimeError, "timely complete live placement"):
            placement.require_live_bracket(None, {"time_ns": 20}, "fixed first-open marker")
        placement.require_live_bracket({"time_ns": 10}, {"time_ns": 20}, "fixed first-open marker")
        # Historical mode never requires the extra tick marker.
        self.assertEqual((1, False, False, True), placement.marker_gate(placed, profile, b"", False))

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

    def test_prior_rank1_and_renderer_are_exact_recovered_masks(self):
        for role, pair, renderer_cpu in (("client-en", (2, 6), 0), ("client-de", (3, 7), 4)):
            with self.subTest(role=role), tempfile.TemporaryDirectory() as directory:
                proc = Path(directory)
                names = {40: "factorio", 41: "llvmpipe-0", 80: "Network",
                         **{tid: "GameUpdate" for tid in reversed(range(42, 52))}}
                masks = {tid: set(range(8)) for tid in names}
                for tid, name in names.items():
                    task = proc / "40" / "task" / str(tid)
                    task.mkdir(parents=True)
                    (task / "comm").write_text(name)
                    (task / "stat").write_text(f"{tid} ({name}) " + " ".join(["S"] + ["0"] * 18 + [str(tid + 100)]))
                    (task / "schedstat").write_text("100 0 1")
                def assign(tid, mask):
                    masks[tid] = set(mask)
                with patch.object(placement, "PROC", proc), patch.object(placement.os, "sched_getaffinity", masks.get, create=True), patch.object(placement.os, "sched_setaffinity", assign, create=True):
                    kwargs = dict(placement_mode="prior-rank1", renderer_cpu=renderer_cpu)
                    self.assertFalse(placement.snapshot(40, pair, False, False, 10, tuple(range(8)), **kwargs)[0])
                    masks[80] = {pair[1]}
                    with self.assertRaisesRegex(RuntimeError, "pre-exec actor affinity differs"):
                        placement.snapshot(40, pair, False, False, 10, tuple(range(8)), **kwargs)
                    self.assertEqual(masks[80], {pair[1]}, "do not repair incorrect pre-exec declaration")
                    masks[80] = set(range(8))
                    isolated, report = placement.snapshot(40, pair, True, False, 10, **kwargs)
                    self.assertTrue(isolated)
                    self.assertEqual(masks[42], {pair[0]})
                    self.assertTrue(all(masks[tid] == {pair[1]} for tid in range(43, 52)))
                    self.assertEqual(masks[40], {pair[1]})
                    self.assertEqual(masks[80], {pair[1]})
                    self.assertEqual(masks[41], {renderer_cpu})
                    pre = dict(placement.client_rank1_snapshot(40, 140, report, role), threads=report)
                    self.assertEqual(42, pre["client_rank1"]["tid"])
                    self.assertEqual(142, pre["client_rank1"]["start_ticks"])
                    self.assertEqual(41, pre["client_renderer"]["tid"])
                    self.assertEqual(40, pre["client_leader"]["tid"])
                    self.assertTrue(placement.snapshot(40, pair, True, True, 10, **kwargs)[0])
                    with self.assertRaisesRegex(RuntimeError, "renderer identity differs"):
                        placement.snapshot(40, pair, True, True, 10, placement_mode="prior-rank1", renderer_cpu=4-renderer_cpu)
                    masks[43] = {pair[0]}
                    with self.assertRaisesRegex(RuntimeError, "affinity changed"):
                        placement.snapshot(40, pair, True, True, 10, **kwargs)
                    self.assertEqual(masks[43], {pair[0]}, "a post-marker worker drift is not repaired")
                    masks[43] = {pair[1]}
                    (proc / "40" / "task" / "42" / "stat").write_text("42 (GameUpdate) " + " ".join(["S"] + ["0"] * 18 + ["333"]))
                    post = dict(placement.client_rank1_snapshot(40, 140, report, role), threads=report)
                    with self.assertRaisesRegex(RuntimeError, "selected thread identity changed"):
                        placement.assert_prior_client_continuity(pre, post)
                    (proc / "40" / "task" / "80" / "comm").write_text("llvmpipe-1")
                    with self.assertRaisesRegex(RuntimeError, "renderer identity differs"):
                        placement.snapshot(40, pair, True, True, 10, **kwargs)

    def test_prior_known_auxiliary_lifecycle_across_complete_brackets(self):
        # Actual warmup observed one SpriteSaver on its sibling in each
        # graphical phase, and one extra non-main factorio on server pair.
        for role, mask, aux_name, update_pool in (
            ("client-en", [6], "SpriteSaver", 10),
            ("client-de", [7], "SpriteSaver", 10),
            ("server", [1, 5], "factorio", 1),
        ):
            with self.subTest(role=role):
                update_cpu = placement.ROLES[role][0]
                main_mask = mask
                worker_masks = {str(tid): {"name": "GameUpdate",
                                           "mask": [update_cpu] if tid == 41 and role != "server" else mask}
                                for tid in range(41, 41 + update_pool)}
                healthy = {"40": {"name": "factorio", "mask": main_mask}, **worker_masks}
                if role != "server":
                    healthy["80"] = {"name": "llvmpipe-0", "mask": [placement.CLIENT_RENDERER[role]]}
                with_aux = {**healthy, "99": {"name": aux_name, "mask": mask}}
                row = {"role": role, "pid": 40, "auxiliary_lifecycle": []}
                pre = {"time_ns": 10, "threads": healthy}
                added = {"time_ns": 20, "threads": with_aux}
                removed = {"time_ns": 30, "threads": healthy}
                placement.record_prior_auxiliary_lifecycle(row, pre, added, marker=False)
                placement.record_prior_auxiliary_lifecycle(row, added, dict(added, time_ns=25), marker=True)
                # The actual R07 case was this correctly placed helper
                # retiring across the marker-2 pre/post readbacks.
                placement.record_prior_auxiliary_lifecycle(row, added, removed, marker=True)
                added_again = dict(added, time_ns=40)
                removed_again = dict(removed, time_ns=50)
                placement.record_prior_auxiliary_lifecycle(row, removed, added_again, marker=True)
                placement.record_prior_auxiliary_lifecycle(row, added_again, removed_again, marker=False)
                self.assertEqual([
                    {"pre_time_ns": 10, "post_time_ns": 20, "marker": False, "removed": {},
                     "added": {"99": {"name": aux_name, "mask": mask}}},
                    {"pre_time_ns": 20, "post_time_ns": 30, "marker": True,
                     "removed": {"99": {"name": aux_name, "mask": mask}}, "added": {}},
                    {"pre_time_ns": 30, "post_time_ns": 40, "marker": True, "removed": {},
                     "added": {"99": {"name": aux_name, "mask": mask}}},
                    {"pre_time_ns": 40, "post_time_ns": 50, "marker": False,
                     "removed": {"99": {"name": aux_name, "mask": mask}}, "added": {}},
                ], row["auxiliary_lifecycle"])
                wrong_role = {"time_ns": 20, "threads": {**healthy, "99": {"name": aux_name, "mask": [0]}}}
                unknown = {"time_ns": 20, "threads": {**healthy, "99": {"name": "Unknown", "mask": mask}}}
                missing_worker = {"time_ns": 20, "threads": {k: v for k, v in healthy.items() if k != "41"}}
                missing_leader = {"time_ns": 20, "threads": {k: v for k, v in healthy.items() if k != "40"}}
                for opposite in (wrong_role, unknown, missing_worker, missing_leader):
                    for marker in (False, True):
                        with self.assertRaisesRegex(RuntimeError, "unadmitted auxiliary"):
                            placement.record_prior_auxiliary_lifecycle(row, pre, opposite, marker=marker)
                renamed = {"time_ns": 20, "threads": {**healthy, "41": {"name": aux_name, "mask": mask}}}
                drift = {"time_ns": 20, "threads": {**healthy, "40": {"name": "factorio", "mask": [0]}}}
                for opposite in (renamed, drift):
                    for marker in (False, True):
                        with self.assertRaisesRegex(RuntimeError, "common thread identity or masks changed"):
                            placement.record_prior_auxiliary_lifecycle(row, pre, opposite, marker=marker)
                self.assertEqual(4, len(row["auxiliary_lifecycle"]), "failed reads must not become lifecycle evidence")
                row["auxiliary_lifecycle"] *= 4
                with self.assertRaisesRegex(RuntimeError, "observation bound exceeded"):
                    placement.record_prior_auxiliary_lifecycle(row, pre, added, marker=False)

    def test_prior_server_entire_pair_and_actual_main_scheduler(self):
        with tempfile.TemporaryDirectory() as directory:
            proc = Path(directory)
            names = {40: "factorio", 41: "GameUpdate", 42: "other"}
            masks = {tid: {1, 5} for tid in names}
            for tid, name in names.items():
                task = proc / "40" / "task" / str(tid)
                task.mkdir(parents=True)
                (task / "comm").write_text(name)
                (task / "stat").write_text(f"{tid} ({name}) " + " ".join(["S"] + ["0"] * 18 + [str(tid + 100)]))
                (task / "schedstat").write_text("100 0 1")
            def assign(tid, mask):
                self.fail("the pre-exec server pair must not be rewritten")
            with patch.object(placement, "PROC", proc), patch.object(placement.os, "sched_getaffinity", masks.get, create=True), patch.object(placement.os, "sched_setaffinity", assign, create=True):
                kwargs = dict(server_main=True, placement_mode="prior-rank1")
                self.assertFalse(placement.snapshot(40, (1, 5), False, False, 1, **kwargs)[0])
                isolated, report = placement.snapshot(40, (1, 5), True, False, 1, **kwargs)
                self.assertTrue(isolated)
                self.assertTrue(all(r["mask"] == [1, 5] for r in report.values()))
                pre = dict(placement.server_scheduler_snapshot(40, 140, report, server_pair=True), time_ns=1)
                self.assertEqual(pre["scheduler"], {"40": ["100", "0", "1"]})
                (proc / "40/task/40/schedstat").write_text("130 3 2")
                post = dict(placement.server_scheduler_snapshot(40, 140, report, server_pair=True), time_ns=2)
                placement.assert_server_scheduler_progress(pre, post, 40, 140, marker=True)
                with self.assertRaisesRegex(RuntimeError, "lacks advancing main runtime"):
                    placement.assert_server_scheduler_progress(post, dict(post, time_ns=3), 40, 140, marker=True)
                masks[42] = {5}
                with self.assertRaisesRegex(RuntimeError, "affinity changed"):
                    placement.snapshot(40, (1, 5), True, True, 1, **kwargs)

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
