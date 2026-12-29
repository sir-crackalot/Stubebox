#!/usr/bin/env python3
"""App side of core-1.3.5 defaults: remove Browsing lists, guide reset = 30/70.

- Settings > Layout: the "Browsing and lists" category is gone (root row,
  search entry, tab and page dispatch). The settings themselves now live
  only as the core defaults from 1.3.5 (screenshot values): last category
  and last item remembered, guide follows Live TV, Catch-up shown and
  All channels hidden.
- Guide widths: the Reset row now restores the standard (custom widths
  enabled at the 30/70 defaults) instead of switching custom widths off.
- SettingsViewModel initial values follow the new defaults.
- Bumps stubeboxCore pin 1.3.4 -> 1.3.5. Apply ONLY after core-1.3.5 has
  been published to Maven (otherwise the build cannot resolve it).
- GuideWidthsTest expects the 30/70 defaults.

Run in the App repo (~/stubebox-upload/Stubebox):
  python3 apply_app_defaults_135.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = json.loads(base64.b64decode("WwogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL3NoZWxsL2NvbXBvbmVudHMvU2V0dGluZ3NTY3JlZW4ua3QiLAogICAgIm9sZCI6ICJGT05UUywgQlJPV1NJTkcsIFNVQlRJVExFX1NUWUxFIiwKICAgICJuZXciOiAiRk9OVFMsIFNVQlRJVExFX1NUWUxFIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMvc2hlbGwvY29tcG9uZW50cy9TZXR0aW5nc1NjcmVlbi5rdCIsCiAgICAib2xkIjogIiAgICAgICAgICAgIFNldHRpbmdzVGFiLkJST1dTSU5HIC0+IGRlLnN0dWJlYm94LnR2LmZlYXR1cmVzLnNldHRpbmdzLkJyb3dzaW5nTGlzdHNTZXR0aW5nc1NjcmVlbihvbkJhY2sgPSB7IHRhYiA9IFNldHRpbmdzVGFiLlJPT1QgfSwgbW9kaWZpZXIgPSBtb2RpZmllcilcbiIsCiAgICAibmV3IjogIiIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL3NoZWxsL2NvbXBvbmVudHMvU2V0dGluZ3NTY3JlZW4ua3QiLAogICAgIm9sZCI6ICIgICAgICAgICAgICBcImJyb3dzaW5nX2xpc3RzXCIsIFRpbGVUb25lLlBSSU1BUlksIFN0dWJlYm94SWNvbi5MSVNUX0dSSUQsXG4gICAgICAgICAgICB0aXRsZSA9IHN0cmluZ1Jlc291cmNlKFIuc3RyaW5nLnNldHRpbmdzX2Jyb3dzaW5nX2xpc3RzKSwgZGVzYyA9IHN0cmluZ1Jlc291cmNlKFIuc3RyaW5nLnNldHRpbmdzX2Jyb3dzaW5nX2Rlc2NyaXB0aW9uKSxcbiAgICAgICAgICAgIGNoZXZyb24gPSB0cnVlLFxuICAgICAgICAgICAgZm9jdXMgPSByb3dGb2N1cy5nZXRWYWx1ZShTZXR0aW5nc1RhYi5CUk9XU0lORyksXG4gICAgICAgICAgICBvbkNsaWNrID0geyBvcGVuKFNldHRpbmdzVGFiLkJST1dTSU5HKSB9LFxuICAgICAgICApLFxuICAgICAgICBSb290Um93KFxuIiwKICAgICJuZXciOiAiIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMvc2hlbGwvY29tcG9uZW50cy9TZXR0aW5nc1NjcmVlbi5rdCIsCiAgICAib2xkIjogIiAgICAgICAgU2V0dGluZ3NTZWFyY2hFbnRyeShzdHJpbmdSZXNvdXJjZShSLnN0cmluZy5zZXR0aW5nc19ncm91cF9sYXlvdXQpLCBzdHJpbmdSZXNvdXJjZShSLnN0cmluZy5zZXR0aW5nc19icm93c2luZ19saXN0cyksIHN0cmluZ1Jlc291cmNlKFIuc3RyaW5nLnNldHRpbmdzX3NlYXJjaF9rZXl3b3Jkc19icm93c2luZyksIFN0dWJlYm94SWNvbi5MSVNUX0dSSUQsIFRpbGVUb25lLlBSSU1BUlkpIHsgb3BlbihTZXR0aW5nc1RhYi5CUk9XU0lORykgfSxcbiIsCiAgICAibmV3IjogIiIKICB9LAogIHsKICAgICJvcCI6ICJyZXBsYWNlIiwKICAgICJmaWxlIjogImFwcC9zcmMvbWFpbi9qYXZhL2RlL3N0dWJlYm94L3R2L2ZlYXR1cmVzL3NldHRpbmdzL0d1aWRlV2lkdGhTZXR0aW5nc1NjcmVlbi5rdCIsCiAgICAib2xkIjogIm9uQ2xpY2sgPSB7IHZtLnNldEd1aWRlV2lkdGhzKGZhbHNlLCBHdWlkZVdpZHRoTGltaXRzLmRlZmF1bHRzKSB9LCIsCiAgICAibmV3IjogIm9uQ2xpY2sgPSB7IHZtLnNldEd1aWRlV2lkdGhzKHRydWUsIEd1aWRlV2lkdGhMaW1pdHMuZGVmYXVsdHMpIH0sIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMvc2V0dGluZ3MvU2V0dGluZ3NWaWV3TW9kZWwua3QiLAogICAgIm9sZCI6ICJzZXR0aW5ncy5ndWlkZUZvbGxvd3NMaXZlQ2F0ZWdvcnkuc3RhdGVJbih2aWV3TW9kZWxTY29wZSwgU2hhcmluZ1N0YXJ0ZWQuV2hpbGVTdWJzY3JpYmVkKDVfMDAwKSwgZmFsc2UpIiwKICAgICJuZXciOiAic2V0dGluZ3MuZ3VpZGVGb2xsb3dzTGl2ZUNhdGVnb3J5LnN0YXRlSW4odmlld01vZGVsU2NvcGUsIFNoYXJpbmdTdGFydGVkLldoaWxlU3Vic2NyaWJlZCg1XzAwMCksIHRydWUpIgogIH0sCiAgewogICAgIm9wIjogInJlcGxhY2UiLAogICAgImZpbGUiOiAiYXBwL3NyYy9tYWluL2phdmEvZGUvc3R1YmVib3gvdHYvZmVhdHVyZXMvc2V0dGluZ3MvU2V0dGluZ3NWaWV3TW9kZWwua3QiLAogICAgIm9sZCI6ICJzZXR0aW5ncy5yZW1lbWJlckxhc3RMaXZlLnN0YXRlSW4odmlld01vZGVsU2NvcGUsIFNoYXJpbmdTdGFydGVkLldoaWxlU3Vic2NyaWJlZCg1XzAwMCksIGZhbHNlKSIsCiAgICAibmV3IjogInNldHRpbmdzLnJlbWVtYmVyTGFzdExpdmUuc3RhdGVJbih2aWV3TW9kZWxTY29wZSwgU2hhcmluZ1N0YXJ0ZWQuV2hpbGVTdWJzY3JpYmVkKDVfMDAwKSwgdHJ1ZSkiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9mZWF0dXJlcy9zZXR0aW5ncy9TZXR0aW5nc1ZpZXdNb2RlbC5rdCIsCiAgICAib2xkIjogInNldHRpbmdzLnJlbWVtYmVyTGFzdE1vdmllcy5zdGF0ZUluKHZpZXdNb2RlbFNjb3BlLCBTaGFyaW5nU3RhcnRlZC5XaGlsZVN1YnNjcmliZWQoNV8wMDApLCBmYWxzZSkiLAogICAgIm5ldyI6ICJzZXR0aW5ncy5yZW1lbWJlckxhc3RNb3ZpZXMuc3RhdGVJbih2aWV3TW9kZWxTY29wZSwgU2hhcmluZ1N0YXJ0ZWQuV2hpbGVTdWJzY3JpYmVkKDVfMDAwKSwgdHJ1ZSkiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL21haW4vamF2YS9kZS9zdHViZWJveC90di9mZWF0dXJlcy9zZXR0aW5ncy9TZXR0aW5nc1ZpZXdNb2RlbC5rdCIsCiAgICAib2xkIjogInNldHRpbmdzLnJlbWVtYmVyTGFzdFNlcmllcy5zdGF0ZUluKHZpZXdNb2RlbFNjb3BlLCBTaGFyaW5nU3RhcnRlZC5XaGlsZVN1YnNjcmliZWQoNV8wMDApLCBmYWxzZSkiLAogICAgIm5ldyI6ICJzZXR0aW5ncy5yZW1lbWJlckxhc3RTZXJpZXMuc3RhdGVJbih2aWV3TW9kZWxTY29wZSwgU2hhcmluZ1N0YXJ0ZWQuV2hpbGVTdWJzY3JpYmVkKDVfMDAwKSwgdHJ1ZSkiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJhcHAvc3JjL3Rlc3QvamF2YS9kZS9zdHViZWJveC90di9mZWF0dXJlcy9zZXR0aW5ncy9kYXRhL0d1aWRlV2lkdGhzVGVzdC5rdCIsCiAgICAib2xkIjogImFzc2VydEVxdWFscyhHdWlkZVdpZHRoU2hhcmVzKDEwLCA5MCksIEd1aWRlV2lkdGhMaW1pdHMuZGVmYXVsdHMpIiwKICAgICJuZXciOiAiYXNzZXJ0RXF1YWxzKEd1aWRlV2lkdGhTaGFyZXMoMzAsIDcwKSwgR3VpZGVXaWR0aExpbWl0cy5kZWZhdWx0cykiCiAgfSwKICB7CiAgICAib3AiOiAicmVwbGFjZSIsCiAgICAiZmlsZSI6ICJncmFkbGUvbGlicy52ZXJzaW9ucy50b21sIiwKICAgICJvbGQiOiAic3R1YmVib3hDb3JlID0gXCIxLjMuNFwiIiwKICAgICJuZXciOiAic3R1YmVib3hDb3JlID0gXCIxLjMuNVwiIgogIH0KXQ=="))

def main():
    check = "--check" in sys.argv
    root = Path(".")
    pending = {}
    pending_bytes = {}
    for op in OPS:
        p = root / op["file"]
        if op["op"] == "writeBytes":
            data = base64.b64decode(op["contentBase64"])
            if p.is_file():
                if p.read_bytes() == data:
                    continue
                if not op.get("overwrite"):
                    print(f"EXISTS DIFFERENT {p}")
                    return 1
            pending_bytes[str(p)] = data
            continue
        s = pending.get(str(p))
        if s is None:
            if not p.is_file():
                print(f"MISSING {p}")
                return 1
            s = p.read_text(encoding="utf-8")
        if op["op"] == "append":
            if op["content"] in s:
                continue
            pending[str(p)] = s + ("" if s.endswith("\n") else "\n") + op["content"]
            continue
        if op["new"] and op["new"] in s:
            continue
        if not op["new"] and op["old"] not in s:
            continue
        n = s.count(op["old"])
        expected = op.get("expect", 1)
        if n != expected:
            print(f"ANCHOR MISMATCH ({n}x) in {p}:\n{op['old'][:120]}")
            return 1
        pending[str(p)] = s.replace(op["old"], op["new"])
    for path, s in pending.items():
        print(("CHECK OK " if check else "PATCHED ") + path)
        if not check:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(s, encoding="utf-8")
    for path, data in pending_bytes.items():
        print(("CHECK OK " if check else "PATCHED ") + path)
        if not check:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
    if not pending and not pending_bytes:
        print("already applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
