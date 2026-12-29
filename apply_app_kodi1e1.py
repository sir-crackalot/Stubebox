#!/usr/bin/env python3
"""
App: Kodi interactive text input, bridge v3 (1e.1). xShip search uses
xbmc.Keyboard (doModal/getText/isConfirmed) and other addons use
Dialog.input; both were silent stubs returning empty text, so the
TV showed no keyboard at all. Same poll pattern as Dialog.select:
Python publishes pending_text into the runner STATE and polls for
text_answer, the KodiRunner watcher thread shows the existing
TextInputDialog via KodiDialogBridge and writes the answer back.
Also adds a diagnostics-only network trace in kodi_runner (one
log line per client/host/status for requests and urllib) so xShip
scraper traffic becomes visible - its scrapers swallow every
exception and its empty source lists were undiagnosable.
Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1e1.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

OPS = [
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiDialogBridge.kt",
  "old": "object KodiDialogBridge {",
  "new": "/**\n * One interactive text-input request (xbmc.Keyboard / Dialog.input):\n * the Python thread blocks in [KodiTextRequest.awaitResult] while the\n * Kodi page renders [pendingText] as a text dialog and answers it.\n */\nclass KodiTextRequest(\n    val heading: String,\n    val defaultText: String,\n) {\n    private val latch = CountDownLatch(1)\n    @Volatile private var text: String = String()\n    @Volatile private var confirmed: Boolean = false\n\n    fun answer(value: String, wasConfirmed: Boolean) {\n        text = value\n        confirmed = wasConfirmed\n        latch.countDown()\n    }\n\n    fun awaitResult(): Pair<String, Boolean> {\n        runCatching { latch.await(100, TimeUnit.SECONDS) }\n        return Pair(text, confirmed)\n    }\n}\n\nobject KodiDialogBridge {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiDialogBridge.kt",
  "old": "    val pending = MutableStateFlow<KodiSelectRequest?>(null)\n",
  "new": "    val pending = MutableStateFlow<KodiSelectRequest?>(null)\n\n    val pendingText = MutableStateFlow<KodiTextRequest?>(null)\n",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiDialogBridge.kt",
  "old": "    fun answer(request: KodiSelectRequest, value: Int) {\n        if (pending.value === request) pending.value = null\n        request.answer(value)\n    }\n}",
  "new": "    fun answer(request: KodiSelectRequest, value: Int) {\n        if (pending.value === request) pending.value = null\n        request.answer(value)\n    }\n\n    fun showText(heading: String, defaultText: String): Pair<String, Boolean> {\n        val request = KodiTextRequest(heading, defaultText)\n        pendingText.value = request\n        val result = request.awaitResult()\n        if (pendingText.value === request) pendingText.value = null\n        return result\n    }\n\n    fun answerText(request: KodiTextRequest, value: String, wasConfirmed: Boolean) {\n        if (pendingText.value === request) pendingText.value = null\n        request.answer(value, wasConfirmed)\n    }\n}",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt",
  "old": "                val taken = runCatching { module.callAttr(\"take_pending_select\").toString() }.getOrDefault(String())\n                if (taken.isNotBlank()) {\n                    val chosen = runCatching {\n                        val req = JSONObject(taken)\n                        val optionsArray = req.optJSONArray(\"options\") ?: JSONArray()\n                        val options = List(optionsArray.length()) { index -> optionsArray.optString(index) }\n                        KodiDialogBridge.showSelect(req.optString(\"heading\"), options, req.optInt(\"preselect\", -1))\n                    }.getOrDefault(-1)\n                    runCatching { module.callAttr(\"give_select_answer\", chosen) }\n                } else {\n                    Thread.sleep(150)\n                }\n            }\n",
  "new": "                val taken = runCatching { module.callAttr(\"take_pending_select\").toString() }.getOrDefault(String())\n                if (taken.isNotBlank()) {\n                    val chosen = runCatching {\n                        val req = JSONObject(taken)\n                        val optionsArray = req.optJSONArray(\"options\") ?: JSONArray()\n                        val options = List(optionsArray.length()) { index -> optionsArray.optString(index) }\n                        KodiDialogBridge.showSelect(req.optString(\"heading\"), options, req.optInt(\"preselect\", -1))\n                    }.getOrDefault(-1)\n                    runCatching { module.callAttr(\"give_select_answer\", chosen) }\n                } else {\n                    val takenText = runCatching { module.callAttr(\"take_pending_text\").toString() }.getOrDefault(String())\n                    if (takenText.isNotBlank()) {\n                        val answer = runCatching {\n                            val req = JSONObject(takenText)\n                            KodiDialogBridge.showText(req.optString(\"heading\"), req.optString(\"default\"))\n                        }.getOrDefault(Pair(String(), false))\n                        runCatching { module.callAttr(\"give_text_answer\", answer.first, if (answer.second) 1 else 0) }\n                    } else {\n                        Thread.sleep(150)\n                    }\n                }\n            }\n",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    if (shownSelect != null) {\n        KodiSelectDialog(request = shownSelect, onAnswer = { value -> KodiDialogBridge.answer(shownSelect, value) })\n    }\n    val editing = editingSetting",
  "new": "    if (shownSelect != null) {\n        KodiSelectDialog(request = shownSelect, onAnswer = { value -> KodiDialogBridge.answer(shownSelect, value) })\n    }\n    val textRequest by KodiDialogBridge.pendingText.collectAsState()\n    val shownText = textRequest\n    if (shownText != null) {\n        val textTitle = if (shownText.heading.isNotBlank()) shownText.heading else shownText.defaultText\n        TextInputDialog(\n            title = textTitle,\n            initial = shownText.defaultText,\n            onConfirm = { value -> KodiDialogBridge.answerText(shownText, value, true) },\n            onDismiss = { KodiDialogBridge.answerText(shownText, String(), false) },\n        )\n    }\n    val editing = editingSetting",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/python/xbmc.py",
  "old": "class Keyboard:\n    def __init__(self, *args, **kwargs):\n        self._text = str(args[0]) if args else \"\"\n\n    def doModal(self, *args, **kwargs):\n        pass\n\n    def isConfirmed(self, *args, **kwargs):\n        return False\n\n    def getText(self, *args, **kwargs):\n        return \"\"\n\n    def getHeader(self, *args, **kwargs):\n        return \"\"\n",
  "new": "class Keyboard:\n    def __init__(self, *args, **kwargs):\n        self._text = str(args[0]) if args and args[0] is not None else \"\"\n        if \"default\" in kwargs and kwargs[\"default\"] is not None:\n            self._text = str(kwargs[\"default\"])\n        self._heading = str(args[1]) if len(args) > 1 and args[1] is not None else str(kwargs.get(\"heading\", \"\"))\n        self._hidden = False\n        if len(args) > 2:\n            self._hidden = bool(args[2])\n        if \"hidden\" in kwargs:\n            self._hidden = bool(kwargs[\"hidden\"])\n        self._confirmed = False\n\n    def setDefault(self, text=\"\"):\n        self._text = str(text)\n\n    def setHeading(self, heading=\"\"):\n        self._heading = str(heading)\n\n    def setHiddenInput(self, hidden=True):\n        self._hidden = bool(hidden)\n\n    def doModal(self, *args, **kwargs):\n        _state.STATE[\"pending_text\"] = {\"heading\": self._heading, \"default\": self._text, \"hidden\": self._hidden}\n        deadline = time.time() + 110\n        while time.time() < deadline:\n            if _state.STATE.get(\"abort\"):\n                break\n            if \"text_answer\" in _state.STATE:\n                answer = _state.STATE.pop(\"text_answer\")\n                try:\n                    self._confirmed = bool(int(answer[1]))\n                    if self._confirmed:\n                        self._text = str(answer[0])\n                except Exception:\n                    self._confirmed = False\n                break\n            time.sleep(0.15)\n        _state.STATE.pop(\"pending_text\", None)\n        shown = \"<hidden>\" if self._hidden else self._text[:80]\n        _state.log_line(\"Keyboard: \" + self._heading + \" | \" + shown + \" -> confirmed=\" + str(self._confirmed))\n        return self._confirmed\n\n    def isConfirmed(self, *args, **kwargs):\n        return self._confirmed\n\n    def getText(self, *args, **kwargs):\n        return self._text\n\n    def getHeader(self, *args, **kwargs):\n        return self._heading\n",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/python/xbmcgui.py",
  "old": "    def input(self, *args, **kwargs):\n        _state.log_line(\"Dialog.input: \" + \" | \".join(str(a)[:120] for a in args))\n        return \"\"",
  "new": "    def input(self, *args, **kwargs):\n        heading = str(args[0]) if args else str(kwargs.get(\"heading\", \"\"))\n        default = str(args[1]) if len(args) > 1 and args[1] is not None else str(kwargs.get(\"default\", \"\"))\n        import time\n        _state.STATE[\"pending_text\"] = {\"heading\": heading, \"default\": default, \"hidden\": False}\n        deadline = time.time() + 110\n        result = \"\"\n        while time.time() < deadline:\n            if _state.STATE.get(\"abort\"):\n                break\n            if \"text_answer\" in _state.STATE:\n                answer = _state.STATE.pop(\"text_answer\")\n                try:\n                    if int(answer[1]):\n                        result = str(answer[0])\n                except Exception:\n                    result = \"\"\n                break\n            time.sleep(0.15)\n        _state.STATE.pop(\"pending_text\", None)\n        _state.log_line(\"Dialog.input: \" + heading + \" -> \" + result[:80])\n        return result",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/python/kodi_runner.py",
  "old": "def give_select_answer(value):\n    _state.STATE[\"select_answer\"] = int(value)\n    return \"ok\"",
  "new": "def give_select_answer(value):\n    _state.STATE[\"select_answer\"] = int(value)\n    return \"ok\"\n\n\ndef take_pending_text():\n    request = _state.STATE.pop(\"pending_text\", None)\n    if not request:\n        return \"\"\n    return json.dumps(request)\n\n\ndef give_text_answer(text, confirmed):\n    _state.STATE[\"text_answer\"] = [str(text), int(bool(confirmed))]\n    return \"ok\"",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/python/kodi_runner.py",
  "old": "def run_plugin(addon_path, entry_name, plugin_url, handle, query):\n    _state.reset()\n",
  "new": "_NET_TRACE = {\"on\": False, \"seen\": set()}\n\n\ndef _net_log(kind, host, detail):\n    try:\n        key = (kind, host, detail)\n        if key in _NET_TRACE[\"seen\"]:\n            return\n        _NET_TRACE[\"seen\"].add(key)\n        _state.log_line(\"net: \" + kind + \" \" + host + \" \" + detail)\n    except Exception:\n        pass\n\n\ndef _install_net_trace():\n    # Diagnostics only: one log line per (client, host, status) so empty\n    # scraper results in addons that swallow every exception (xShip)\n    # become visible in the Kodi diagnostics section.\n    if _NET_TRACE[\"on\"]:\n        return\n    _NET_TRACE[\"on\"] = True\n    try:\n        import urllib.parse as _up\n        import urllib.request as _ur\n\n        _orig_open = _ur.OpenerDirector.open\n\n        def _traced_open(self, *a, **kw):\n            fullurl = a[0] if a else kw.get(\"fullurl\", \"\")\n            url_text = fullurl.full_url if hasattr(fullurl, \"full_url\") else str(fullurl)\n            host = _up.urlparse(url_text).netloc\n            try:\n                resp = _orig_open(self, *a, **kw)\n            except Exception as exc:\n                _net_log(\"urllib\", host, \"ERR \" + type(exc).__name__)\n                raise\n            code = getattr(resp, \"status\", None) or getattr(resp, \"code\", None) or \"?\"\n            _net_log(\"urllib\", host, str(code))\n            return resp\n\n        _ur.OpenerDirector.open = _traced_open\n    except Exception:\n        pass\n    try:\n        import requests as _rq\n\n        _orig_request = _rq.sessions.Session.request\n\n        def _traced_request(self, *a, **kw):\n            import urllib.parse as _up2\n            method = a[0] if a else kw.get(\"method\", \"?\")\n            url = a[1] if len(a) > 1 else kw.get(\"url\", \"\")\n            host = _up2.urlparse(str(url)).netloc\n            action = str(method).upper()\n            try:\n                resp = _orig_request(self, *a, **kw)\n            except Exception as exc:\n                _net_log(\"requests\", host, action + \" ERR \" + type(exc).__name__)\n                raise\n            _net_log(\"requests\", host, action + \" \" + str(resp.status_code))\n            return resp\n\n        _rq.sessions.Session.request = _traced_request\n    except Exception:\n        pass\n\n\ndef run_plugin(addon_path, entry_name, plugin_url, handle, query):\n    _state.reset()\n    _install_net_trace()\n",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "tools/i18n/safe_literals.txt",
  "old": "1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\theading",
  "new": "2\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\theading",
  "expect": 1
 },
 {
  "op": "append",
  "file": "tools/i18n/safe_literals.txt",
  "content": "1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\ttake_pending_text\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tgive_text_answer\n1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tdefault\n"
 }
]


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
