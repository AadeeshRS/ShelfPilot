"""Drive the ShelfPilot walkthrough on a disposable, already-open Android emulator."""

import argparse
import json
import os
import re
import subprocess
import time
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/handoffs/agent-b/phase1-evidence"
ADB = Path(os.environ["ANDROID_HOME"]) / "platform-tools" / "adb.exe"


def adb(*args: str) -> bytes:
    result = subprocess.run(
        [str(ADB), "-s", os.getenv("SHELFPILOT_ANDROID_SERIAL", "emulator-5554"), *args],
        capture_output=True,
    )
    if result.returncode:
        raise RuntimeError(f"ADB {args[0]} failed (exit {result.returncode}).")
    return result.stdout


def nodes():
    adb("shell", "uiautomator", "dump", "/sdcard/shelfpilot-window.xml")
    content = adb("exec-out", "cat", "/sdcard/shelfpilot-window.xml")
    return ElementTree.fromstring(content).iter("node")


def locate(value: str, timeout: int = 30):
    deadline = time.monotonic() + timeout
    wanted = value.casefold()
    while time.monotonic() < deadline:
        matched = [
            node
            for node in nodes()
            if wanted in (node.get("text", "").casefold(), node.get("content-desc", "").casefold())
            or (
                wanted.endswith(".jpg")
                and node.get("content-desc", "")
                .casefold()
                .startswith(
                    wanted + ",",
                )
            )
        ]
        if matched:
            return next((node for node in matched if node.get("clickable") == "true"), matched[0])
        time.sleep(0.35)
    raise RuntimeError(f"Android UI did not show {value!r}.")


def tap(value: str, timeout: int = 30):
    bounds = [int(n) for n in re.findall(r"\d+", locate(value, timeout).attrib["bounds"])]
    adb(
        "shell",
        "input",
        "tap",
        str((bounds[0] + bounds[2]) // 2),
        str((bounds[1] + bounds[3]) // 2),
    )


def screenshot(name: str):
    EVIDENCE.mkdir(exist_ok=True)
    (EVIDENCE / name).write_bytes(adb("exec-out", "screencap", "-p"))


def login():
    accounts = json.loads((ROOT / ".phase1-local/accounts.json").read_text(encoding="utf-8"))
    user = accounts["ASSOCIATE"]
    for label, key in (("Email", "email"), ("Password", "password")):
        tap(label)
        adb("shell", "input", "text", user[key])
    adb("shell", "input", "keyevent", "4")
    tap("Sign in")
    tap("Market Street")
    locate("Scan a shelf")


def check_result(expected: str, output: str, existing: bool = False):
    if not existing:
        tap("Upload photo")
    locate(expected, timeout=45)
    locate("Fixture evidence · fixture-1")
    time.sleep(1)
    screenshot(output)
    tap("Back to shelves")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "step",
        choices=[
            "login",
            "full",
            "crop",
            "camera",
            "camera-denied",
            "tasks",
            "history",
            "labels",
            "tap",
        ],
    )
    parser.add_argument("label", nargs="?")
    parser.add_argument("--existing", action="store_true")
    args = parser.parse_args()
    step = args.step
    if step == "login":
        login()
    elif step in ("full", "crop"):
        check_result(
            "Coverage complete" if step == "full" else "Inconclusive",
            f"android-{step}-fixture.png",
            args.existing,
        )
    elif step == "camera":
        check_result(
            "Photo uploaded. This demo analyzes the supplied sample images. "
            "Choose a supplied fixture JPEG to see a fixture result.",
            "android-camera-inconclusive.png",
        )
    elif step == "camera-denied":
        locate("Camera access was denied. Tap Open camera to try again, or choose a fixture JPEG.")
        locate("Choose fixture JPEG")
        screenshot("android-camera-denied.png")
    elif step == "tasks":
        tap("Tasks")
        tap("Refresh tasks")
        tap("Start task")
        locate("2 facings · in progress")
        screenshot("android-task-in-progress.png")
        tap("Complete task")
        locate("2 facings · Completed")
        screenshot("android-task-completed.png")
    elif step == "history":
        if not args.label:
            parser.error("history requires the full-shelf scan UUID")
        tap("History")
        tap(f"Open A1 scan {args.label}")
        locate("Shelf photo with 5 visible detections")
        tap("Hide boxes")
        tap("Show boxes")
        screenshot("android-dev-history-full.png")
    elif step == "tap":
        if not args.label:
            parser.error("tap requires an accessibility label or displayed text")
        tap(args.label)
    else:
        for node in nodes():
            if node.get("password") != "true":
                print(node.get("text") or node.get("content-desc") or "", node.get("bounds"))


if __name__ == "__main__":
    main()
