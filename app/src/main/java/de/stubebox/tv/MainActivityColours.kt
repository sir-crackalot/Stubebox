package de.stubebox.tv

// One launcher activity per icon colour, so each can carry its own icon, banner and launch-screen theme
// (see the manifest and core's AppIconSwitcher). No code of their own: MainActivity is the app.
class MainActivitySunflower : MainActivity()
class MainActivityCobalt : MainActivity()
class MainActivityTomato : MainActivity()
class MainActivityBoard : MainActivity()
class MainActivityPetrol : MainActivity()
class MainActivityOlive : MainActivity()
class MainActivityOliveCream : MainActivity()
class MainActivityPixel : MainActivity()

/** The launch theme with the still mark (values-v31 `….Still`), for Animations Off. */
internal fun stillLaunchTheme(icon: de.stubebox.tv.core.brand.AppIcon): Int = when (icon) {
    de.stubebox.tv.core.brand.AppIcon.PETROL -> R.style.Theme_Stubebox_Starting_Petrol_Still
    de.stubebox.tv.core.brand.AppIcon.SUNFLOWER -> R.style.Theme_Stubebox_Starting_Sunflower_Still
    de.stubebox.tv.core.brand.AppIcon.COBALT -> R.style.Theme_Stubebox_Starting_Cobalt_Still
    de.stubebox.tv.core.brand.AppIcon.TOMATO -> R.style.Theme_Stubebox_Starting_Tomato_Still
    de.stubebox.tv.core.brand.AppIcon.BOARD -> R.style.Theme_Stubebox_Starting_Board_Still
    de.stubebox.tv.core.brand.AppIcon.EGGSHELL -> R.style.Theme_Stubebox_Starting_Eggshell_Still
    de.stubebox.tv.core.brand.AppIcon.OLIVE -> R.style.Theme_Stubebox_Starting_Olive_Still
    de.stubebox.tv.core.brand.AppIcon.OLIVE_CREAM -> R.style.Theme_Stubebox_Starting_OliveCream_Still
    de.stubebox.tv.core.brand.AppIcon.PIXEL -> R.style.Theme_Stubebox_Starting_Pixel_Still
}
