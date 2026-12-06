#!/usr/bin/env python3
"""
Guide gap report: which buttons and fields of each screen the guide text does not mention yet.

Compares the UI inventory (scripts/ui_inventory.py, read from the templates) with the English guide content
(database/seed/15_guide/*.sql). A label counts as covered when its words appear in the guide text. It is a
progress meter and a to-do list, not a proof of quality: a human still checks each topic against the screen.

Usage:
    python3 scripts/guide_gap_report.py                  # every screen of every tier in the capture script
    python3 scripts/guide_gap_report.py --screen claims  # the uncovered labels of one screen
    python3 scripts/guide_gap_report.py --all-screens    # every screen of the app, not just the surveyed tiers
"""

import argparse
import importlib.util
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _labels(screen, group):
    out = set()
    for item in screen[group]:
        label = re.sub(r"\[.*?\]", "", item.get("label", "")).strip(" *:")
        if len(label) > 1:
            out.add(label)
    return out


def _covered(label, guide):
    """A label is covered when its words appear in the guide. A long label (a button with a title and a small
    caption, e.g. 'Apply for Darshak Attend at another Sangha') also counts when its first three words do."""
    text = label.lower()
    if text in guide:
        return True
    words = text.split()
    return len(words) >= 4 and " ".join(words[:3]) in guide


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--screen")
    parser.add_argument("--all-screens", action="store_true")
    parser.add_argument("--gaps-only", action="store_true",
                        help="print only the screens that still have an uncovered button or field, with the labels")
    args = parser.parse_args()

    inv = _load("ui_inventory", "scripts/ui_inventory.py").inventory()
    cap = _load("capture_guide_screenshots", "scripts/capture_guide_screenshots.py")
    guide = " ".join(p.read_text(encoding="utf-8") for p in (REPO / "database" / "seed" / "15_guide").glob("*.sql")).lower()

    if args.all_screens:
        wanted = [(page, key) for page, screens in inv.items() for key in sorted(screens)]
    else:
        wanted = []
        for tier in cap.SCREEN_TIERS.values():
            wanted += [("member", k) for k, _ in tier["member"]] + [("admin", k) for k, _ in tier["admin"]]

    tb = tbm = tf = tfm = 0
    print(f"{'screen':28s} {'buttons':>12s} {'fields':>12s}")
    for page, key in wanted:
        if args.screen and key != args.screen:
            continue
        screen = inv[page][key]
        buttons, fields = _labels(screen, "buttons"), _labels(screen, "fields")
        b_ok = {x for x in buttons if _covered(x, guide)}
        f_ok = {x for x in fields if _covered(x, guide)}
        tb, tbm, tf, tfm = tb + len(buttons), tbm + len(b_ok), tf + len(fields), tfm + len(f_ok)
        has_gap = len(b_ok) < len(buttons) or len(f_ok) < len(fields)
        if args.gaps_only and not has_gap:
            continue
        print(f"{page + ' / ' + key:28s} {len(b_ok):>5d} of {len(buttons):<4d} {len(f_ok):>5d} of {len(fields):<4d}")
        if args.screen or args.gaps_only:
            print("  buttons not in the guide:", sorted(buttons - b_ok))
            print("  fields not in the guide: ", sorted(fields - f_ok))
    print(f"{'TOTAL':28s} {tbm:>5d} of {tb:<4d} {tfm:>5d} of {tf:<4d}")


if __name__ == "__main__":
    main()
