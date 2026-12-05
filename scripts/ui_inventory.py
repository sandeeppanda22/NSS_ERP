#!/usr/bin/env python3
"""
UI inventory: list EVERYTHING a person can see or press on each screen of the app, read from the code.

Reads frontend/admin.html and frontend/dashboard.html (the Alpine templates) and, per screen
(a container whose x-show / x-if names a tab key, such as  activeTab === 'users'  or  tab === 'family'),
collects:
  buttons   label, what it calls (@click), when it is disabled
  links     label, address
  fields    label / placeholder, kind (text, select, checkbox ...), bound model
  columns   table headings
  headings  titles and card titles
  hints     labels and short helper texts
  script_rendered   custom directives (x-person-form ...) whose fields a script draws at run time: the template
                    cannot list those, so read the named script in frontend/assets/js for that part of the screen
Each item also carries  needs  = the permission / role flags in the conditions that show it
(canEditOrg(org), isGovNssWideAdmin, finKendraSide ...), so the guide can say WHO sees it, and
repeated = True when the item sits inside a loop (it appears once per row).

It is the checklist the guide is written from, and tests/ui/test_ui_inventory.py keeps it honest.
Nothing here needs a database, a browser or the network.

Usage:
    python3 scripts/ui_inventory.py                      # a summary: items per screen
    python3 scripts/ui_inventory.py --screen claims      # every item of one screen (admin or member key)
    python3 scripts/ui_inventory.py --json out.json      # the full inventory as JSON
"""

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PAGES = {"admin": REPO / "frontend" / "admin.html", "member": REPO / "frontend" / "dashboard.html"}
# A screen is the container whose condition names one of these (admin: activeTab, member: tab).
SCREEN_RE = {
    "admin": re.compile(r"\bactiveTab\s*===\s*'(\w+)'"),
    "member": re.compile(r"(?<![\w.])tab\s*===\s*'(\w+)'"),
}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
FLAG_RE = re.compile(r"\b((?:can|is|has|fin)[A-Z]\w*(?:\([^()]*\))?)")
LITERAL_RE = re.compile(r"'([^'\\]*)'|\"([^\"\\]*)\"")
SKIP_TAGS = {"script", "style", "svg", "path"}
# Alpine's own directives. Any OTHER x-... attribute is a custom directive from frontend/assets/js (for example
# x-person-form), which draws its fields at run time: the template alone does not list them.
STANDARD_X = {
    "x-data", "x-show", "x-if", "x-for", "x-text", "x-html", "x-model", "x-bind", "x-on", "x-init", "x-ref",
    "x-cloak", "x-transition", "x-effect", "x-ignore", "x-id", "x-teleport", "x-modelable", "x-key", "x-trap",
    "x-intersect", "x-collapse", "x-mask", "x-anchor",
}


def _clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def _literals(expression):
    """The words an Alpine expression can show, e.g. x-text="x ? 'Hide steps' : 'Show steps'"."""
    out = []
    for single, double in LITERAL_RE.findall(expression or ""):
        word = _clean(single or double)
        if word and re.search(r"[A-Za-z]{2,}", word):
            out.append(word)
    return out


class Node:
    __slots__ = ("tag", "attrs", "text", "cond", "screens", "repeated", "label_inputs", "last_label", "options")

    def __init__(self, tag, attrs, parent):
        self.tag = tag
        self.attrs = attrs
        self.text = []
        self.options = []
        cond = attrs.get("x-show") or attrs.get("x-if") or ""
        self.cond = cond
        self.repeated = bool(attrs.get("x-for")) or bool(parent and parent.repeated)
        self.screens = set(parent.screens) if parent else set()
        self.label_inputs = []
        self.last_label = None


class Inventory(HTMLParser):
    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.page = page
        self.stack = []
        self.screens = {}
        self.skip_depth = 0

    # -- helpers -------------------------------------------------------
    def _screen(self, key):
        return self.screens.setdefault(key, {
            "buttons": [], "links": [], "clickables": [], "fields": [], "columns": [], "headings": [], "hints": [],
            "script_rendered": [],
        })

    def _needs(self):
        """Permission / role flags found in the conditions of every open element."""
        found = []
        for node in self.stack:
            for flag in FLAG_RE.findall(node.cond):
                if flag not in found:
                    found.append(flag)
        return found

    def _record(self, group, item):
        """Add the item to every screen the open element belongs to; return the stored copies."""
        item["needs"] = self._needs()
        item["repeated"] = bool(self.stack and self.stack[-1].repeated)
        stored = []
        for key in sorted(self.stack[-1].screens if self.stack else ()):
            copy = dict(item)
            self._screen(key)[group].append(copy)
            stored.append(copy)
        return stored

    def _enclosing_label(self):
        """The nearest open <label> that wraps the current element (its text is only known once it closes)."""
        for node in reversed(self.stack[:-1]):
            if node.tag == "label":
                return node
        return None

    # -- parser events -------------------------------------------------
    def handle_starttag(self, tag, attrs):
        attrs = {k: (v if v is not None else "") for k, v in attrs}
        if tag in SKIP_TAGS:
            self.skip_depth += 1
        parent = self.stack[-1] if self.stack else None
        node = Node(tag, attrs, parent)
        for key in SCREEN_RE[self.page].findall(node.cond):
            node.screens.add(key)
        if tag in VOID:
            if tag == "input":
                self.stack.append(node)
                self._input(node)
                self.stack.pop()
            return
        self.stack.append(node)
        if node.screens:
            for name, value in attrs.items():
                base = name.split(":")[0].split(".")[0]
                if base.startswith("x-") and base not in STANDARD_X:
                    self._record("script_rendered", {"label": name, "value": value})

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack and self.stack[-1].tag == tag:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if self.stack and not self.skip_depth:
            self.stack[-1].text.append(data)

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self.skip_depth:
            self.skip_depth -= 1
        # close up to the matching open element (the templates are not always perfectly nested)
        idx = next((i for i in range(len(self.stack) - 1, -1, -1) if self.stack[i].tag == tag), None)
        if idx is None:
            return
        while len(self.stack) - 1 > idx:
            self._close(self.stack.pop())
        self._close(self.stack.pop())

    def _text_of(self, node):
        words = _clean("".join(node.text))
        dynamic = _literals(node.attrs.get("x-text", ""))
        if dynamic:
            words = _clean(f"{words} [{' / '.join(dynamic)}]")
        return words

    def _close(self, node):
        text = self._text_of(node)
        if node.tag == "option" and self.stack and self.stack[-1].tag == "select" and text:
            self.stack[-1].options.append(text)
        if self.stack:
            self.stack[-1].text.append(" " + text + " ")
        if not node.screens:
            return
        self.stack.append(node)  # so _record sees this element's own condition
        try:
            tag = node.tag
            if tag == "button":
                self._record("buttons", {
                    "label": text or node.attrs.get("title") or node.attrs.get("aria-label", ""),
                    "click": _clean(node.attrs.get("@click") or node.attrs.get("x-on:click") or ""),
                    "disabled_when": _clean(node.attrs.get(":disabled") or ""),
                })
            elif tag == "a" and (node.attrs.get("href") or node.attrs.get("@click")):
                self._record("links", {
                    "label": text, "href": node.attrs.get("href", ""),
                    "click": _clean(node.attrs.get("@click") or ""),
                })
            elif tag in ("select", "textarea"):
                label = self._label_for(node)
                stored = self._record("fields", {
                    "label": label, "kind": tag, "model": node.attrs.get("x-model", ""),
                    "placeholder": node.attrs.get("placeholder", ""),
                    "options": node.options[:25],
                })
                wrapper = self._enclosing_label()
                if wrapper is not None and not label:
                    wrapper.label_inputs.extend(stored)
            elif tag == "th":
                if text:
                    self._record("columns", {"label": text})
            elif tag in ("h1", "h2", "h3", "h4", "h5", "h6") or "data-card-title" in node.attrs.get("class", ""):
                if text:
                    self._record("headings", {"label": text})
            elif tag == "label":
                if text:
                    self._record("hints", {"label": text})
                for item in node.label_inputs:
                    if not item.get("label"):
                        item["label"] = text
            elif tag in ("p", "span", "div") and any(c in node.attrs.get("class", "") for c in ("form-hint", "form-label", "data-label", "sortbar-label", "nav-section-label")):
                if text:
                    self._record("hints", {"label": text})
            # Anything else that reacts to a click (sort chips, a table row, a card) and is not a button or link
            if tag not in ("button", "a", "select", "textarea", "label") and (node.attrs.get("@click") or node.attrs.get("x-on:click")):
                self._record("clickables", {
                    "label": text[:90], "tag": tag,
                    "click": _clean(node.attrs.get("@click") or node.attrs.get("x-on:click") or ""),
                })
        finally:
            self.stack.pop()
        # remember the last label seen so the next field in this container can use it
        if node.tag == "label" and self.stack:
            self.stack[-1].last_label = text
        elif self.stack and any(c in node.attrs.get("class", "") for c in ("form-label", "data-label")):
            self.stack[-1].last_label = text

    def _label_for(self, node):
        parent = self.stack[-2] if len(self.stack) >= 2 else None
        return (node.attrs.get("aria-label") or node.attrs.get("title") or
                (parent.last_label if parent and parent.last_label else "") or node.attrs.get("placeholder", ""))

    def _input(self, node):
        if not node.screens:
            return
        kind = node.attrs.get("type", "text")
        if kind in ("hidden",):
            return
        parent = self.stack[-2] if len(self.stack) >= 2 else None
        label = (node.attrs.get("aria-label") or (parent.last_label if parent and parent.last_label else "")
                 or node.attrs.get("title", ""))
        stored = self._record("fields", {
            "label": label,
            "kind": kind, "model": node.attrs.get("x-model", ""),
            "placeholder": node.attrs.get("placeholder", ""),
        })
        wrapper = self._enclosing_label()
        if wrapper is not None and not label:
            wrapper.label_inputs.extend(stored)


def build(page):
    parser = Inventory(page)
    parser.feed(PAGES[page].read_text(encoding="utf-8"))
    parser.close()
    # drop exact duplicates (the same item reached through two screens' shared containers)
    for screen in parser.screens.values():
        for group, items in screen.items():
            seen, unique = set(), []
            for item in items:
                key = json.dumps(item, sort_keys=True)
                if key not in seen:
                    seen.add(key)
                    unique.append(item)
            screen[group] = unique
    return parser.screens


def inventory():
    return {page: build(page) for page in PAGES}


def _print_screen(page, key, screen):
    print(f"\n[{page}] {key}")
    for group in ("headings", "buttons", "links", "clickables", "fields", "columns", "hints", "script_rendered"):
        items = screen[group]
        if not items:
            continue
        print(f"  {group} ({len(items)})")
        for it in items:
            extra = []
            if it.get("click"):
                extra.append(f"calls {it['click'][:50]}")
            if it.get("disabled_when"):
                extra.append(f"disabled when {it['disabled_when'][:50]}")
            if it.get("href"):
                extra.append(it["href"])
            if it.get("model"):
                extra.append(f"model {it['model']}")
            if it.get("placeholder"):
                extra.append(f"placeholder '{it['placeholder']}'")
            if it.get("options"):
                extra.append("choices: " + " | ".join(it["options"][:8]) + (" ..." if len(it["options"]) > 8 else ""))
            if it.get("needs"):
                extra.append("needs " + ", ".join(it["needs"]))
            if it.get("repeated"):
                extra.append("per row")
            label = it.get("label") or "(no label)"
            print(f"    - {label}" + (f"   <{'; '.join(extra)}>" if extra else ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--screen", help="print every item of this screen key (admin or member)")
    parser.add_argument("--json", metavar="FILE", help="write the full inventory as JSON")
    args = parser.parse_args()

    data = inventory()
    if args.json:
        Path(args.json).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"wrote {args.json}")
    if args.screen:
        hit = False
        for page, screens in data.items():
            if args.screen in screens:
                _print_screen(page, args.screen, screens[args.screen])
                hit = True
        if not hit:
            sys.exit(f"no screen called '{args.screen}'")
        return
    for page, screens in data.items():
        print(f"\n{page}: {len(screens)} screens")
        for key in sorted(screens):
            counts = {g: len(v) for g, v in screens[key].items()}
            print(f"  {key:22s} buttons {counts['buttons']:3d}  fields {counts['fields']:3d}  "
                  f"columns {counts['columns']:3d}  links {counts['links']:3d}  headings {counts['headings']:3d}")


if __name__ == "__main__":
    main()
