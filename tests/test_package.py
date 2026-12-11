"""Package boundary and reproducibility checks independent of research output."""
import importlib.util
import hashlib
import json
import os
import signal
import shutil
import subprocess
import sys
import time
from pathlib import Path
import tempfile
import unittest
import zipfile
import zlib

from mir_test_versions import current_alias, current_source_release

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mir_native_package", ROOT / "tools/package.py")
pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack)


# `targets-baseline.json` records the historical membership and the nine local
# published 4.7.3 archives confirm these exact payload hashes.  The common
# migrations shipped everywhere; the Imersite rename was F210-only.  The
# current F110+ bridge is deliberately a new, separately bound member.
PUBLISHED_473_SHARED_MIGRATION_SHA256 = {
    "migrations/more-infinite-research_2.0.5.json": "07A2759B963321A87B1047029AE426C7B2784033BC7C4F899D2640C037C5EEE2",
    "migrations/more-infinite-research_2.1.0.json": "F427B215D77BC86608010ADC1D0D1A1C98BE61F0D7140EF716D77E46DAB8092D",
}
F210_ONLY_MIGRATION = "migrations/more-infinite-research_4.7.0.json"
PUBLISHED_473_F210_MIGRATION_SHA256 = "0980B0B6F1675F6827A8E4151F778143EA74C9C6C3440CC2318129DBCE63C379"
F110_PLUS_MIGRATION = "migrations/more-infinite-research_5.0.11000.json"
F110_PLUS_MIGRATION_SHA256 = "C26C6B21D777F3C20410C9C9ECDAFFE8ADF8DDDEAE556FE8B044146CEC40117D"
F110_PLUS_MIGRATION_TARGETS = {"f110", "f200", "f210"}


class PackageTests(unittest.TestCase):
    def _managed_package_fixture(self, directory):
        root = Path(directory).resolve()
        self._git(root, "init", "-q")
        script = root / "tools/package.py"
        script.parent.mkdir()
        shutil.copyfile(ROOT / "tools/package.py", script)
        guard = root / "tools/commands/workspace/Test-MIRDevelopmentHealth.ps1"
        guard.parent.mkdir(parents=True)
        # A tiny isolated fixture must be independent of the host's free
        # capacity. The production default remains covered by its own guard.
        guard.write_text((ROOT / "tools/commands/workspace/Test-MIRDevelopmentHealth.ps1").read_text(
            encoding="utf-8").replace("[int]$MinimumFreeMiB = 20480", "[int]$MinimumFreeMiB = 1"),
            encoding="utf-8")
        source = root / "source"
        source.mkdir()
        (source / "info.json").write_text(json.dumps({"name": "test-fixture", "version": "0.1.0"}))
        (source / "data.lua").write_bytes(b"return 'tiny fixture'\n")
        return root, script, source, guard

    @staticmethod
    def _package_cli(script, source, output, record=None, outstanding=None):
        command = [sys.executable, "-B", str(script), "--source", str(source), "--output", str(output)]
        if record is not None:
            command.extend(["--record", str(record)])
        if outstanding is not None:
            command.extend(["--outstanding-bytes", str(outstanding)])
        return subprocess.run(command, cwd=script.parent.parent, capture_output=True, text=True, timeout=30)

    @staticmethod
    def _admission_rows(result):
        return [json.loads(line) for line in result.stderr.splitlines() if line.startswith('{"kind":"MIRDevelopmentOutput')]

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
    def test_managed_package_cli_governs_zip_and_record(self):
        with tempfile.TemporaryDirectory(prefix="mir package 'fixture'-") as directory:
            root, script, source, _ = self._managed_package_fixture(directory)
            output = root / "build/local/test-fixture_0.1.0.zip"
            record = root / "build/records/package.json"
            result = self._package_cli(script, source, output, record, outstanding=8192)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            reported = json.loads(result.stdout)
            self.assertEqual(reported, json.loads(record.read_text(encoding="utf-8")))
            self.assertEqual(reported["sha256"], hashlib.sha256(output.read_bytes()).hexdigest())
            admission, closed = self._admission_rows(result)
            self.assertEqual(admission["kind"], "MIRDevelopmentOutputAdmissionV1")
            self.assertEqual(admission["reserved_bytes"], 8192)
            self.assertEqual({Path(value) for value in admission["outputs"]}, {output, record})
            self.assertEqual(closed["kind"], "MIRDevelopmentOutputCloseoutV1")
            self.assertTrue(closed["batch_succeeded"])
            self.assertEqual(closed["growth_bytes"], output.stat().st_size + record.stat().st_size)
            self.assertGreaterEqual(admission["planned_bytes"], closed["growth_bytes"])
            external = self._package_cli(script, source, root / "external/test-fixture_0.1.0.zip")
            self.assertEqual(external.returncode, 0, external.stderr)
            self.assertEqual(json.loads(external.stdout)["sha256"], reported["sha256"])
            self.assertEqual(self._admission_rows(external), [])
            refused = self._package_cli(script, source, root / "other/test-fixture_0.1.0.zip", outstanding=1)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("requires a managed primary checkout output", refused.stderr)
            self.assertFalse((root / "other").exists())

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
    def test_managed_package_cli_refuses_unadmitted_destinations(self):
        with tempfile.TemporaryDirectory() as directory:
            root, script, source, guard = self._managed_package_fixture(directory)
            output = root / "build/local/test-fixture_0.1.0.zip"
            # Mixed allocations cannot be charged to just one directory.
            rejected = self._package_cli(script, source, output, root / "dist/record.json")
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("same primary build or dist allocation", rejected.stderr)
            self.assertFalse((root / "build").exists())
            self.assertFalse((root / "dist").exists())
            rejected = self._package_cli(script, source, output, output.parent)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("distinct output paths", rejected.stderr)
            self.assertFalse((root / "build").exists())
            original = guard.read_text(encoding="utf-8")
            guard.write_text(original.replace("[int]$BuildBudgetMiB = 16384", "[int]$BuildBudgetMiB = 0"),
                             encoding="utf-8")
            rejected = self._package_cli(script, source, output)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("exceeds the fixed build allocation", rejected.stderr)
            self.assertFalse((root / "build").exists())
            if sys.platform == "win32":
                uppercase = root / "Build/local/test-fixture_0.1.0.zip"
                rejected = self._package_cli(script, source, uppercase)
                self.assertNotEqual(rejected.returncode, 0)
                self.assertIn("exceeds the fixed build allocation", rejected.stderr.lower())
                self.assertFalse((root / "Build").exists())
            guard.write_text(original.replace("[int]$BuildBudgetMiB = 16384", "[int]$BuildBudgetMiB = 1"),
                             encoding="utf-8")
            rejected = self._package_cli(script, source, output, outstanding=1024**2)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("exceeds the fixed build allocation", rejected.stderr)
            self.assertFalse((root / "build").exists())
            rejected = self._package_cli(script, source, output, outstanding=-1)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("nonnegative byte count", rejected.stderr)
            self.assertFalse((root / "build").exists())
            guard.write_text(original, encoding="utf-8")
            # The normal lock owner runs in another process. The real CLI must
            # refuse while that owner holds the allocation, then recover.
            holder = subprocess.Popen([
                shutil.which("pwsh"), "-NoProfile", "-NonInteractive", "-Command",
                "$lock=[IO.File]::Open((Join-Path (Get-Location) '.git/mir-development-output.lock'),"
                "'OpenOrCreate','ReadWrite','None'); try { [Console]::WriteLine('held'); "
                "[void][Console]::ReadLine() } finally { $lock.Dispose() }",
            ], cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                self.assertEqual(holder.stdout.readline().strip(), "held")
                rejected = self._package_cli(script, source, output)
                self.assertNotEqual(rejected.returncode, 0)
                self.assertFalse((root / "build").exists())
            finally:
                holder.communicate("\n", timeout=15)
            self.assertEqual(holder.returncode, 0)
            result = self._package_cli(script, source, output)
            self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
    def test_managed_package_closeout_preserves_outstanding_reserve(self):
        with tempfile.TemporaryDirectory() as directory:
            root, script, source, guard = self._managed_package_fixture(directory)
            original = guard.read_text(encoding="utf-8")
            sample = "$freeAfter = [IO.DriveInfo]::new($drivePath).AvailableFreeSpace"
            self.assertEqual(original.count(sample), 1)
            # Simulate concurrent external volume use after a real admitted write.
            guard.write_text(original.replace(sample,
                "$freeAfter = $MinimumFreeMiB * 1MB + $OutstandingBytes - 1"), encoding="utf-8")
            output = root / "build/local/test-fixture_0.1.0.zip"
            result = self._package_cli(script, source, output, outstanding=4096)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Output exceeded its admission", result.stderr)
            self.assertTrue(output.is_file(), "adverse produced body must remain in custody")

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
    def test_managed_package_cli_consumes_linked_worktree_primary_allocation(self):
        with tempfile.TemporaryDirectory() as directory:
            root, _, _, _ = self._managed_package_fixture(directory)
            self._git(root, "config", "user.name", "Package test")
            self._git(root, "config", "user.email", "package-test@example.invalid")
            self._git(root, "config", "core.autocrlf", "false")
            self._git(root, "add", ".")
            self._git(root, "commit", "-qm", "tiny governed package")
            linked = root / "linked"
            self._git(root, "worktree", "add", "-q", "--detach", str(linked))
            script, source = linked / "tools/package.py", linked / "source"
            refused = self._package_cli(script, source, linked / "build/test-fixture_0.1.0.zip")
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("primary checkout", refused.stderr)
            self.assertFalse((linked / "build").exists())
            output = root / "dist/test-fixture_0.1.0.zip"
            result = self._package_cli(script, source, output)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(output.is_file())
            self.assertTrue((root / ".git/mir-development-output.lock").is_file())

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
    def test_managed_package_cli_rejects_linked_output_ancestors(self):
        with tempfile.TemporaryDirectory() as directory:
            root, script, source, _ = self._managed_package_fixture(directory)
            external = root / "external"
            external.mkdir()
            build = root / "build"
            build.mkdir()
            alias = build / "alias"
            try:
                alias.symlink_to(external, target_is_directory=True)
            except OSError as error:
                if sys.platform != "win32":
                    self.skipTest(f"Symbolic links unavailable: {error}")
                subprocess.run([
                    shutil.which("pwsh"), "-NoProfile", "-NonInteractive", "-Command",
                    "New-Item -ItemType Junction -Path $env:MIR_TEST_LINK -Target $env:MIR_TEST_TARGET | Out-Null",
                ], env=dict(os.environ, MIR_TEST_LINK=str(alias), MIR_TEST_TARGET=str(external)),
                    check=True, capture_output=True, timeout=15)
            rejected = self._package_cli(script, source, alias / "test-fixture_0.1.0.zip")
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("filesystem link", rejected.stderr)
            self.assertEqual(list(external.iterdir()), [])

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
    def test_managed_package_cli_rechecks_growing_input_before_mkdir(self):
        with tempfile.TemporaryDirectory() as directory:
            root, script, source, guard = self._managed_package_fixture(directory)
            original = guard.read_text(encoding="utf-8")
            needle = "        & $RunBatch"
            self.assertEqual(original.count(needle), 1)
            guard.write_text(original.replace(needle,
                "        [IO.File]::WriteAllBytes((Join-Path $repo 'source/data.lua'), [byte[]]::new(200000))\n"
                + needle), encoding="utf-8")
            output = root / "build/local/test-fixture_0.1.0.zip"
            result = self._package_cli(script, source, output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("grew beyond the admitted output allowance", result.stderr)
            self.assertFalse((root / "build").exists())
            admission, closed = self._admission_rows(result)
            self.assertFalse(closed["batch_succeeded"])
            self.assertEqual(closed["growth_bytes"], 0)

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
    def test_managed_package_cli_is_the_single_output_owner(self):
        with tempfile.TemporaryDirectory() as directory:
            root, script, source, guard = self._managed_package_fixture(directory)
            output = root / "build/local/test-fixture_0.1.0.zip"
            request = json.dumps({"guard": str(guard), "python": sys.executable,
                                  "package": str(script), "source": str(source), "output": str(output)})
            # The pre-CLI-admission wrapper is retired, not a second way to
            # authorize the same destination. Exercise its real composition.
            nested = subprocess.run([
                shutil.which("pwsh"), "-NoProfile", "-NonInteractive", "-Command", r"""
$ErrorActionPreference = 'Stop'
$q = $env:MIR_TEST_NESTED_PACKAGE | ConvertFrom-Json
& $q.guard -RepoRoot (Get-Location).Path -Mode AdmitOutput -OutputPath $q.output -PlannedBytes 1048576 -AsJson -RunBatch {
    & $q.python -B $q.package --source $q.source --output $q.output
    if ($LASTEXITCODE -ne 0) { throw 'Nested package invocation refused' }
}
"""], cwd=root, env=dict(os.environ, MIR_TEST_NESTED_PACKAGE=request),
                capture_output=True, text=True, timeout=30)
            self.assertNotEqual(nested.returncode, 0, nested.stdout + nested.stderr)
            self.assertIn("Nested package invocation refused", nested.stderr)
            admission, closed = [json.loads(line) for line in nested.stdout.splitlines()
                                 if line.startswith('{"kind":"MIRDevelopmentOutput')]
            self.assertEqual(admission["planned_bytes"], 1048576)
            self.assertFalse(closed["batch_succeeded"])
            self.assertEqual(closed["growth_bytes"], 0)
            self.assertFalse((root / "build").exists())
            direct = self._package_cli(script, source, output)
            self.assertEqual(direct.returncode, 0, direct.stderr + direct.stdout)
            admitted, completed = self._admission_rows(direct)
            self.assertEqual(admitted["current_bytes"], 0)
            self.assertTrue(completed["batch_succeeded"])
            self.assertEqual(completed["growth_bytes"], output.stat().st_size)

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
    def test_managed_package_cli_closes_failed_and_interrupted_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            root, script, source, _ = self._managed_package_fixture(directory)
            original = script.read_text(encoding="utf-8")
            zip_write = "            archive.writestr(member, contents, compresslevel=9)"
            zip_done = "    record = _write_build(args.output, prepared)"
            record_write = "            json.dump(record, stream, indent=2)"
            cases = (
                ("failed", zip_done, zip_done + "\n    raise RuntimeError('controlled writer failure')"),
                ("zip-interrupted", zip_write,
                 '            with archive.open(member, "w") as stream:\n'
                 '                stream.write(contents[:7])\n'
                 '                raise KeyboardInterrupt()'),
                ("record-interrupted", record_write,
                 '            stream.write(\'{"kind":\')\n'
                 '            stream.flush()\n'
                 '            raise KeyboardInterrupt()'),
            )
            # Interrupt during real member/record writes, not only after the
            # package is closed. Forced guard termination is a separate
            # process-tree recovery boundary.
            retained = 0
            for name, needle, replacement in cases:
                with self.subTest(phase=name):
                    self.assertEqual(original.count(needle), 1)
                    script.write_text(original.replace(needle, replacement), encoding="utf-8")
                    output = root / "build" / name / "test-fixture_0.1.0.zip"
                    record = output.parent / "record.json"
                    result = self._package_cli(script, source, output, record)
                    self.assertNotEqual(result.returncode, 0)
                    admission, closed = self._admission_rows(result)
                    self.assertFalse(closed["batch_succeeded"])
                    self.assertEqual(admission["current_bytes"], retained)
                    growth = output.stat().st_size + (record.stat().st_size if record.exists() else 0)
                    self.assertEqual(closed["growth_bytes"], growth)
                    retained += growth
                    self.assertEqual(closed["current_bytes"], retained)
                    self.assertGreaterEqual(admission["planned_bytes"], closed["growth_bytes"])
                    with zipfile.ZipFile(output) as archive:
                        self.assertIsNone(archive.testzip())
                        if name == "zip-interrupted":
                            self.assertEqual(archive.namelist(), ["test-fixture_0.1.0/data.lua"])
                            self.assertEqual(archive.read(archive.namelist()[0]), b"return ")
                        else:
                            self.assertEqual(archive.read("test-fixture_0.1.0/data.lua"), b"return 'tiny fixture'\n")
                    if name == "record-interrupted":
                        self.assertEqual(record.read_bytes(), b'{"kind":')
                        with self.assertRaises(json.JSONDecodeError):
                            json.loads(record.read_text(encoding="utf-8"))
                    else:
                        self.assertFalse(record.exists())
            script.write_text(original, encoding="utf-8")
            result = self._package_cli(script, source, root / "build/recovered/test-fixture_0.1.0.zip")
            self.assertEqual(result.returncode, 0, result.stderr)
            admission, closed = self._admission_rows(result)
            self.assertEqual(admission["current_bytes"], retained)
            self.assertTrue(closed["batch_succeeded"])

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
    def test_managed_package_guard_death_does_not_admit_overlapping_writer(self):
        self._managed_package_guard_death_case(overrun=False)

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
    def test_managed_package_guard_death_preserves_previous_admission_overrun(self):
        self._managed_package_guard_death_case(overrun=True)

    def _managed_package_guard_death_case(self, *, overrun):
        with tempfile.TemporaryDirectory(prefix="mir-package-owner-") as directory:
            root, script, source, guard = self._managed_package_fixture(directory)
            original = script.read_text(encoding="utf-8")
            ready, release, done = (root / name for name in ("ready.json", "release", "done"))
            needle = "            archive.writestr(member, contents, compresslevel=9)"
            self.assertEqual(original.count(needle), 1)
            patch = needle + "\n" + f'''
            stream.flush()
            ready = Path({str(ready)!r})
            if not ready.exists():
                import time
                ready.write_text(json.dumps({{"writer": os.getpid(), "guard": os.getppid()}}), encoding="utf-8")
                deadline = time.monotonic() + 60
                while not Path({str(release)!r}).exists():
                    if time.monotonic() >= deadline:
                        raise TimeoutError("owned test writer release")
                    time.sleep(0.05)
'''
            text = original.replace(needle, patch)
            print_record = "    print(json.dumps(record, indent=2))"
            self.assertEqual(text.count(print_record), 1)
            text = text.replace(print_record, f"    Path({str(done)!r}).touch()\n" + print_record)
            script.write_text(text, encoding="utf-8")
            first = root / "build/first/test-fixture_0.1.0.zip"
            record = first.parent / "record.json"
            second = root / "build/second/test-fixture_0.1.0.zip"
            lease = root / ".git/mir-development-output.lock"
            writer_receipt = None
            command = [sys.executable, "-B", str(script), "--source", str(source), "--output", str(first),
                       "--record", str(record)]
            def wait_for(path):
                deadline = time.monotonic() + 15
                while not path.exists() and time.monotonic() < deadline:
                    time.sleep(0.05)
                self.assertTrue(path.exists(), f"Missing owned test signal: {path.name}")
            with subprocess.Popen(command, cwd=root, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL) as parent:
                try:
                    wait_for(ready)
                    state = json.loads(ready.read_text(encoding="utf-8"))
                    self.assertIsNone(parent.poll())
                    self.assertNotIn(state["guard"], (os.getpid(), parent.pid, state["writer"]))
                    self.assertTrue(first.is_file())
                    self.assertFalse(done.exists())
                    # Only the controller of this freshly created isolated
                    # package process is terminated; the owned writer remains.
                    os.kill(state["guard"], signal.SIGTERM if os.name == "nt" else signal.SIGKILL)
                    self.assertNotEqual(parent.wait(timeout=10), 0)
                    script.write_text(original, encoding="utf-8")
                    blocked = self._package_cli(script, source, second)
                    self.assertNotEqual(blocked.returncode, 0, blocked.stdout + blocked.stderr)
                    self.assertIn("[mir-output-owner-unresolved]", blocked.stderr)
                    self.assertFalse(second.exists())
                    self.assertFalse(done.exists())
                    batch = json.loads(lease.read_text(encoding="utf-8"))
                    writer_receipt = lease.parent / f"mir-development-output-{batch['batch_id']}.writer.json"
                    claim = json.loads(writer_receipt.read_text(encoding="utf-8"))
                    self.assertEqual(claim["pid"], state["writer"])
                    self.assertFalse(claim["terminal"])
                    recovery_command = ["pwsh", "-NoProfile", "-NonInteractive", "-File", str(guard),
                        "-RepoRoot", str(root), "-Mode", "RecoverOutput", "-OutputPath", str(first),
                        "-RecoveryBatchId", batch["batch_id"], "-RecoveryReference", "owned test, still live", "-AsJson"]
                    if not overrun:
                        recovery = subprocess.run(recovery_command, capture_output=True, text=True, timeout=15)
                        self.assertNotEqual(recovery.returncode, 0)
                        self.assertIn("[mir-output-owner-live]", recovery.stderr)
                        original_guard = guard.read_text(encoding="utf-8")
                        query = "try { $null = Get-Process -Id $writer.pid -ErrorAction Stop }"
                        self.assertEqual(original_guard.count(query), 1)
                        guard.write_text(original_guard.replace(query, "try { throw 'controlled process lookup failure' }"), encoding="utf-8")
                        try:
                            unreadable = subprocess.run(recovery_command, capture_output=True, text=True, timeout=15)
                            self.assertNotEqual(unreadable.returncode, 0)
                            self.assertIn("controlled process lookup failure", unreadable.stderr)
                        finally:
                            guard.write_text(original_guard, encoding="utf-8")
                    self.assertEqual(json.loads(lease.read_text(encoding="utf-8")), batch)
                finally:
                    release.touch()
                    if ready.exists():
                        wait_for(done)
                    if parent.poll() is None:
                        parent.wait(timeout=10)
            # The orphan may still be reporting stdout after completing the
            # writes. Wait for the actual terminal writer receipt, not a delay.
            deadline = time.monotonic() + 15
            while not json.loads(writer_receipt.read_text(encoding="utf-8"))["terminal"]:
                self.assertLess(time.monotonic(), deadline, "Missing terminal writer receipt")
                time.sleep(0.05)
            with zipfile.ZipFile(first) as archive:
                self.assertIsNone(archive.testzip())
            self.assertTrue(record.is_file())
            retained = first.stat().st_size + record.stat().st_size
            if overrun:
                # Actual growth during the interrupted allocation can exceed
                # its original plan even after the writer is terminal.
                extra = first.parent / "retained-external-growth.bin"
                extra.write_bytes(b"x" * (batch["planned_bytes"] + 1))
                retained += extra.stat().st_size
                refused = self._package_cli(script, source, second)
                self.assertNotEqual(refused.returncode, 0)
                self.assertIn("[mir-output-recovery-overrun]", refused.stderr)
                adverse, = self._admission_rows(refused)
                self.assertFalse(adverse["within_previous_allowance"])
                self.assertFalse(adverse["reconciled"])
                self.assertEqual(adverse["current_bytes"], retained)
                self.assertFalse(second.exists())
                self.assertEqual(json.loads(lease.read_text(encoding="utf-8")), batch)
                recovery_command[-2] = "owned terminal writer and reviewed retained overrun"
                explicit = subprocess.run(recovery_command, capture_output=True, text=True, timeout=15)
                self.assertEqual(explicit.returncode, 0, explicit.stderr)
                restored = json.loads(explicit.stdout)
                self.assertFalse(restored["within_previous_allowance"])
                recovered = self._package_cli(script, source, second)
                self.assertEqual(recovered.returncode, 0, recovered.stderr)
                admission, closed = self._admission_rows(recovered)
            else:
                incomplete = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-File", str(guard),
                    "-RepoRoot", str(root), "-Mode", "AdmitOutput", "-OutputPath", str(second),
                    "-PlannedBytes", "1", "-MaxEntriesPerRoot", "1", "-AsJson"],
                    capture_output=True, text=True, timeout=15)
                self.assertNotEqual(incomplete.returncode, 0)
                self.assertIn("[mir-output-recovery-accounting]", incomplete.stderr)
                self.assertEqual(json.loads(lease.read_text(encoding="utf-8")), batch)
                self.assertFalse(second.exists())
                recovered = self._package_cli(script, source, second)
                self.assertEqual(recovered.returncode, 0, recovered.stderr)
                restored, admission, closed = self._admission_rows(recovered)
                self.assertTrue(restored["within_previous_allowance"])
            self.assertEqual(restored["kind"], "MIRDevelopmentOutputRecoveryV1")
            self.assertTrue(restored["terminal_writer_receipt"])
            self.assertTrue(restored["reconciled"])
            self.assertEqual(restored["current_bytes"], retained)
            self.assertEqual(admission["current_bytes"], retained)
            self.assertTrue(closed["batch_succeeded"])
            self.assertEqual(lease.stat().st_size, 0)
            self.assertFalse(writer_receipt.exists())

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
    def test_managed_package_recovery_revokes_unclaimed_writer(self):
        with tempfile.TemporaryDirectory(prefix="mir-package-unclaimed-") as directory:
            root, script, source, guard = self._managed_package_fixture(directory)
            output = root / "build/late/test-fixture_0.1.0.zip"
            ready = root / "controller-ready"
            command = r'''
$q = $env:MIR_TEST_REQUEST | ConvertFrom-Json
& $q.guard -RepoRoot $q.root -Mode AdmitOutput -OutputPath $q.output -PlannedBytes 1048576 -ManagedPackageWriter -RunBatch {
  [IO.File]::WriteAllText($q.ready, 'no writer started')
  Start-Sleep -Seconds 60
}
'''
            request = json.dumps({"guard": str(guard), "root": str(root), "output": str(output), "ready": str(ready)})
            with subprocess.Popen(["pwsh", "-NoProfile", "-NonInteractive", "-Command", command],
                                  env=dict(os.environ, MIR_TEST_REQUEST=request), stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL) as controller:
                try:
                    deadline = time.monotonic() + 15
                    while not ready.exists():
                        self.assertLess(time.monotonic(), deadline)
                        time.sleep(0.05)
                finally:
                    if controller.poll() is None:
                        controller.kill()
                    controller.wait(timeout=10)
            lease = root / ".git/mir-development-output.lock"
            batch = json.loads(lease.read_text(encoding="utf-8"))
            pending = lease.parent / f"mir-development-output-{batch['batch_id']}.pending.json"
            self.assertTrue(pending.is_file())
            self.assertFalse(output.exists())
            refused = self._package_cli(script, source, output)
            self.assertNotEqual(refused.returncode, 0)
            recovery_command = ["pwsh", "-NoProfile", "-NonInteractive", "-File", str(guard),
                "-RepoRoot", str(root), "-Mode", "RecoverOutput", "-OutputPath", str(output),
                "-RecoveryBatchId", batch["batch_id"], "-RecoveryReference", "owned controller terminated before callback start",
                "-AsJson"]
            raw_lease = lease.read_bytes()
            try:
                incomplete = dict(batch)
                del incomplete["minimum_free_bytes"]
                lease.write_text(json.dumps(incomplete), encoding="utf-8")
                invalid = subprocess.run(recovery_command, capture_output=True, text=True, timeout=15)
                self.assertNotEqual(invalid.returncode, 0)
                self.assertIn("[mir-output-lease-bounds]", invalid.stderr)
                self.assertIn("minimum_free_bytes", invalid.stderr)
                self.assertTrue(pending.is_file())
            finally:
                lease.write_bytes(raw_lease)
            recovered = subprocess.run(recovery_command, capture_output=True, text=True, timeout=15)
            self.assertEqual(recovered.returncode, 0, recovered.stderr)
            self.assertFalse(pending.exists())
            self.assertEqual(json.loads(recovered.stdout)["current_bytes"], 0)
            late = subprocess.run([sys.executable, "-B", "-c",
                'import runpy,sys;runpy.run_path(sys.argv[1])["_write_admitted_cli"]()', str(script)],
                env=dict(os.environ, MIR_PACKAGE_GUARD_REQUEST=json.dumps({"primary": str(root)}),
                         MIR_DEVELOPMENT_OUTPUT_BATCH_ID=batch["batch_id"]), capture_output=True, text=True, timeout=15)
            self.assertNotEqual(late.returncode, 0)
            self.assertIn("FileNotFoundError", late.stderr)
            self.assertFalse(output.exists())
            self.assertEqual(lease.stat().st_size, 0)
            self.assertEqual(self._package_cli(script, source, output).returncode, 0)

    def test_source_header_is_a_heading_not_an_entry_mention(self):
        source_distribution = current_alias("f210").distribution_version
        source_version = current_source_release()
        entry = ("-" * 99 + "\nVersion: " + source_version + "\n\n  Changes:\n"
                 "    - Example source label: Version: 5.0.0\n").encode("utf-8")
        files = {"LICENSE": b"retained license", "thumbnail.png": b"retained image",
                 "changelog.txt": entry,
                 pack.SOURCE_TARGET_PATH: (ROOT / "source" / pack.SOURCE_TARGET_PATH).read_bytes()}
        self.assertEqual(files, pack.player_presentation(files, {"version": source_distribution}))
        local_files = pack.render_local_mir_target_version(
            files, source_distribution, "6.1.21002", "more-infinite-research")
        self.assertEqual(b"Version: 6.1.2", local_files["changelog.txt"].splitlines()[1])
        self.assertIn(b"    - Example source label: Version: 5.0.0\n", local_files["changelog.txt"])
        for invalid in (b"Version: 4.7.3\n" + entry, entry + entry):
            with self.subTest(changelog=invalid):
                with self.assertRaisesRegex(ValueError, "source-version header"):
                    pack.player_presentation(dict(files, **{"changelog.txt": invalid}),
                                             {"version": source_distribution})
                with self.assertRaisesRegex(ValueError, "source-version header"):
                    pack.render_local_mir_target_version(
                        dict(files, **{"changelog.txt": invalid}),
                        source_distribution, "6.1.21002", "more-infinite-research")

    @staticmethod
    def _git(repository, *arguments):
        return subprocess.check_output(["git", "-C", str(repository), *arguments])

    @classmethod
    def _write_layout_repository(cls, repository, source_path, target_record):
        cls._git(repository, "init", "-q")
        cls._git(repository, "config", "user.name", "Package test")
        cls._git(repository, "config", "user.email", "package-test@example.invalid")
        cls._git(repository, "config", "core.autocrlf", "false")
        staged_source = ROOT / "source"
        for file in staged_source.rglob("*"):
            if file.is_file():
                destination = repository / source_path / file.relative_to(staged_source)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, destination)
        # This is deliberately present in both layouts and must stay outside
        # the selected player member set.
        excluded = repository / source_path / "tools/not-a-player-member.lua"
        excluded.parent.mkdir(parents=True, exist_ok=True)
        excluded.write_text("error('developer-only')\n", encoding="utf-8")
        record = repository / target_record
        record.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / pack.TARGET_RECORD, record)
        cls._git(repository, "add", ".")
        cls._git(repository, "commit", "-qm", "player and target record")
        return cls._git(repository, "rev-parse", "HEAD").decode().strip()

    @classmethod
    def _write_fixture_metadata_repository(cls, repository, alternate=None, name="metadata-fixture"):
        repository.mkdir(parents=True, exist_ok=True)
        cls._git(repository, "init", "-q")
        cls._git(repository, "config", "user.name", "Package test")
        cls._git(repository, "config", "user.email", "package-test@example.invalid")
        cls._git(repository, "config", "core.autocrlf", "false")
        source = repository / "tests" / "fixtures" / "fixture"
        source.mkdir(parents=True)
        canonical = {"name": name, "version": "0.1.0", "factorio_version": "2.1"}
        if alternate is None:
            alternate = {**canonical, "factorio_version": "2.0"}
        (source / "info.json").write_text(json.dumps(canonical) + "\n", encoding="utf-8")
        if alternate is not False:
            (source / "info-f200.json").write_text(json.dumps(alternate) + "\n", encoding="utf-8")
        (source / "data.lua").write_bytes(b"return 'committed fixture'\n")
        cls._git(repository, "add", ".")
        cls._git(repository, "commit", "-qm", "fixture metadata")
        return source, cls._git(repository, "rev-parse", "HEAD").decode().strip()

    def test_selected_editions_have_one_actual_import_closure_and_exact_codec(self):
        source = ROOT / "source"
        published = json.loads((ROOT / "spec/inventory/target-load-order-470.json").read_text())
        dependencies = {row["target"]: row["dependencies"] for row in published["records"]}
        sif_ordering = "? space-is-fake"
        for target, family, minimum in [
            ("f013", "0.13", "0.13.20"), ("f014", "0.14", "0.14.23"),
            ("f015", "0.15", "0.15.40"), ("f016", "0.16", "0.16.51"),
            ("f017", "0.17", "0.17.79"), ("f018", "0.18", "0.18.47"), ("f100", "1.0", "1.0.0"),
            ("f110", "1.1", "1.1.110"), ("f200", "2.0", "2.0.77"), ("f210", "2.1", "2.1.23"),
        ]:
            with self.subTest(target=target):
                info, rows = pack.members(source, target=target)
                files = dict(rows)
                expected_dependencies = ([*dependencies[target]] if target in dependencies
                                         else ["base >= " + minimum])
                if target == "f210":
                    # The named mortar binding consumes Ironclad's final
                    # native predecessor edits. Preserve the historical
                    # inventory and assert this new ordering explicitly.
                    ironclad_ordering = "(?) aai-vehicles-ironclad"
                    self.assertNotIn(ironclad_ordering, dependencies[target])
                    expected_dependencies.insert(1, ironclad_ordering)
                    # Marine admission consumes RIC's final recipe/native
                    # conversion context. Keep the old inventory unchanged.
                    ric_ordering = "(?) real-industrial-chemistry"
                    self.assertNotIn(ric_ordering, dependencies[target])
                    expected_dependencies.insert(expected_dependencies.index("(?) space-exploration"), ric_ordering)
                if target in ("f200", "f210"):
                    # The retained 4.7 inventory predates this MIR5 ordering
                    # correction. Current modern packages must run after SIF
                    # when it is active, so their final-stage source checks
                    # see SIF's authored promethium owner.
                    self.assertNotIn(sif_ordering, dependencies[target])
                    if target == "f210":
                        # The retained 4.7.0 receipt records its prior 2.1.18
                        # optional floors. Current F210 metadata binds both
                        # official engine-coupled dependencies to 2.1.23.
                        expected_dependencies = [
                            dependency.replace(" >= 2.1.18", " >= 2.1.23")
                            for dependency in expected_dependencies
                        ]
                    expected_dependencies.append(sif_ordering)
                    # Actual Discovery runtime handlers must precede MIR's
                    # bounded cap reconciliation. Keep the published inventory
                    # intact and assert only the named new dependency.
                    discovery_ordering = "? discovery_tree >= 1.0.10"
                    self.assertNotIn(discovery_ordering, dependencies[target])
                    offset = (expected_dependencies.index("(?) bobelectronics") + 1
                              if target == "f210" else 1)
                    expected_dependencies.insert(offset, discovery_ordering)
                    if target == "f210":
                        locomotive_ordering = "(?) Electronic_Locomotives"
                        self.assertNotIn(locomotive_ordering, dependencies[target])
                        expected_dependencies.insert(expected_dependencies.index("(?) bobtech") + 1,
                                                     locomotive_ordering)
                        # Muria authors finite7/8; Muluna can finalize their
                        # science. The explicit9 binding consumes both stages.
                        muria_ordering = ["(?) Muria", "(?) planet-muluna"]
                        for dependency in muria_ordering:
                            self.assertNotIn(dependency, dependencies[target])
                        offset = expected_dependencies.index("(?) Krastorio2-spaced-out") + 1
                        expected_dependencies[offset:offset] = muria_ordering
                        # Consume Crushing Industry's final glass/sand and
                        # unlock replacement before binding native rewards.
                        crushing_ordering = "? crushing-industry"
                        self.assertNotIn(crushing_ordering, dependencies[target])
                        expected_dependencies.append(crushing_ordering)
                    # Ferrum adds robotics science to space-capable labs in
                    # final-fixes. MIR's final lab policy must consume it.
                    ferrum_ordering = "? planet-ferrum"
                    self.assertNotIn(ferrum_ordering, dependencies[target])
                    expected_dependencies.append(ferrum_ordering)
                # 5.0.60 hides existing optional ordering declarations
                # consistently. Preserve the historical names, comparators,
                # versions and order; never make a mod a hard requirement.
                expected_dependencies = ["(?) " + dep[2:] if dep.startswith("? ") else dep
                                         for dep in expected_dependencies]
                self.assertEqual(info["factorio_version"], family)
                self.assertEqual(info["dependencies"], expected_dependencies)
                self.assertTrue(all(dep.startswith("(?) ") for dep in info["dependencies"][1:]))
                self.assertEqual(info["dependencies"][0], "base >= " + minimum)
                self.assertEqual(info["version"], current_alias(target).distribution_version)
                self.assertEqual(json.loads(files["info.json"])["version"], info["version"])
                self.assertIn(('id = "' + target + '"').encode(), files["platform/target.lua"])
                probability = "independent_probability" if target == "f210" else "probability"
                self.assertIn(('recipe_probability = "' + probability + '"').encode(), files["platform/target.lua"])
                self.assertIn(('receiver_limits = ' + str(target == "f210").lower()).encode(), files["platform/target.lua"])
                reduced = target not in ("f200", "f210")
                self.assertEqual("research/historical_direct.lua" in files, reduced)
                self.assertEqual("runtime/bootstrap.lua" in files, not reduced)
                self.assertEqual("research/modern.lua" in files, not reduced)
                self.assertEqual(any(path.startswith("adapters/") for path in files), reduced)
                checkpoint = "research/worker_storage_checkpoint.lua"
                self.assertEqual(checkpoint in files, not reduced or target == "f110")
                self.assertEqual("research/native_credit_contracts.lua" in files, not reduced)
                self.assertEqual("runtime/prepared_recipe_checkpoint.lua" in files, not reduced)
                if checkpoint in files:
                    self.assertNotIn(b"mir-prepare-legacy-worker", files[checkpoint])
                self.assertFalse(any(path.rsplit("/", 1)[-1] == "worker_storage_preparation.lua" for path in files))
                self.assertEqual(b".register_source()" in files["control.lua"], target == "f110")
                self.assertIn("api/v1/data.lua", files)
                self.assertIn("api/v1/runtime.lua", files)
                if target == "f018":
                    for literal in (
                        'id = "f018"', 'factorio_version = "0.18"', 'minimum_base = "0.18.47"',
                        "reduced = true", "research_levels = true", "recipe_productivity = false",
                        'recipe_probability = "probability"', "productivity_ignores_stats = false",
                        "receiver_limits = false", "cargo_research = false",
                    ):
                        self.assertIn(literal.encode(), files["platform/target.lua"])
                    self.assertEqual(
                        {name: files[name] for name in pack.ENTRYPOINTS},
                        {
                            "data.lua": b'require("adapters.reduced.data").apply()\n',
                            "settings.lua": b'require("adapters.reduced.settings").apply()\n',
                            "data-final-fixes.lua": b'require("adapters.reduced.data-final-fixes").apply()\n',
                            "control.lua": b'require("adapters.reduced.control").apply()\n',
                        },
                    )
                    self.assertNotIn("data-updates.lua", files)
                    self.assertNotIn("presentation/library.lua", files)
                expected_migrations = dict(PUBLISHED_473_SHARED_MIGRATION_SHA256)
                if target == "f210":
                    expected_migrations[F210_ONLY_MIGRATION] = PUBLISHED_473_F210_MIGRATION_SHA256
                if target in F110_PLUS_MIGRATION_TARGETS:
                    expected_migrations[F110_PLUS_MIGRATION] = F110_PLUS_MIGRATION_SHA256
                actual_migrations = {path for path in files if path.startswith("migrations/")}
                self.assertEqual(actual_migrations, set(expected_migrations))
                for path, expected_sha256 in expected_migrations.items():
                    self.assertEqual(hashlib.sha256(files[path]).hexdigest().upper(), expected_sha256)

                # Target selection removes only engine-inapplicable migration
                # members; all retained player members remain byte-identical.
                source_files = {
                    path.relative_to(source).as_posix(): path.read_bytes()
                    for path in source.rglob("*")
                    if path.is_file() and pack.admitted(path.relative_to(source).as_posix())
                }
                editions, _ = pack.read_editions(source)
                unfiltered_info = json.loads(source_files["info.json"])
                unfiltered = pack.select_edition(source_files, unfiltered_info, target, editions)
                # Preserve the independently pinned published filename while
                # the editable source uses its canonical source-release label.
                unfiltered[F110_PLUS_MIGRATION] = unfiltered.pop("migrations/more-infinite-research_5.0.0.json")
                unfiltered["info.json"] = (json.dumps(unfiltered_info, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
                excluded = set()
                if target != "f210":
                    excluded.add(F210_ONLY_MIGRATION)
                if target not in F110_PLUS_MIGRATION_TARGETS:
                    excluded.add(F110_PLUS_MIGRATION)
                self.assertEqual(set(unfiltered) - set(files), excluded)
                self.assertEqual({path: value for path, value in files.items() if path not in excluded},
                                 {path: value for path, value in unfiltered.items() if path not in excluded})
                for name in files:
                    self.assertFalse(name.startswith(("source/", "targets/", "tests/", "spec/")))

    def test_canonical_migration_source_keeps_one_published_identity_and_unchanged_bytes(self):
        source = ROOT / "source"
        canonical = "migrations/more-infinite-research_5.0.0.json"
        self.assertTrue((source / canonical).is_file())
        self.assertFalse((source / F110_PLUS_MIGRATION).exists())
        body = (source / canonical).read_bytes()
        self.assertEqual(hashlib.sha256(body).hexdigest().upper(), F110_PLUS_MIGRATION_SHA256)
        files = {"info.json": (source / "info.json").read_bytes(), canonical: body}
        before = dict(files)
        _, rows = pack.members(source, committed_files=files)
        emitted = dict(rows)
        self.assertEqual(files, before, "aliasing mutated caller-owned frozen inputs")
        self.assertNotIn(canonical, emitted)
        self.assertEqual(emitted[F110_PLUS_MIGRATION], body)
        self.assertEqual([name for name in emitted if name.startswith("migrations/")], [F110_PLUS_MIGRATION])

    def test_historical_migration_source_and_foreign_fixture_are_not_rewritten(self):
        source = ROOT / "source"
        canonical = "migrations/more-infinite-research_5.0.0.json"
        body = (source / canonical).read_bytes()
        legacy = {"info.json": (source / "info.json").read_bytes(), F110_PLUS_MIGRATION: body}
        _, rows = pack.members(source, committed_files=legacy)
        self.assertEqual(dict(rows)[F110_PLUS_MIGRATION], body)
        self.assertNotIn(canonical, dict(rows))
        foreign_info = json.loads(legacy["info.json"])
        foreign_info["name"] = "independent-fixture"
        foreign = {"info.json": json.dumps(foreign_info).encode(), canonical: body}
        _, rows = pack.members(source, committed_files=foreign)
        self.assertIn(canonical, dict(rows))
        self.assertNotIn(F110_PLUS_MIGRATION, dict(rows))

    def test_ambiguous_migration_aliases_refuse_before_creating_an_archive(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            (source / "migrations").mkdir(parents=True)
            metadata = (ROOT / "source/info.json").read_bytes()
            (source / "info.json").write_bytes(metadata)
            body = b'{"technology": [["laser-turret-speed-8", "laser-shooting-speed-8"]]}\n'
            for name in ("more-infinite-research_5.0.0.json", "more-infinite-research_5.0.11000.json"):
                (source / "migrations" / name).write_bytes(body)
            output = root / ("more-infinite-research_" + json.loads(metadata)["version"] + ".zip")
            with self.assertRaisesRegex(ValueError, "Ambiguous canonical and published migration"):
                pack.build(source, output)
            self.assertFalse(output.exists())

    def test_early_target_selection_excludes_all_normal_migration_members(self):
        source = ROOT / "source"
        editions, _ = pack.read_editions(source, target_record=pack.EARLY_TARGET_RECORD)
        for target in sorted(editions):
            with self.subTest(target=target):
                _, rows = pack.members(source, target=target, editions=editions,
                                       target_record=pack.EARLY_TARGET_RECORD)
                self.assertFalse(any(path.startswith("migrations/") for path, _ in rows))

    def test_f210_engine_coupled_optional_minima_match_the_selected_base_floor(self):
        editions, _ = pack.read_editions(ROOT / "source")
        minimum = editions["f210"]["minimum_base"]
        source_info = json.loads((ROOT / "source/info.json").read_text())
        _, rows = pack.members(ROOT / "source", target="f210")
        packaged_info = json.loads(dict(rows)["info.json"])
        expected = {"(?) recycler >= " + minimum, "(?) space-age >= " + minimum}
        for info in (source_info, packaged_info):
            self.assertTrue(expected.issubset(info["dependencies"]))

    def test_unimplemented_unknown_and_arbitrary_edition_versions_refuse_before_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            for target in ("f005", "../f210"):
                output = Path(temporary) / target.replace("/", "_") / "more-infinite-research_5.0.20000.zip"
                with self.assertRaises(ValueError):
                    pack.build(ROOT / "source", output, target=target)
                self.assertFalse(output.exists())
                self.assertFalse(output.parent.exists())
            with self.assertRaises(ValueError):
                pack.members(ROOT / "source", version="5.0.01501", target="f015")
            editions, _ = pack.read_editions(ROOT / "source")
            editions["f200"]["source_available"] = False
            with self.assertRaisesRegex(ValueError, "adaptation remains incomplete"):
                pack.members(ROOT / "source", target="f200", editions=editions)

    def test_generic_local_mir_version_updates_only_its_declared_runtime_target(self):
        source = ROOT / "source"
        source_info, source_rows = pack.members(source)
        source_files = dict(source_rows)
        selected_info, selected_rows = pack.members(source, target="f210")

        local_version = "6.1.21002"
        local_info, local_rows = pack.members(source, version=local_version)
        local_files = dict(local_rows)

        self.assertEqual(local_info["version"], local_version)
        self.assertEqual(json.loads(local_files["info.json"])["version"], local_version)
        self.assertIn(b"Version: 6.1.2\n", local_files["changelog.txt"])
        self.assertNotIn(local_version.encode("ascii"), local_files["changelog.txt"])
        expected_target = source_files["platform/target.lua"].replace(
            source_info["version"].encode("ascii"), local_version.encode("ascii"))
        self.assertEqual(local_files["platform/target.lua"], expected_target)
        changed = {"info.json", "changelog.txt", "platform/target.lua"}
        self.assertEqual({name: data for name, data in local_files.items() if name not in changed},
                         {name: data for name, data in source_files.items() if name not in changed})

        # A generic local-version call cannot alter selected-target materialization.
        selected_after_info, selected_after_rows = pack.members(source, target="f210")
        self.assertEqual((selected_after_info, selected_after_rows), (selected_info, selected_rows))

        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "wrong/more-infinite-research_5.0.20000.zip"
            for wrong_edition in ("5.0.20000", "5.0.01501"):
                with self.subTest(version=wrong_edition):
                    with self.assertRaisesRegex(ValueError, "different MIR edition"):
                        pack.build(source, output, version=wrong_edition)
                    self.assertFalse(output.exists())
                    self.assertFalse(output.parent.exists())

    def test_generic_local_mir_version_refuses_malformed_target_contract_and_leaves_fixture_lua_raw(self):
        source = ROOT / "source"
        _, rows = pack.members(source)
        files = dict(rows)
        target = files["platform/target.lua"]
        malformed = {
            "missing": target.replace(b"distribution_version", b"distribution_verson"),
            "duplicate": target + b'\n  distribution_version="5.0.21000",\n',
            "missing-id": target.replace(b"id=", b"edition="),
            "duplicate-id": target + b'\n  id="f210",\n',
            "malformed-duplicate-id": target + b'\n  id="poison",\n',
            "wrong-source-codec": target.replace(b'id="f210"', b'id="f200"'),
            "malformed-duplicate-version": target + b'\n  distribution_version="poison",\n',
        }
        for name, broken_target in malformed.items():
            with self.subTest(contract=name):
                broken = dict(files, **{"platform/target.lua": broken_target})
                with self.assertRaisesRegex(ValueError, "source target"):
                    pack.members(source, version="5.0.21001", committed_files=broken)
                if name.startswith("malformed-duplicate"):
                    with tempfile.TemporaryDirectory() as temporary:
                        fixture = Path(temporary) / "source"
                        (fixture / "platform").mkdir(parents=True)
                        (fixture / "info.json").write_bytes(files["info.json"])
                        (fixture / "data.lua").write_text("data:extend({})\n")
                        (fixture / "platform/target.lua").write_bytes(broken_target)
                        output = Path(temporary) / "never/more-infinite-research_5.0.21001.zip"
                        with self.assertRaisesRegex(ValueError, "source target"):
                            pack.build(fixture, output, version="5.0.21001")
                        self.assertFalse(output.exists())
                        self.assertFalse(output.parent.exists())

        with tempfile.TemporaryDirectory() as temporary:
            fixture = Path(temporary) / "fixture"
            (fixture / "platform").mkdir(parents=True)
            (fixture / "info.json").write_text(json.dumps({"name": "test-fixture", "version": "0.1.0"}))
            (fixture / "data.lua").write_text("data:extend({})\n")
            decoy = b'return { id="f210", distribution_version="0.1.0" }\n'
            (fixture / "platform/target.lua").write_bytes(decoy)
            _, fixture_rows = pack.members(fixture, version="0.2.0")
            fixture_files = dict(fixture_rows)
            self.assertEqual(fixture_files["platform/target.lua"], decoy)
            self.assertEqual(json.loads(fixture_files["info.json"])["version"], "0.2.0")

    def test_selected_edition_missing_module_refuses_instead_of_shipping_broken_imports(self):
        source = ROOT / "source"
        _, rows = pack.members(source)
        files = dict(rows)
        del files["adapters/reduced/control.lua"]
        with self.assertRaisesRegex(ValueError, "missing source dependency"):
            pack.members(source, committed_files=files, target="f015")

    def test_committed_target_record_is_frozen_with_the_player_source_and_refuses_dirty_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            alias = current_alias("f210")
            package_version = alias.distribution_version
            package_root = alias.archive_root
            def git(*arguments):
                return subprocess.check_output(["git", "-C", str(root), *arguments])
            git("init", "-q")
            git("config", "user.name", "Package test")
            git("config", "user.email", "package-test@example.invalid")
            source = root / "player"
            for name in [*pack.ENTRYPOINTS, "api/v1/data.lua", "api/v1/runtime.lua", "platform/target.lua"]:
                file = source / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("return {}\n")
            (source / "info.json").write_text(json.dumps({"name":"more-infinite-research",
                "version":package_version,"factorio_version":"2.1","dependencies":["base >= 2.1.23"]}))
            for name in ("LICENSE", "thumbnail.png", "changelog.txt"):
                destination = source / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / "source" / name, destination)
            edition = root / pack.TARGET_RECORD
            edition.parent.mkdir(parents=True)
            original = (ROOT / pack.TARGET_RECORD).read_bytes()
            edition.write_bytes(original)
            git("add", ".")
            git("commit", "-qm", "frozen player and edition")
            commit = git("rev-parse", "HEAD").decode().strip()
            record = pack.build(source, root / "out" / (package_root + ".zip"),
                                revision=commit, target="f210")
            self.assertEqual(record["edition_record_sha256"], hashlib.sha256(original).hexdigest())
            self.assertEqual(record["source_commit"], commit)
            self.assertEqual(record["target"], "f210")
            self.assertEqual(record["target_record"], pack.TARGET_RECORD)
            with zipfile.ZipFile(record["archive"]) as archive:
                info = json.loads(archive.read(package_root + "/info.json"))
                self.assertEqual(info["dependencies"], ["base >= 2.1.23"])
            edition.write_text('{"schema":1,"targets":{}}\n')
            git("add", edition.relative_to(root).as_posix())
            rejected = root / "dirty" / (package_root + ".zip")
            with self.assertRaisesRegex(ValueError, "target record differs from the frozen revision"):
                pack.build(source, rejected, revision=commit, target="f210")
            self.assertFalse(rejected.exists())
            self.assertEqual(edition.read_text(), '{"schema":1,"targets":{}}\n')

    def test_staged_and_canonical_target_record_layouts_have_identical_selected_members(self):
        with tempfile.TemporaryDirectory() as temporary:
            temporary = Path(temporary)
            staged_repository = temporary / "staged"
            canonical_repository = temporary / "canonical"
            staged_repository.mkdir()
            canonical_repository.mkdir()
            staged_commit = self._write_layout_repository(
                staged_repository, Path("source/mir5"), Path("targets/mir5/editions.json"))
            canonical_commit = self._write_layout_repository(
                canonical_repository, Path("source"), Path("targets/editions.json"))
            editions = json.loads((ROOT / pack.TARGET_RECORD).read_bytes())["targets"]
            self.assertEqual(set(editions), {"f013", "f014", "f015", "f016", "f017", "f018", "f100", "f110", "f200", "f210"})
            for target_id, edition in editions.items():
                with self.subTest(target=target_id):
                    alias = current_alias(target_id)
                    version = alias.distribution_version
                    member_root = alias.archive_root
                    filename = alias.archive_name
                    staged = pack.build(
                        staged_repository / "source/mir5", staged_repository / "out" / filename,
                        revision=staged_commit, target=target_id, target_record="targets/mir5/editions.json")
                    canonical = pack.build(
                        canonical_repository / "source", canonical_repository / "out" / filename,
                        revision=canonical_commit, target=target_id, target_record="targets/editions.json")
                    self.assertEqual(staged["target_record"], "targets/mir5/editions.json")
                    self.assertEqual(canonical["target_record"], "targets/editions.json")
                    self.assertEqual(staged["edition_record_sha256"], canonical["edition_record_sha256"])
                    self.assertEqual(staged["members"], canonical["members"])
                    self.assertEqual(staged["sha256"], canonical["sha256"])
                    self.assertEqual(staged["version"], version)
                    with zipfile.ZipFile(canonical["archive"]) as archive:
                        info = json.loads(archive.read(member_root + "/info.json"))
                        target = archive.read(member_root + "/platform/target.lua")
                        names = archive.namelist()
                    self.assertEqual(info["factorio_version"], edition["factorio_version"])
                    self.assertEqual(info["dependencies"][0], "base >= " + edition["minimum_base"])
                    self.assertIn(('id = "' + target_id + '"').encode(), target)
                    self.assertFalse(any("/tools/" in name or "/tests/" in name for name in names))

    def test_target_record_path_refuses_external_or_ambiguous_repository_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            commit = self._write_layout_repository(root, Path("source"), Path(pack.TARGET_RECORD))
            for value in (
                root.parent / "external-editions.json",
                "../targets/editions.json",
                "targets/../targets/editions.json",
                "source/editions.json",
                "targets//editions.json",
            ):
                with self.subTest(target_record=str(value)):
                    output = root / ("out-" + str(len(str(value)))) / "more-infinite-research_5.0.20000.zip"
                    with self.assertRaisesRegex(ValueError, "Target record"):
                        pack.build(source, output, revision=commit, target="f200", target_record=value)
                    self.assertFalse(output.exists())

    def test_every_edition_gets_the_complete_master_history_and_preserves_player_assets(self):
        source = ROOT / "source"
        source_version = current_source_release()
        recovered = json.loads((ROOT / "spec/inventory/package-presentation-472.json").read_bytes())
        self.assertEqual(recovered["sums_sha256"], "5DF0282024F4CA376CBA56E6E848F8512D768E1520D47E1C6AD257567BC561A9")
        self.assertEqual(len(recovered["records"]), 9)
        latest = json.loads((ROOT / "spec/inventory/package-presentation-473.json").read_bytes())
        self.assertEqual(latest["release_tag"], "v4.7.3")
        self.assertEqual(latest["published_source"], "8643cc91bc915e008556a5315dbb0a743247e7ab")
        self.assertEqual(latest["sums_sha256"], "D46F37750BAF0ED950E1F87EAC458726555171B10BE4562E0C90EFDB96D6CBFF")
        latest_records = {record["target"]: record for record in latest["records"]}
        self.assertEqual(len(latest["records"]), 9)
        self.assertEqual(set(latest_records), {record["target"] for record in recovered["records"]})
        entry = (source / "changelog.txt").read_bytes()
        self.assertLessEqual(max(map(len, entry.splitlines())), 132)
        masters = json.loads((ROOT / "spec/inventory/changelog-history.json").read_bytes())
        prior = {row["target"]: row for row in masters["prior_edition_histories"]}
        for record in recovered["records"]:
            with self.subTest(target=record["target"]):
                info, rows = pack.members(source, target=record["target"])
                files = dict(rows)
                current = latest_records[record["target"]]
                self.assertEqual(prior[record["target"]]["path"], current["source"])
                self.assertEqual(prior[record["target"]]["bytes"], current["bytes"])
                self.assertEqual(prior[record["target"]]["sha256"], current["history_sha256"])
                self.assertEqual(current["previous_history_bytes"], record["bytes"])
                self.assertEqual(current["previous_history_sha256"], record["history_sha256"])
                self.assertEqual(current["license_sha256"], record["license_sha256"])
                self.assertEqual(files["changelog.txt"], entry)
                self.assertTrue(files["changelog.txt"].startswith(
                    ("-" * 99 + "\nVersion: " + source_version + "\n").encode("utf-8")))
                self.assertEqual(files["changelog.txt"].count(b"Version: 1.0.0\n"), 1)
                self.assertNotIn(b"Version: 1.9.5\n", files["changelog.txt"])
                self.assertEqual(hashlib.sha256(files["LICENSE"]).hexdigest().upper(), record["license_sha256"])
                self.assertEqual(files["thumbnail.png"], (source / "thumbnail.png").read_bytes())
                self.assertFalse(any(name.startswith("presentation/changelog/") for name in files))

    def test_missing_shared_history_or_asset_is_not_a_partial_player_package(self):
        source = ROOT / "source"
        files = {path.relative_to(source).as_posix(): path.read_bytes()
                 for path in source.rglob("*") if path.is_file() and pack.admitted(path.relative_to(source).as_posix())}
        for required in ("LICENSE", "thumbnail.png", "changelog.txt"):
            with self.subTest(missing=required):
                broken = dict(files)
                del broken[required]
                with self.assertRaisesRegex(ValueError, "missing player presentation"):
                    pack.members(source, committed_files=broken, target="f200")

        for corrupt in (b"Version: 5.0.1\n", files["changelog.txt"] * 2):
            broken = dict(files, **{"changelog.txt": corrupt})
            with self.assertRaisesRegex(ValueError, "source-version header"):
                pack.members(source, committed_files=broken, target="f200")

    def test_committed_build_ignores_dirty_untracked_and_line_ending_worktree_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            repository = Path(temporary)
            def git(*arguments):
                return subprocess.check_output(["git", "-C", str(repository), *arguments])
            git("init", "-q")
            git("config", "user.name", "Package test")
            git("config", "user.email", "package-test@example.invalid")
            source = repository / "player"
            source.mkdir()
            (source / "info.json").write_text(json.dumps({"name": "test-fixture", "version": "0.1.0"}))
            (source / "data.lua").write_bytes(b"return 'committed'\n")
            git("add", ".")
            git("commit", "-qm", "fixture")
            commit = git("rev-parse", "HEAD").decode().strip()
            (source / "data.lua").write_bytes(b"error('dirty')\r\n")
            (source / "new.lua").write_text("error('untracked')")
            output = repository / "package/test-fixture_0.1.0.zip"
            record = pack.build(source, output, revision=commit)
            self.assertEqual(record["source_commit"], commit)
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(archive.read("test-fixture_0.1.0/data.lua"), b"return 'committed'\n")
                self.assertNotIn("test-fixture_0.1.0/new.lua", archive.namelist())
            self.assertEqual((source / "data.lua").read_bytes(), b"error('dirty')\r\n")
            self.assertTrue((source / "new.lua").is_file())
            with self.assertRaises(ValueError):
                pack.build(repository, repository / "invalid/test-fixture_0.1.0.zip", revision=commit)

    def test_f200_fixture_metadata_is_raw_git_pinned_with_exact_members_and_provenance(self):
        source = ROOT / "tests/fixtures/profile-native-witness"
        root = "mir-fixture-mir5-profile-native-witness_0.1.0"
        selected_path = "tests/fixtures/profile-native-witness/info-f200.json"
        revision = self._git(ROOT, "rev-parse", "HEAD").decode().strip()
        selected_raw = self._git(ROOT, "show", revision + ":" + selected_path)
        selected_blob = self._git(ROOT, "rev-parse", revision + ":" + selected_path).decode().strip()
        canonical_raw = self._git(
            ROOT, "show", revision + ":tests/fixtures/profile-native-witness/info.json")
        expected_paths = ["control.lua", "data-final-fixes.lua", "info.json", "settings.lua", "witness.lua"]
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / (root + ".zip")
            record = json.loads(subprocess.check_output([
                sys.executable, str(ROOT / "tools/package.py"), "--source", str(source), "--revision",
                revision, "--fixture-info", "info-f200.json", "--output", str(output),
            ], text=True))
            self.assertEqual(record["source_commit"], revision)
            self.assertEqual(record["fixture_info"], {
                "source_path": "info-f200.json", "source_blob": selected_blob,
                "sha256": hashlib.sha256(selected_raw).hexdigest(), "bytes": len(selected_raw),
                "output_path": "info.json",
            })
            self.assertEqual([member["path"] for member in record["members"]], expected_paths)
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(archive.namelist(), [root + "/" + path for path in expected_paths])
                self.assertEqual(archive.read(root + "/info.json"), selected_raw)
                self.assertEqual(archive.getinfo(root + "/info.json").CRC,
                                 zlib.crc32(selected_raw) & 0xffffffff)
                for path in expected_paths:
                    source_path = selected_path if path == "info.json" else (
                        "tests/fixtures/profile-native-witness/" + path)
                    self.assertEqual(archive.read(root + "/" + path), self._git(
                        ROOT, "show", revision + ":" + source_path))
            default_output = Path(temporary) / "default" / (root + ".zip")
            default = pack.build(source, default_output, revision=revision)
            self.assertNotIn("fixture_info", default)
            with zipfile.ZipFile(default_output) as archive:
                self.assertEqual(archive.read(root + "/info.json"), canonical_raw)

    def test_f200_fixture_metadata_ignores_dirty_worktree_alternate(self):
        with tempfile.TemporaryDirectory() as temporary:
            repository = Path(temporary)
            source, commit = self._write_fixture_metadata_repository(repository)
            committed = self._git(repository, "show", commit + ":tests/fixtures/fixture/info-f200.json")
            (source / "info-f200.json").write_bytes(b'{"name":"dirty","version":"99.0.0"}\r\n')
            output = repository / "out" / "metadata-fixture_0.1.0.zip"
            record = pack.build(source, output, revision=commit, fixture_info="info-f200.json")
            self.assertEqual(record["source_commit"], commit)
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(archive.read("metadata-fixture_0.1.0/info.json"), committed)
            self.assertEqual((source / "info-f200.json").read_bytes(), b'{"name":"dirty","version":"99.0.0"}\r\n')

    def test_f200_fixture_metadata_refuses_untracked_mismatched_player_and_conflicting_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            repository = Path(temporary)
            source, commit = self._write_fixture_metadata_repository(repository, alternate=False)
            (source / "info-f200.json").write_text(
                '{"name":"metadata-fixture","version":"0.1.0","factorio_version":"2.0"}\n', encoding="utf-8")
            output = repository / "out" / "metadata-fixture_0.1.0.zip"
            with self.assertRaisesRegex(ValueError, "not tracked"):
                pack.build(source, output, revision=commit, fixture_info="info-f200.json")
            self.assertFalse(output.exists())

            source, commit = self._write_fixture_metadata_repository(
                repository / "mismatched", alternate={
                    "name": "other-fixture", "version": "0.1.0", "factorio_version": "2.0"})
            with self.assertRaisesRegex(ValueError, "canonical fixture name and version"):
                pack.build(source, repository / "mismatched/out/metadata-fixture_0.1.0.zip",
                           revision=commit, fixture_info="info-f200.json")
            source, commit = self._write_fixture_metadata_repository(
                repository / "wrong-line", alternate={
                    "name": "metadata-fixture", "version": "0.1.0", "factorio_version": "2.1"})
            with self.assertRaisesRegex(ValueError, "canonical F210 and alternate F200"):
                pack.build(source, repository / "wrong-line/out/metadata-fixture_0.1.0.zip",
                           revision=commit, fixture_info="info-f200.json")
            source, commit = self._write_fixture_metadata_repository(
                repository / "player-name", name=pack.MIR_PLAYER_NAME)
            with self.assertRaisesRegex(ValueError, "does not package MIR player source"):
                pack.build(source, repository / "player-name/out/more-infinite-research_0.1.0.zip",
                           revision=commit, fixture_info="info-f200.json")

            source, commit = self._write_fixture_metadata_repository(repository / "conflicts")
            with self.assertRaisesRegex(ValueError, "requires --revision"):
                pack.build(source, repository / "requires/metadata-fixture_0.1.0.zip",
                           fixture_info="info-f200.json")
            with self.assertRaisesRegex(ValueError, "only info-f200.json"):
                pack.build(source, repository / "traversal/metadata-fixture_0.1.0.zip", revision=commit,
                           fixture_info="../info.json")
            with self.assertRaisesRegex(ValueError, "does not permit --version"):
                pack.build(source, repository / "version/metadata-fixture_0.1.0.zip", revision=commit,
                           version="0.2.0", fixture_info="info-f200.json")
            with self.assertRaisesRegex(ValueError, "does not permit --target"):
                pack.build(source, repository / "target/metadata-fixture_0.1.0.zip", revision=commit,
                           target="f200", fixture_info="info-f200.json")
            with self.assertRaisesRegex(ValueError, "requires a direct tests/fixtures source"):
                pack.build(ROOT / "source", repository / "player/more-infinite-research_5.0.20014.zip",
                           revision=self._git(ROOT, "rev-parse", "HEAD").decode().strip(), fixture_info="info-f200.json")

    def test_reproducible_members_and_fixture_version(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            source = directory / "source"
            source.mkdir()
            (source / "info.json").write_text(json.dumps({"name": "test-fixture", "version": "0.1.0"}))
            (source / "data.lua").write_text("data:extend({})\n")
            (source / "README.md").write_text("developer instructions")
            (source / "tests").mkdir()
            (source / "tests/leak.lua").write_text("error('developer-only')")
            first = directory / "one/test-fixture_0.2.0.zip"
            second = directory / "two/test-fixture_0.2.0.zip"
            a = pack.build(source, first, "0.2.0")
            b = pack.build(source, second, "0.2.0")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(a["sha256"], b["sha256"])
            with zipfile.ZipFile(first) as archive:
                self.assertEqual(archive.namelist(), ["test-fixture_0.2.0/data.lua", "test-fixture_0.2.0/info.json"])
                self.assertEqual(json.loads(archive.read("test-fixture_0.2.0/info.json"))["version"], "0.2.0")
            self.assertEqual(json.loads((source / "info.json").read_text())["version"], "0.1.0")
            with self.assertRaises(FileExistsError):
                pack.build(source, first, "0.2.0")

    def test_only_top_level_migration_json_is_admitted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            (source / "migrations" / "nested").mkdir(parents=True)
            (source / "info.json").write_text(json.dumps({"name": "test-fixture", "version": "0.1.0"}))
            (source / "data.lua").write_text("data:extend({})\n")
            (source / "migrations" / "more-infinite-research_4.7.0.json").write_bytes(b'{"technology": []}\n')
            (source / "migrations" / "nested" / "not-a-factorio-migration.json").write_text("{}\n")
            (source / "unrelated.json").write_text("{}\n")
            output = root / "package/test-fixture_0.1.0.zip"
            pack.build(source, output)
            with zipfile.ZipFile(output) as archive:
                names = archive.namelist()
            self.assertIn("test-fixture_0.1.0/migrations/more-infinite-research_4.7.0.json", names)
            self.assertNotIn("test-fixture_0.1.0/migrations/nested/not-a-factorio-migration.json", names)
            self.assertNotIn("test-fixture_0.1.0/unrelated.json", names)

    def test_archive_identity_mismatch_is_refused_before_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "source"
            source.mkdir()
            (source / "info.json").write_text(json.dumps({"name": "test-fixture", "version": "0.1.0"}))
            output = Path(temporary) / "wrong.zip"
            with self.assertRaises(ValueError):
                pack.build(source, output)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
