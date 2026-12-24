#!/usr/bin/env python3
"""Verify every baseline tracked file outside the intentional edit allowlist.

Release lifecycle files under .github/ are maintained separately and checked
by the lifecycle tests. In the three coordinated version files only the
version values may differ (manual bumps); everything else stays byte-exact.
"""
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[2]
baseline = "edb67437c40c510450893291dbcf606846c091f1"
allowed = {"4D Plugin API/Classes/C_BLOB.cpp", "4D Plugin API/Classes/C_PICTURE.cpp", "README.md"}
lifecycle = ".github/"
VERSIONED = {
    "IO.xcodeproj/project.pbxproj": [
        r"((?:MARKETING_VERSION|CURRENT_PROJECT_VERSION)\s*=\s*)[^;\n]+(;)",
    ],
    "Info.plist": [
        r"(<key>CFBundle(?:ShortVersionString|Version)</key>\s*<string>)[^<]*(</string>)",
    ],
    "English.lproj/InfoPlist.strings": [
        r'(CFBundleShortVersionString = ")[^"]*(")',
        r'(CFBundleGetInfoString = "IO version )[^,"]*(,)',
    ],
}


def normalized(path, data):
    patterns = VERSIONED.get(path)
    if not patterns:
        return data
    text = data.decode("utf-8")
    for pattern in patterns:
        text, count = re.subn(pattern, r"\g<1>VERSION\g<2>", text)
        assert count, f"Version field missing from {path}: {pattern}"
    return text.encode("utf-8")


paths = subprocess.check_output(
    ["git", "-C", str(root), "ls-tree", "-r", "--name-only", baseline], text=True).splitlines()
checked = 0
for path in paths:
    if path in allowed or path.startswith(lifecycle):
        continue
    original = subprocess.check_output(["git", "-C", str(root), "show", f"{baseline}:{path}"])
    current = (root / path).read_bytes()
    assert normalized(path, current) == normalized(path, original), f"Unexpected baseline edit: {path}"
    checked += 1
print(f"Preserved all {checked} non-allowlisted baseline files outside {lifecycle}")
