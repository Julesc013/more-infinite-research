"""Publish one live-capture-reviewed input, using the retained binder custody.

No discovery is automatic. The operator must actually inspect the named PNG
first and supply its hash and a concise visible-control review.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


def module(path, name, sha):
    assert hashlib.sha256(path.read_bytes()).hexdigest().upper() == sha
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--packet-sha256", required=True)
    parser.add_argument("--ordinal", type=int, required=True)
    parser.add_argument("--capture-sha256", required=True)
    parser.add_argument("--action", choices=("click", "text", "skip", "tab"), required=True)
    parser.add_argument("--x", type=int)
    parser.add_argument("--y", type=int)
    parser.add_argument("--visual-review", required=True)
    a = parser.parse_args()
    assert a.visual_review.strip() and len(a.visual_review) <= 250
    packet_bytes = a.packet.read_bytes()
    assert hashlib.sha256(packet_bytes).hexdigest().upper() == a.packet_sha256
    packet = json.loads(packet_bytes)
    assert packet["kind"] == "MIR558LibraryModePacketV1"
    binder_path = Path(packet["retained_binder"]["path"])
    binder = module(binder_path, "mir_retained_point_binder", "6FAA4B2869FC49B5F1F2580E7FB6FABC003BD9E5754A01D95358568A3A6F2F2E")
    root = Path(packet["root"]).resolve(strict=True)
    assert 0 <= a.ordinal < len(packet["ordinary_steps"])
    request = binder.read(root / f"point-{a.ordinal:02d}-request.json")
    label = packet["ordinary_steps"][a.ordinal]
    stem = f"{a.ordinal:02d}-{label}"
    assert request["ordinal"] == a.ordinal and label == f'{request["role"]}-{request["step"]}'
    assert request["capture"]["sha256"] == a.capture_sha256 and a.action in request["allowed"]
    target = root / "commands" / (stem + ".json")
    assert Path(request["command_path"]) == target and target.parent.resolve(strict=True) == target.parent
    raw = binder.frame(binder.read(root / (stem + "-before-capture-result.json")), request, root)
    command = {"ordinal": a.ordinal, "action": a.action, "capture_sha256": a.capture_sha256}
    review = {"capture_sha256": a.capture_sha256, "visual_review": a.visual_review}
    if a.action == "click":
        window = Path(packet["capture_cli"]["path"]).parent / "lib/validation/LinuxLibraryWindow.py"
        decoder = module(window, "mir_retained_window", packet["window_module_sha256"])
        width, height, bgrx = decoder.parse_xwd(binder.pinned(raw, root), binder.BOUNDS)
        x, y = a.x, a.y
        assert x is not None and y is not None and 8 <= x < width - 8 and 8 <= y < height - 8
        region = b"".join(bgrx[offset:offset + 3][::-1]
                          for row in range(y - 6, y + 7) for col in range(x - 6, x + 7)
                          for offset in ((row * width + col) * 4,))
        assert len(region) == 507
        command.update(x=x, y=y)
        review.update(anchor=region.hex(), x=x, y=y)
    else:
        assert a.x is None and a.y is None
        if a.action == "text":
            command["text"] = "recipe-prod-research_gears-1"
    raw_command = (json.dumps(command, indent=2, ensure_ascii=False) + "\n").encode()
    review["command_sha256"] = hashlib.sha256(raw_command).hexdigest().upper()
    # Publish the review first, then the exact command that wakes the actor.
    binder.publish(target.with_suffix(".review.json"), review)
    receipt = binder.publish(target, command)
    assert receipt["sha256"] == review["command_sha256"]
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
