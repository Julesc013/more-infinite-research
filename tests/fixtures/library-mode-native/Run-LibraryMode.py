"""Narrow scenario adapter over an authenticated retained saved-view actor.

The retained actor remains unedited and owns display/process/capture/input
and teardown. This module only selects the fresh exact scope and assertions.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import secrets
import sys
import time


GEAR = "recipe-prod-research_gears-1"
MIR = "15BE14DCF6BF19A123CC5A663E99D3AF1D8F5AAACD3CEB46A05CA92B8879C7E2"
ENGINE = "1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF"
STEPS = tuple(f"{role}-{phase}" for role in ("en", "de")
              for phase in ("intro", "library", "focus", "query", "mode-open", "mode-choice")) + ("en-restart", "de-restart")
STATUS = "observed-exact-5058-two-client-mode-cold-host"
CONSOLE_WARNING = "Using Lua console commands will disable achievements. Please repeat the command to proceed."
CONSOLE_READY = "MIR558-LIBRARY-MODE-CONSOLE-READY"


def load_retained(path):
    spec = importlib.util.spec_from_file_location("mir_retained_views", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def scenario(m):
    require = m.require

    class ModeActor(m.Case):
        def config(self, role):
            path, write_root = super().config(role)
            # Transport roles remain client-en/client-de for the canonical
            # leaf; both actual player clients use English.
            text, count = re.subn(r"(?m)^locale=.*$", "locale=en", path.read_text(encoding="utf8"))
            require(count == 1, "language anchor differs")
            path.write_text(text, encoding="utf8")
            return path, write_root

        def verify_selection(self):
            profile = m.load(m.pin(self.p["profile"]))
            expected = self.p["active_mods"]
            selection = {r["name"]: r["version"] for r in profile["mods"] if r["enabled"]}
            require(profile["target"] == "f210" and profile["settings_mode"] == "Defaults"
                    and profile["engine"]["sha256"] == ENGINE and selection == expected, "exact fresh profile differs")
            library = Path(self.p["library"])
            control = m.load(library / "mod-list.json")
            require({r["name"]: r.get("version") for r in control["mods"] if r["enabled"] and r["name"] != "core"}
                    == expected, "activated closure differs")
            wanted = {f"{name}_{version}.zip" for name, version in expected.items() if name != "base"}
            require({Path(row["path"]).name for row in self.p["archives"]} == wanted, "archive closure differs")
            for row in self.p["archives"]:
                archive = m.pin(row)
                require(archive.parent == library and profile["archive_sha256"][archive.name] == row["sha256"],
                        "active archive differs")
            require(profile["archive_sha256"]["more-infinite-research_5.0.21058.zip"] == MIR, "published MIR differs")

        def compose(self):
            result = super().compose()
            result["kind"] = "MIR558LibraryModeCompositionV1"
            result["future_named_save"]["name"] = "mir558-library-mode"
            return result

        def verify_composition(self, expected):
            path = self.root / "actor-compose-result.json"
            r = m.load(path)
            require(m.digest(path) == expected and r["kind"] == "MIR558LibraryModeCompositionV1"
                    and r["status"] == "composed-zero-native" and r["packet_sha256"] == m.digest(self.packet_path)
                    and r["factorio_processes"] == r["display_processes"] == r["input_events"] == 0
                    and r["future_steps"] == list(STEPS)
                    and r["future_named_save"] == {"name": "mir558-library-mode", "probe_sha256": self.p["save_probe"]["sha256"], "count": 1},
                    "composition receipt differs")
            actual = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()}
            require(actual == {r["path"] for r in r["files"]} | {"actor-compose-result.json"}, "composed closure differs")
            for row in r["files"]:
                p = self.root / row["path"]
                require(p.is_relative_to(self.root) and m.regular(p).st_size == row["bytes"] and m.digest(p) == row["sha256"],
                        "composed input changed")
            m.write(self.root / "actor-execute-started.json", {"packet_sha256": m.digest(self.packet_path), "composition_sha256": expected})

        def observe(self):
            frame = m.read_observation(self, "observe_lua")
            world = frame["world"]
            if hasattr(self, "world"):
                require(world == self.world, "native availability or queue changed during presentation")
            return frame

        def confirm_console(self, generation):
            # Only the disposable fixture's own loopback server. Preserve the
            # actual receipt, including the warning/replay when it is required.
            env = dict(__import__('os').environ, MIR_LIBRARY_TEST_RCON=self.test_password)
            stdout = self.root / ("server.stdout.log" if generation == "initial" else "server-restarted.stdout.log")
            raw = self.command(["/usr/bin/pwsh", "-NoProfile", "-NonInteractive", "-File",
                m.pin(self.p["confirm_console"]), "-RconHelper", m.pin(self.p["rcon_helper"]),
                "-Port", str(m.RCON_PORT), "-ServerStdout", stdout], env)
            receipt = json.loads(raw)
            m.write(self.root / f"console-{generation}-confirmation.json", receipt)
            commands = receipt["commands"]
            observed = receipt["new_stdout"]
            require(receipt["closed"] and receipt["loopback_only"] and all(c["succeeded"] for c in receipt["cleanup_facts"])
                    and receipt["command_attempts"] == len(commands) in (1, 2)
                    and all(c["complete"] for c in commands) and observed["stdout_path"] == str(stdout)
                    and observed["replayed"] == (len(commands) == 2), "console confirmation protocol differs")
            if len(commands) == 2:
                import hashlib
                attempt = '[WARNING] Player <server> tried using the command "rcon.print("MIR558-LIBRARY-MODE-CONSOLE-READY")".'
                warning = '[WARNING] ' + CONSOLE_WARNING
                suffix = observed["suffix"]
                pair = r"(?m)^(?P<stamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) " + re.escape(attempt) + r"\r?\n(?P=stamp) " + re.escape(warning) + r"\r?\n"
                require(commands[0]["response"]["payload_text"].strip() in ("", CONSOLE_WARNING)
                        and suffix.count(attempt) == suffix.count(warning) == len(re.findall(pair, suffix)) == 1
                        and len(suffix.encode()) == observed["suffix_bytes"]
                        and hashlib.sha256(suffix.encode()).hexdigest().upper() == observed["suffix_sha256"]
                        and commands[0]["command_sha256"] == commands[1]["command_sha256"], "unapproved console replay")
            require(commands[-1]["response"]["payload_text"].strip() == CONSOLE_READY, "console confirmation refused")

        def joined(self, role):
            def observed():
                clients = self.observe()["clients"]
                return clients.get(role) if isinstance(clients, dict) else False
            return self.wait(observed, f"{role} joined", 55)

        def pair(self):
            f = self.observe()
            require(f["connected"] == 2 and set(f["clients"]) == {"en", "de"}, "two live clients required")
            a, b = (f["clients"][key] for key in ("en", "de"))
            require(a["player_index"] != b["player_index"] and all(r["locale"] == "en" and r["force"] == "player" for r in (a, b)),
                    "distinct English shared-force clients required")
            return f

        def exercise(self, role, phase, allowed):
            index = len(self.transcript)
            require(STEPS[index] == f"{role}-{phase}", "exact action order differs")
            stem = f"{index:02d}-{role}-{phase}"
            before = self.observe()
            capture = self.capture(role, stem + "-before")
            target = self.root / "commands" / (stem + ".json")
            m.write(self.root / f"point-{index:02d}-request.json", {"ordinal": index, "role": role, "step": phase,
                "capture": capture, "command_path": str(target), "before": before["clients"][role], "allowed": list(allowed)})
            self.wait(target.exists, "live capture-reviewed input", 85)
            m.pin(capture)
            cmd = m.load(target)
            require(cmd["ordinal"] == index and cmd["capture_sha256"] == capture["sha256"] and cmd["action"] in allowed,
                    "capture/action binding differs")
            review = m.load(target.with_suffix(".review.json"))
            require(review["command_sha256"] == m.digest(target) and review["capture_sha256"] == capture["sha256"]
                    and review["visual_review"], "missing exact point review")
            if cmd["action"] == "text":
                require(cmd["text"] == self.p["query"], "only admitted queue query may be typed")
            if phase == "library" and cmd["action"] == "skip":
                self.initial_view(before["clients"][role])
            receipt = m.execute_input(self, role, index, cmd)
            time.sleep(.55)
            after = self.observe()
            image = self.capture(role, stem + "-after")
            m.write(self.root / f"step-{index:02d}-observed.json", {"ordinal": index, "role": role, "step": phase,
                "before_capture": capture, "after_capture": image, "command": cmd, "review": review,
                "input": receipt, "before": before, "after": after})
            self.transcript.append({"ordinal": index, "role": role, "step": phase})
            return after["clients"][role]

        @staticmethod
        def initial_view(row):
            v = row.get("view")
            require(isinstance(v, dict) and v["root"] > 0 and v["tab"] == 1 and v["query"] == ""
                    and v["mode"] == 1 and v["visibility"] == 1, "actual Library did not open in the initial research view")

        def view(self, row, mode, present):
            v = row["view"]
            require(v["tab"] == 1 and v["query"] == self.p["query"] and v["mode"] == mode and v["visibility"] == 1,
                    "actual personal mode/query differs")
            require((f"[img=technology/{GEAR}]" in json.dumps(v["items"], ensure_ascii=False)) == present, "queued Gear visibility differs")
            return {k: v[k] for k in ("tab", "query", "mode", "visibility", "items", "selected")}

        def prove(self):
            self.test_password = secrets.token_hex(24)
            self.start_native()
            self.confirm_console("initial")
            initial_server, = [child for child, label, _, _ in self.children if label == "server"]
            for role in ("en", "de"):
                self.joined(role)
            initial_closure = self.loaded_closure()
            initial = self.pair()
            self.world = initial["world"]
            require(self.world["current"] == GEAR and abs(self.world["progress"] - .27) < 1e-9
                    and [x["name"] for x in self.world["queue"]] == [GEAR], "fresh native queue seed differs")
            native = next(x for x in self.world["availability"] if x[0] == GEAR)
            require(native[1] == 1 and native[2] is False and native[3] is True and native[5] is False and native[6] == 4294967295,
                    "native queued infinite identity unavailable")
            m.write(self.root / "world-before-input.json", initial)
            views = {}
            for role, selected in (("en", 2), ("de", 3)):
                require(not self.exercise(role, "intro", ("skip", "tab"))["cutscene"], "intro remains")
                self.initial_view(self.exercise(role, "library", ("click", "skip")))
                self.initial_view(self.exercise(role, "focus", ("click",)))
                self.view(self.exercise(role, "query", ("text",)), 1, True)
                self.view(self.exercise(role, "mode-open", ("click",)), 1, True)
                views[role] = self.view(self.exercise(role, "mode-choice", ("click",)), selected, selected == 3)
            configured = self.pair()
            require(all(self.view(configured["clients"][r], mode, mode == 3) == views[r]
                        for r, mode in (("en", 2), ("de", 3))), "simultaneous views differ")
            m.write(self.root / "configured-modes.json", configured)
            # Use the retained named-save, owned process shutdown and restart
            # operations, without its unrelated individual reconnect cases.
            save = self.server_write / "saves/mir558-library-mode.zip"
            log = self.server_write / "factorio-current.log"
            before = log.read_bytes()
            marker = f"Saving game as {save.with_suffix('')}"
            require(not save.exists() and marker.encode() not in before, "named save already exists")
            response = self.command(["/usr/bin/pwsh", "-NoProfile", "-NonInteractive", "-File",
                m.pin(self.p["observe_command"]), "-ProbePath", m.pin(self.p["save_probe"]),
                "-RconHelper", m.pin(self.p["rcon_helper"]), "-Port", str(m.RCON_PORT)],
                dict(__import__('os').environ, MIR_LIBRARY_TEST_RCON=self.test_password))
            require(response.decode().strip() == "MIR558-LIBRARY-MODE-SAVE", "save acknowledgement differs")
            def saved():
                text = log.read_bytes()
                require(text.startswith(before), "save log prefix changed")
                tail = text[len(before):].decode("utf8")
                return save.exists() and tail.count(marker) == 1 and "Saving finished" in tail.split(marker, 1)[1]
            self.wait(saved, "completed named mode save", 30)
            saved_host = m.crc_save(save)
            for role in ("en", "de"):
                m.stop_owned(self, self.clients[role][0], f"initial-{role}")
            stopped = m.stop_owned(self, initial_server, "initial-server")
            require(m.crc_save(save) == saved_host, "named save changed after shutdown")
            old = self.server_write
            self.server_write = self.root / "second-server/write-data"
            (self.server_write / "saves").mkdir(parents=True)
            config = self.root / "second-server.ini"
            content = (self.root / "server.ini").read_text(encoding="utf8")
            require(content.count(f"write-data={old}") == 1, "server config anchor differs")
            with config.open("x", encoding="utf8") as out:
                out.write(content.replace(f"write-data={old}", f"write-data={self.server_write}"))
            copy = self.root / "restart-save.zip"
            with copy.open("xb") as out:
                out.write(save.read_bytes())
            restart = m.crc_save(copy)
            require({**restart, "path": saved_host["path"]} == saved_host, "restart copy differs")
            server = self.start("server-restarted", [self.engine, "--config", config, "--mod-directory", self.p["library"],
                "--disable-audio", "--no-log-rotation", "--start-server", copy, "--server-settings", self.root / "server-settings.json",
                "--bind", "127.0.0.1", "--port", "36200", "--rcon-bind", f"127.0.0.1:{m.RCON_PORT}",
                "--rcon-password", self.test_password], stdin=True)
            require(server.pid != initial_server.pid, "server identity reused")
            log = self.server_write / "factorio-current.log"
            self.wait(lambda: log.exists() and "Hosting game" in log.read_text(encoding="utf8"), "cold host", 35)
            self.confirm_console("restart")
            replacements = {role: m.start_replacement(self, role, "restart") for role in ("en", "de")}
            for role, mode in (("en", 2), ("de", 3)):
                self.joined(role)
                require(self.view(self.exercise(role, "restart", ("click", "skip")), mode, mode == 3) == views[role], "cold personal view differs")
            final = self.pair()
            require(all(self.view(final["clients"][r], mode, mode == 3) == views[r] for r, mode in (("en", 2), ("de", 3))), "cold pair differs")
            closure = self.loaded_closure(("second-server", "client-restart-en", "client-restart-de"))
            require(m.crc_save(save) == saved_host and m.crc_save(copy) == restart, "restart save changed before shutdown")
            m.write(self.root / "world-after-restart.json", final)
            return {"kind": "MIR558LibraryModeActorResultV1", "status": STATUS, "steps": len(self.transcript),
                "transcript": self.transcript, "views": views, "restored_views": True, "native_world_preserved": True,
                "save_requests": 1, "saved_host": saved_host, "restart_launch_copy": restart,
                "stopped_server": stopped, "restarted_server": self.identities[server.pid], "restarted_clients": replacements,
                "loaded_closure": {"initial": initial_closure, "restart": closure}}

    return ModeActor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--packet-sha256", required=True)
    parser.add_argument("--mode", choices=("compose", "execute"), required=True)
    parser.add_argument("--composition-sha256")
    args = parser.parse_args()
    # The owner has already checked every byte pin. Revalidate the retained
    # actor before importing it; no modified legacy actor is admitted.
    import hashlib
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest().upper()
    p = json.loads(args.packet.read_bytes())
    assert sha(args.packet) == args.packet_sha256 and p["kind"] == "MIR558LibraryModePacketV1"
    actor = Path(p["retained_actor"]["path"])
    assert actor.stat().st_size == p["retained_actor"]["bytes"] and sha(actor) == p["retained_actor"]["sha256"] == "20A27B996E4C11E851347620730FFE0CB8281CB0A64809605578AEE3F6E1A627"
    m = load_retained(actor)
    m.SEED_HASH = p["seed"]["sha256"]
    m.ACTIVE = "|".join(sorted(f"{k}@{v}" for k, v in p["active_mods"].items()))
    m.VIEW_STEPS = list(STEPS)
    m.VIEW_SAVE_PROBE_SHA = p["save_probe"]["sha256"]
    assert p["ordinary_steps"] == list(STEPS) and p["engine"]["sha256"] == ENGINE and p["player_archive_sha256"] == MIR
    case = scenario(m)(p, args.packet)
    result = {"kind": "MIR558LibraryModeActorResultV1", "status": "failed"}
    try:
        case.verify_selection()
        if args.mode == "compose":
            result = case.compose()
        else:
            case.verify_composition(args.composition_sha256)
            result = case.prove()
    except Exception as exc:
        result.update(error=str(exc)[:512], transcript=case.transcript)
    finally:
        result["cleanup"] = case.close()
        result["input_save_unchanged"] = sha(Path(p["seed"]["path"])) == m.SEED_HASH
        if args.mode == "execute":
            result.update(m.executed_copy_observations(case))
            if result.get("status") == STATUS:
                try:
                    result["restart_working_copy_after_shutdown"] = m.crc_save(case.root / "restart-save.zip")
                    m.require(m.crc_save(Path(result["saved_host"]["path"])) == result["saved_host"],
                              "named native save changed after final teardown")
                except Exception as exc:
                    result.update(status="failed-cleanup-or-input-custody", error=str(exc)[:512])
        if not result["cleanup"]["verified"] or not result["input_save_unchanged"]:
            result["status"] = "failed-cleanup-or-input-custody"
        m.write(case.root / ("actor-compose-result.json" if args.mode == "compose" else "actor-result.json"), result)
    print(json.dumps({k: result[k] for k in ("kind", "status", "error") if k in result}))
    return 0 if result["status"] in ("composed-zero-native", STATUS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
