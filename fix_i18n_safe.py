#!/usr/bin/env python3
"""Declare the new technical KodiRunner.kt literals in tools/i18n/safe_literals.txt.

Run in ~/stubebox-upload/Stubebox after apply_report_fixes.py (fixes verifyI18nLiterals).
"""
import pathlib

ROOT = pathlib.Path.home() / "stubebox-upload" / "Stubebox"


def main():
    # 5. i18n literal inventory: declare the new technical Kotlin literals in KodiRunner.kt.
    safe = ROOT / "tools/i18n/safe_literals.txt"
    safe_lines = safe.read_text(encoding="utf-8").splitlines()
    kr_rel = "app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt"
    entries = {}
    for line in safe_lines:
        if not line or line.startswith("#"):
            continue
        count, cat, rel, content = line.split("\t", 3)
        entries[(rel, content)] = (int(count), cat)
    for text, cat, cnt in (
        ("", "empty", 5),
        ("?", "uri", 3),
        ("^([A-Za-z][A-Za-z0-9+.-]*)://", "regex", 1),
        ("error", "json", 4),
    ):
        escaped = "\\0" if text == "" else text.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")
        entries[(kr_rel, escaped)] = (cnt, cat)
    header = safe_lines[:next(i for i, l in enumerate(safe_lines) if not l.startswith("#")) + 1]
    def unescape(value):
        out, pos = [], 0
        while pos < len(value):
            if value[pos] == "\\" and pos + 1 < len(value):
                nxt = value[pos + 1]
                out.append({"": "", "n": "\n", "t": "\t", "0": ""}.get(nxt, "\\" + nxt))
                pos += 2
            else:
                out.append(value[pos])
                pos += 1
        return "".join(out)
    out = header + [f"{cnt}\t{cat}\t{rel}\t{content}" for (rel, content), (cnt, cat) in sorted(entries.items(), key=lambda kv: (kv[0][0], unescape(kv[0][1])))]
    safe.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("patched tools/i18n/safe_literals.txt (KodiRunner.kt technical literals)")



if __name__ == "__main__":
    main()
