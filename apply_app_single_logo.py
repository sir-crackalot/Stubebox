#!/usr/bin/env python3
"""Stubebox (App): Ein Logo ueberall (stubelogo), Icon-Auswahl raus.

Im Stubebox-Root ausfuehren: python3 apply_app_single_logo.py
Bricht mit Exit 1, wenn ein Muster nicht gefunden wird.

Voraussetzung (per curl laden):
  stubelogo.png        -> Maske (weisser Drache, transparent)
  stubelogo_banner.png -> Banner 640x360 (schwarz, Logo mittig)

Macht:
- Kopiert die Maske auf alle Launcher-Foregrounds (mipmap-xxxhdpi, 9 Varianten),
  alle In-App-Marken (mark/mark_small, je 9), das Monochrom-Icon und
  drawable-nodpi/stubelogo.png (fuer Code-Referenzen). Das Banner auf alle 9 Banner.
- Launcher-Hintergruende (alle 9 Farben) werden in app-Farben auf Schwarz gesetzt.
- BrandMark zeichnet immer die Maske (mit Akzent-Farbe, wenn "Akzent-Logo" an;
  weiss in den Auswahl-Kacheln) statt der 9 Farb-Varianten.
- RailAvatar-Fallback (M-Punkt in schmaler Leiste) zeigt die Maske in Akzent-Farbe.
- DisplaySizeStep: App-Symbol-Zeile + Auswahl-Popup + Swatches raus.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path.cwd()
EDITS = []
COPIES = []  # (src, dst)

def edit(rel, old, new):
    EDITS.append((rel, old, new))

def copy(src, dst):
    COPIES.append((src, dst))

MASK = "stubelogo.png"
BANNER = "stubelogo_banner.png"
REQUIRED = [MASK, BANNER]

VARIANTS = ["tomato", "sunflower", "pixel", "petrol", "olive", "olive_cream",
            "eggshell", "cobalt", "board"]

RES = "app/src/main/res"
for v in VARIANTS:
    copy(MASK, f"{RES}/mipmap-xxxhdpi/stubebox_icon_{v}_foreground.png")
    copy(MASK, f"{RES}/drawable-nodpi/stubebox_mark_{v}.png")
    copy(MASK, f"{RES}/drawable-nodpi/stubebox_mark_small_{v}.png")
    copy(BANNER, f"{RES}/drawable-nodpi/stubebox_banner_{v}.png")
copy(MASK, f"{RES}/drawable-nodpi/stubebox_icon_monochrome.png")
copy(MASK, f"{RES}/drawable-nodpi/stubelogo.png")

SW = "app/src/main/java/de/stubebox/tv/features/setup/SetupWizard.kt"
BL = "app/src/main/java/de/stubebox/tv/ui/components/BrandLockup.kt"
RAIL = "app/src/main/java/de/stubebox/tv/features/shell/components/StageRail.kt"
COL = "app/src/main/res/values/colors.xml"

# ---- 0) Launcher-Hintergruende auf Schwarz ----
edit(COL,
"""    <color name="stubebox_window_bg">#040e0b</color>
</resources>
""",
"""    <color name="stubebox_window_bg">#040e0b</color>
    <!-- Single-logo override: black launcher background so the white logo reads on every variant. -->
    <color name="stubebox_icon_bg_petrol">#FF000000</color>
    <color name="stubebox_icon_bg_sunflower">#FF000000</color>
    <color name="stubebox_icon_bg_cobalt">#FF000000</color>
    <color name="stubebox_icon_bg_tomato">#FF000000</color>
    <color name="stubebox_icon_bg_board">#FF000000</color>
    <color name="stubebox_icon_bg_eggshell">#FF000000</color>
    <color name="stubebox_icon_bg_olive">#FF000000</color>
    <color name="stubebox_icon_bg_olive_cream">#FF000000</color>
    <color name="stubebox_icon_bg_pixel">#FF000000</color>
</resources>
""")

# ---- 1) BrandMark: immer die Maske ----
edit(BL,
"""/**
 * The icon's flat mark (no shadow, no next card); at 32 dp and below the simpler small drawing. Pixel
 * above 32 dp is its dot matrix ([PixelMark]). With Accent-colored logo on, the play triangle takes the
 * accent: on a card a white triangle is drawn over the card's own and tinted (Pixel has none).
 * [followAccent] false draws the icon as the launcher shows it (the icon pickers).
 */
@Composable
fun BrandMark(icon: AppIcon, size: Dp, modifier: Modifier = Modifier, followAccent: Boolean = true) {
    val small = size <= 32.dp
    val accent = accentTriangle().takeIf { followAccent }
    Box(modifier.size(size)) {
        Image(painterResource(if (small) icon.markSmall else icon.mark), contentDescription = null, modifier = Modifier.fillMaxSize())
        if (accent != null && icon.isCard(small)) {
            Image(
                painterResource(if (small) R.drawable.stubebox_mark_play_small else R.drawable.stubebox_mark_play),
                contentDescription = null,
                modifier = Modifier.fillMaxSize(),
                colorFilter = ColorFilter.tint(accent),
            )
        }
    }
}
""",
"""/**
 * The single Stubebox mark: the white logo mask, tinted with the accent when
 * Accent-colored logo is on ([followAccent] false shows it white, as in the pickers).
 */
@Composable
fun BrandMark(icon: AppIcon, size: Dp, modifier: Modifier = Modifier, followAccent: Boolean = true) {
    val accent = accentTriangle().takeIf { followAccent }
    Image(
        painterResource(R.drawable.stubelogo),
        contentDescription = null,
        modifier = modifier.size(size),
        colorFilter = accent?.let { ColorFilter.tint(it) },
    )
}
""")

edit(BL,
"""import androidx.compose.foundation.layout.Box
""",
"")

edit(BL,
"""import androidx.compose.foundation.layout.fillMaxSize
""",
"")

# ---- 2) RailAvatar-Fallback: Maske in Akzent-Farbe ----
edit(RAIL,
"""import androidx.compose.ui.graphics.Brush
""",
"""import androidx.compose.ui.graphics.ColorFilter
""")

edit(RAIL,
"""/**
 * `.frail .av`: the profile's avatar or own picture in a circle; with neither, its initial on the orange
 * gradient, 20/800 in #2A0D12. More's profile row draws it 58 / 24.
 */""",
"""/**
 * `.frail .av`: the profile's avatar or own picture in a circle; with neither, the logo mask
 * in the accent color. More's profile row draws it 58 / 24.
 */""")

edit(RAIL,
"""    Box(
        Modifier
            .size(size.mpx)
            .background(Brush.linearGradient(listOf(Color(0xFFFFB35C), Color(0xFFFF5F7A))), CircleShape),
        contentAlignment = Alignment.Center,
    ) {
        Text(initial, style = stageText(textSize, 800), color = Color(0xFF2A0D12), maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
""",
"""    Image(
        painter = painterResource(R.drawable.stubelogo),
        contentDescription = null,
        modifier = Modifier.size(size.mpx).clip(CircleShape),
        colorFilter = ColorFilter.tint(stageAccent.accent),
    )
""")

# ---- 3) DisplaySizeStep: App-Symbol-Auswahl raus ----
edit(SW,
"""/**
 * First-run interface size: UI zoom and text size as steppers (◀ ▶), the app icon, and a
 * sample row to judge them by. Both steppers write straight through, so the whole step — rows and
 * sample alike — resizes as the user presses. No draft state and no Apply.
 */""",
"""/**
 * First-run interface size: UI zoom and text size as steppers (◀ ▶), and a
 * sample row to judge them by. Both steppers write straight through, so the whole step — rows and
 * sample alike — resizes as the user presses. No draft state and no Apply.
 */""")

edit(SW,
"""    val appIcon by vm.appIcon.collectAsStateWithLifecycle()
""",
"")

edit(SW,
"""    var pickIcon by remember { mutableStateOf(false) }
""",
"")

edit(SW,
"""        val icons = AppIcon.entries
        val at = icons.indexOf(appIcon).coerceAtLeast(0)
        StageSettingRow(
            icon = StubeboxIcon.SPARKLE,
            title = stringResource(R.string.settings_app_icon),
            desc = stringResource(R.string.setup_line_app_icon),
            value = SettingValue.Custom { AppIconSwatches(icons, appIcon) },
            onClick = { pickIcon = true },
            onStep = { dir -> vm.setAppIcon(icons[(at + dir + icons.size) % icons.size]) },
        )
""",
"")

edit(SW,
"""    // OK on App icon: the icon tiles in a popup (no restart question — nothing is on the home screen yet).
    if (pickIcon) {
        val tileFocus = remember { FocusRequester() }
        LaunchedEffect(Unit) { kotlinx.coroutines.delay(60); runCatching { tileFocus.requestFocus() } }
        de.stubebox.tv.ui.stage.StagePopup(onDismiss = { pickIcon = false }, title = stringResource(R.string.settings_app_icon), eyebrow = null, width = 880.mpx) {
            de.stubebox.tv.ui.components.AppIconPicker(
                selected = appIcon,
                onPick = { vm.setAppIcon(it); pickIcon = false },
                firstFocus = tileFocus,
            )
        }
    }

""",
"")

edit(SW,
"""/** The app icon row's value: the first five icon colours, the chosen one ringed, then "+N". */
@Composable
private fun AppIconSwatches(icons: List<AppIcon>, chosen: AppIcon) {
    val a = stageAccent
    val shown = (icons.take(5) + chosen).distinct().take(5)
    Row(horizontalArrangement = Arrangement.spacedBy(8.mpx), verticalAlignment = Alignment.CenterVertically) {
        shown.forEach { icon ->
            Box(
                Modifier
                    .size(34.mpx)
                    .then(if (icon == chosen) Modifier.border(2.mpx, a.accent, RoundedCornerShape(9.mpx)) else Modifier),
                contentAlignment = Alignment.Center,
            ) { BrandMark(icon, 30.mpx, followAccent = false) }
        }
        if (icons.size > shown.size) {
            Text("+" + localizedInteger(icons.size - shown.size, grouping = false), style = stageText(17, 700), color = StageColors.Muted)
        }
    }
}

""",
"")

edit(SW,
"""import de.stubebox.tv.core.brand.AppIcon
""",
"")

edit(SW,
"""import de.stubebox.tv.ui.components.BrandMark
""",
"")

def main():
    fails = []
    for rel in REQUIRED:
        if not (ROOT / rel).is_file():
            print(f"FEHLT Datei (zuerst per curl laden): {rel}")
            fails.append(rel)
    for rel, old, new in EDITS:
        p = ROOT / rel
        if not p.is_file():
            print(f"FEHLT Datei: {rel}")
            fails.append(rel)
            continue
        t = p.read_text()
        if old == "":
            continue
        if old not in t:
            if new in t:
                print(f"OK (bereits drin): {rel}")
            else:
                print(f"MUSTER NICHT GEFUNDEN: {rel}")
                fails.append(rel)
            continue
        p.write_text(t.replace(old, new, 1))
        print(f"OK: {rel}")
    for src, dst in COPIES:
        s = ROOT / src
        d = ROOT / dst
        if not s.is_file():
            print(f"FEHLT Datei: {src}")
            fails.append(src)
            continue
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_bytes(s.read_bytes())
    if not fails:
        print(f"OK: {len(COPIES)} Logo-Dateien kopiert.")
    if fails:
        print(f"\n{len(fails)} Stelle(n) fehlgeschlagen - nichts committen.")
        return 1
    print("\nAlle Edits drin.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
