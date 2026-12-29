#!/usr/bin/env python3
"""
App: TVWindow/doModal, interactive Dialog.multiselect, Container.Refresh (1e.8).
- xbmcgui: Window.doModal/show/close/getControl/addControl/setFocus real stubs
  (no more missing-api), new TVWindow class.
- Dialog.multiselect: real poll bridge (pending_multiselect/multi_answer)
  with a checkbox dialog (preselect honored, cancel returns []).
- xbmc.executebuiltin: Container.Refresh/Container.Update/RunPlugin set a
  refresh request; kodi_runner re-runs the plugin entry with the refreshed
  URL in the same run (max 3 rounds, never after abort/play/error).
- Kotlin: watcher branch + KodiMultiSelectRequest/bridge + dialog UI.
Run inside the Stubebox repo (feature/kodi):
  cd ~/stubebox-upload/Stubebox
  python3 apply_app_kodi1e8.py [--check]
Idempotent. Verify SHA-256 before running.
"""
import base64, json, sys
from pathlib import Path

KS = "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt"
SH = "app/src/main/java/de/stubebox/tv/features/shell/StubeboxShell.kt"

OPS = [
 {
  "op": "replace",
  "file": "app/src/main/python/xbmcgui.py",
  "old": "    def multiselect(self, *args, **kwargs):\n        _state.log_line(\"Dialog.multiselect: \" + (str(args[0]) if args else \"\"))\n        options = []\n        if len(args) > 1:\n            options = args[1]\n        elif \"options\" in kwargs:\n            options = kwargs[\"options\"]\n        elif \"list\" in kwargs:\n            options = kwargs[\"list\"]\n        preselect = kwargs.get(\"preselect\")\n        if preselect:\n            return list(preselect)\n        try:\n            count = len(options)\n        except Exception:\n            count = 0\n        return list(range(count))",
  "new": "    def multiselect(self, *args, **kwargs):\n        heading = str(args[0]) if args else str(kwargs.get(\"heading\", \"\"))\n        options = []\n        if len(args) > 1:\n            options = args[1]\n        elif \"options\" in kwargs:\n            options = kwargs[\"options\"]\n        elif \"list\" in kwargs:\n            options = kwargs[\"list\"]\n        raw_preselect = kwargs.get(\"preselect\")\n        if raw_preselect is None and len(args) > 2:\n            raw_preselect = args[2]\n        labels = []\n        try:\n            for entry in list(options or []):\n                try:\n                    if hasattr(entry, \"getLabel\"):\n                        labels.append(str(entry.getLabel())[:160])\n                    else:\n                        labels.append(str(entry)[:160])\n                except Exception:\n                    labels.append(str(entry)[:160])\n        except Exception:\n            labels = []\n        preselect = []\n        try:\n            for entry in list(raw_preselect or []):\n                index = int(entry)\n                if 0 <= index < len(labels) and index not in preselect:\n                    preselect.append(index)\n        except Exception:\n            preselect = []\n        if not labels:\n            _state.log_line(\"Dialog.multiselect: \" + heading + \" -> [] (no options)\")\n            return []\n        import time\n        _state.STATE.pop(\"multi_answer\", None)\n        _state.STATE[\"pending_multiselect\"] = {\"heading\": heading, \"options\": labels, \"preselect\": preselect}\n        deadline = time.time() + 110\n        result = []\n        while time.time() < deadline:\n            if _state.STATE.get(\"abort\"):\n                break\n            if \"multi_answer\" in _state.STATE:\n                answer = _state.STATE.pop(\"multi_answer\")\n                try:\n                    for entry in list(answer or []):\n                        index = int(entry)\n                        if 0 <= index < len(labels) and index not in result:\n                            result.append(index)\n                except Exception:\n                    result = []\n                break\n            time.sleep(0.15)\n        _state.STATE.pop(\"pending_multiselect\", None)\n        _state.log_line(\"Dialog.multiselect: \" + heading + \" -> \" + str(result))\n        return result",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/python/xbmcgui.py",
  "old": "    def clearProperty(self, key):\n        props = _state.STATE.setdefault(\"window_properties\", {})\n        props.pop(self._window_id + \":\" + str(key), None)\n\n    def __getattr__(self, name):",
  "new": "    def clearProperty(self, key):\n        props = _state.STATE.setdefault(\"window_properties\", {})\n        props.pop(self._window_id + \":\" + str(key), None)\n\n    def doModal(self, *args, **kwargs):\n        # No real modal loop in Kodi-Light: return immediately so addons\n        # that open a window and continue afterwards keep running.\n        _state.log_line(\"Window.doModal: \" + type(self).__name__)\n        return None\n\n    def show(self, *args, **kwargs):\n        return None\n\n    def close(self, *args, **kwargs):\n        return None\n\n    def getControl(self, control_id):\n        return Control()\n\n    def addControl(self, control):\n        return None\n\n    def setFocus(self, control):\n        return None\n\n    def __getattr__(self, name):",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/python/xbmcgui.py",
  "old": "class WindowDialog(Window):\n    pass",
  "new": "class WindowDialog(Window):\n    pass\n\n\nclass TVWindow(Window):\n    pass",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/python/xbmc.py",
  "old": "        except Exception as error:\n            _state.log_line(\"InstallAddon failed: \" + str(error))\n        return\n    _state.log_line(\"executebuiltin: \" + text)",
  "new": "        except Exception as error:\n            _state.log_line(\"InstallAddon failed: \" + str(error))\n        return\n    refresh_match = re.match(r\"Container\\.(Refresh|Update)(?:\\(([^)]*)\\))?\", text, re.IGNORECASE)\n    if refresh_match:\n        refresh_url = (refresh_match.group(2) or \"\").strip().strip(chr(34)).strip(chr(39))\n        _state.STATE[\"refresh\"] = {\"url\": refresh_url}\n        _state.log_line(\"Container.Refresh: \" + refresh_url)\n        return\n    run_match = re.match(r\"RunPlugin\\(([^)]+)\\)\", text, re.IGNORECASE)\n    if run_match:\n        _state.STATE[\"refresh\"] = {\"url\": run_match.group(1).strip().strip(chr(34)).strip(chr(39))}\n        _state.log_line(\"RunPlugin: \" + run_match.group(1).strip())\n        return\n    _state.log_line(\"executebuiltin: \" + text)",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/python/kodi_runner.py",
  "old": "def give_text_answer(text, confirmed):\n    _state.STATE[\"text_answer\"] = [str(text), int(bool(confirmed))]\n    return \"ok\"",
  "new": "def give_text_answer(text, confirmed):\n    _state.STATE[\"text_answer\"] = [str(text), int(bool(confirmed))]\n    return \"ok\"\n\n\ndef take_pending_multiselect():\n    request = _state.STATE.pop(\"pending_multiselect\", None)\n    if not request:\n        return \"\"\n    return json.dumps(request)\n\n\ndef give_multiselect_answer(value):\n    result = []\n    for part in str(value).split(\",\"):\n        part = part.strip()\n        if part:\n            try:\n                result.append(int(part))\n            except Exception:\n                pass\n    _state.STATE[\"multi_answer\"] = result\n    return \"ok\"",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/python/kodi_runner.py",
  "old": "        try:\n            importlib.invalidate_caches()\n            with open(entry, \"rb\") as fh:\n                code = compile(fh.read(), entry, \"exec\")\n            exec(code, {\"__name__\": \"__main__\", \"__file__\": entry, \"__cached__\": None, \"__loader__\": None, \"__package__\": None})\n        except SystemExit:\n            pass\n        except BaseException:\n            error = re.sub(r'File \"[^\"]*/', 'File \"', traceback.format_exc())",
  "new": "        refresh_round = 0\n        while True:\n            try:\n                importlib.invalidate_caches()\n                with open(entry, \"rb\") as fh:\n                    code = compile(fh.read(), entry, \"exec\")\n                exec(code, {\"__name__\": \"__main__\", \"__file__\": entry, \"__cached__\": None, \"__loader__\": None, \"__package__\": None})\n            except SystemExit:\n                pass\n            except BaseException:\n                error = re.sub(r'File \"[^\"]*/', 'File \"', traceback.format_exc())\n            refresh = _state.STATE.pop(\"refresh\", None)\n            if not refresh or error is not None or refresh_round >= 3:\n                break\n            if _state.STATE.get(\"abort\") or _state.STATE.get(\"resolved\") or _state.STATE.get(\"play_request\"):\n                break\n            refresh_round += 1\n            refresh_url = str(refresh.get(\"url\") or plugin_url)\n            _state.log_line(\"Container.Refresh: re-run \" + str(refresh_round) + \" \" + refresh_url)\n            _state.STATE[\"items\"] = []\n            _state.STATE[\"resolved\"] = None\n            _state.STATE[\"play_request\"] = None\n            _state.STATE[\"ended\"] = False\n            _state.STATE[\"succeeded\"] = True\n            _purge_addon_modules(addon_abs)\n            refresh_base = refresh_url.split(\"?\", 1)[0]\n            refresh_query = \"\"\n            if \"?\" in refresh_url:\n                refresh_query = \"?\" + refresh_url.split(\"?\", 1)[1]\n            sys.argv = [refresh_base, str(handle), refresh_query, refresh_url]",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt",
  "old": "                        runCatching { module.callAttr(\"give_text_answer\", answer.first, if (answer.second) 1 else 0) }\n                    } else {\n                        Thread.sleep(150)\n                    }",
  "new": "                        runCatching { module.callAttr(\"give_text_answer\", answer.first, if (answer.second) 1 else 0) }\n                    } else {\n                        val takenMulti = runCatching { module.callAttr(\"take_pending_multiselect\").toString() }.getOrDefault(String())\n                        if (takenMulti.isNotBlank()) {\n                            val chosenMulti = runCatching {\n                                val req = JSONObject(takenMulti)\n                                val optionsArray = req.optJSONArray(\"options\") ?: JSONArray()\n                                val options = List(optionsArray.length()) { index -> optionsArray.optString(index) }\n                                val preselectArray = req.optJSONArray(\"preselect\") ?: JSONArray()\n                                val preselect = List(preselectArray.length()) { index -> preselectArray.optInt(index) }\n                                KodiDialogBridge.showMultiSelect(req.optString(\"heading\"), options, preselect)\n                            }.getOrDefault(emptyList<Int>())\n                            runCatching { module.callAttr(\"give_multiselect_answer\", chosenMulti.joinToString(\",\")) }\n                        } else {\n                            Thread.sleep(150)\n                        }\n                    }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiDialogBridge.kt",
  "old": "object KodiDialogBridge {",
  "new": "/**\n * One Dialog.multiselect request: the Python thread blocks in\n * [KodiMultiSelectRequest.awaitResult] while the Kodi page renders\n * [KodiDialogBridge.pendingMulti] with checkboxes and answers it.\n */\nclass KodiMultiSelectRequest(\n    val heading: String,\n    val options: List<String>,\n    val preselect: List<Int>,\n) {\n    private val latch = CountDownLatch(1)\n    @Volatile private var result: List<Int> = emptyList()\n\n    fun answer(value: List<Int>) {\n        result = value\n        latch.countDown()\n    }\n\n    fun awaitResult(): List<Int> {\n        runCatching { latch.await(100, TimeUnit.SECONDS) }\n        return result\n    }\n}\n\nobject KodiDialogBridge {",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiDialogBridge.kt",
  "old": "    val pendingText = MutableStateFlow<KodiTextRequest?>(null)",
  "new": "    val pendingText = MutableStateFlow<KodiTextRequest?>(null)\n\n    val pendingMulti = MutableStateFlow<KodiMultiSelectRequest?>(null)",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiDialogBridge.kt",
  "old": "    fun answerText(request: KodiTextRequest, value: String, wasConfirmed: Boolean) {\n        if (pendingText.value === request) pendingText.value = null\n        request.answer(value, wasConfirmed)\n    }\n}",
  "new": "    fun answerText(request: KodiTextRequest, value: String, wasConfirmed: Boolean) {\n        if (pendingText.value === request) pendingText.value = null\n        request.answer(value, wasConfirmed)\n    }\n\n    fun showMultiSelect(heading: String, options: List<String>, preselect: List<Int>): List<Int> {\n        val request = KodiMultiSelectRequest(heading, options, preselect)\n        pendingMulti.value = request\n        val chosen = request.awaitResult()\n        if (pendingMulti.value === request) pendingMulti.value = null\n        return chosen\n    }\n\n    fun answerMulti(request: KodiMultiSelectRequest, value: List<Int>) {\n        if (pendingMulti.value === request) pendingMulti.value = null\n        request.answer(value)\n    }\n}",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "    val selectRequest by KodiDialogBridge.pending.collectAsState()\n    val shownSelect = selectRequest\n    if (shownSelect != null) {\n        KodiSelectDialog(request = shownSelect, onAnswer = { value -> KodiDialogBridge.answer(shownSelect, value) })\n    }",
  "new": "    val selectRequest by KodiDialogBridge.pending.collectAsState()\n    val shownSelect = selectRequest\n    if (shownSelect != null) {\n        KodiSelectDialog(request = shownSelect, onAnswer = { value -> KodiDialogBridge.answer(shownSelect, value) })\n    }\n    val multiRequest by KodiDialogBridge.pendingMulti.collectAsState()\n    val shownMulti = multiRequest\n    if (shownMulti != null) {\n        KodiMultiSelectDialog(request = shownMulti, onAnswer = { value -> KodiDialogBridge.answerMulti(shownMulti, value) })\n    }",
  "expect": 1
 },
 {
  "op": "replace",
  "file": "app/src/main/java/de/stubebox/tv/features/kodi/KodiScreen.kt",
  "old": "}\n\n@Composable\nprivate fun KodiAddonSettingsList(",
  "new": "}\n\n@Composable\nprivate fun KodiMultiSelectDialog(request: KodiMultiSelectRequest, onAnswer: (List<Int>) -> Unit) {\n    var checked by remember(request) { mutableStateOf(request.preselect.filter { it in request.options.indices }.toSet()) }\n    val focusers = remember(request) { List(request.options.size) { FocusRequester() } }\n    val okFocus = remember(request) { FocusRequester() }\n    val listState = rememberLazyListState()\n    val accent = stageAccent.accent\n    LaunchedEffect(request) {\n        if (focusers.isNotEmpty()) runCatching { focusers[0].requestFocus() } else runCatching { okFocus.requestFocus() }\n    }\n    Dialog(onDismissRequest = { onAnswer(emptyList()) }) {\n        Column(\n            Modifier.widthIn(min = 520.mpx, max = 760.mpx).clip(RoundedCornerShape(18.mpx)).background(StageColors.GlassOff).padding(20.mpx),\n        ) {\n            if (request.heading.isNotBlank()) {\n                Text(request.heading, style = stageText(20, 700), color = StageColors.Text, maxLines = 2, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(bottom = 14.mpx))\n            }\n            LazyColumn(\n                state = listState,\n                modifier = Modifier.heightIn(max = 420.mpx).fillMaxWidth(),\n                verticalArrangement = Arrangement.spacedBy(10.mpx),\n            ) {\n                itemsIndexed(request.options) { index, option ->\n                    val isChecked = index in checked\n                    StageSurface(\n                        onClick = { checked = if (isChecked) checked - index else checked + index },\n                        radius = 14.mpx,\n                        modifier = Modifier.fillMaxWidth().focusRequester(focusers[index]),\n                        focusStyle = StageFocus.FX,\n                        idle = Modifier.background(StageColors.ControlFill, RoundedCornerShape(14.mpx)),\n                    ) { focused ->\n                        Row(Modifier.fillMaxWidth().height(56.mpx).padding(horizontal = 16.mpx), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.mpx)) {\n                            Box(Modifier.size(26.mpx).clip(RoundedCornerShape(6.mpx)).background(if (isChecked) accent else StageColors.ControlFill))\n                            Text(option, style = stageText(17, 600), color = if (focused) StageColors.Text else StageColors.Muted, maxLines = 1, overflow = TextOverflow.Ellipsis)\n                        }\n                    }\n                }\n            }\n            Row(Modifier.fillMaxWidth().padding(top = 16.mpx), horizontalArrangement = Arrangement.spacedBy(12.mpx)) {\n                de.stubebox.tv.ui.stage.StageButton(stringResource(R.string.common_cancel), onClick = { onAnswer(emptyList()) }, height = 56.mpx, textSize = 19)\n                de.stubebox.tv.ui.stage.StageButton(stringResource(R.string.common_done), onClick = { onAnswer(checked.sorted()) }, height = 56.mpx, textSize = 19, modifier = Modifier.focusRequester(okFocus))\n            }\n        }\n    }\n}\n\n@Composable\nprivate fun KodiAddonSettingsList(",
  "expect": 1
 },
 {
  "op": "append",
  "file": "tools/i18n/safe_literals.txt",
  "content": "1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\toptions\n1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\theading\n1\tjson\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tpreselect\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\ttake_pending_multiselect\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\tgive_multiselect_answer\n1\ttechnical\tapp/src/main/java/de/stubebox/tv/features/kodi/KodiRunner.kt\t,\n"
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
