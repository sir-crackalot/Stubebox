package de.stubebox.tv.ui.components

import org.junit.Assert.assertEquals
import org.junit.Test
import de.stubebox.tv.core.ui.stage.StageGlyph

class StageGlyphsTest {

    // Every core glyph but the phone-only three finds its StubeboxIcon by name; a renamed entry fails here, not on screen.
    @Test
    fun everyCoreGlyphButThePhoneOnesHasAnStubeboxIcon() = assertEquals(
        StageGlyph.entries.map { it.name } - setOf("PLUS", "MOON", "EYE"),
        StageGlyphPaths.keys.map { it.name },
    )
}
