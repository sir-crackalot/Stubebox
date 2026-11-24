package de.stubebox.tv.di

import org.koin.android.ext.koin.androidContext
import org.koin.dsl.module
import de.stubebox.tv.player.HeroPreviewEngine
import de.stubebox.tv.player.StubeboxPlayer
import de.stubebox.tv.player.livePreviewEngine
import de.stubebox.tv.player.stubeboxPlayer

/** App-wide libmpv player. */
val playerModule = module {
    // Tails own-process logcat for MediaCodec/AudioTrack errors the engines can't expose.
    single { de.stubebox.tv.player.PlayerDiagnostics() }
    // Both engines are built by core's shared builders (named arguments, one copy for both apps).
    single { stubeboxPlayer() }
    // ExoPlayer engine for the fast Live preview pane (mpv stays the full/fullscreen player).
    single { livePreviewEngine() }
    // Multiview's engines. The `single` above stays exactly what it was — the one long-lived engine
    // behind the Live preview pane and promoted fullscreen playback. The pool builds its own, one per
    // tile, and is the only thing that owns more than one at a time.
    single { de.stubebox.tv.player.LiveEnginePool { livePreviewEngine() } }
    // Muted ExoPlayer engine for the Home hero preview. The last argument lets it ask whether mpv is
    // already streaming, so a one-session provider isn't locked out by the hero preview.
    // Resolved lazily inside the lambda to keep this free of a construction-order dependency.
    single { HeroPreviewEngine(androidContext(), get(), get(), streamInUse = { get<StubeboxPlayer>().hasActiveStream }) }
    // Every engine above, so Home / the screensaver / memory pressure reach all of them in one call —
    // the Multiview pool included, which the hand-kept list in MainActivity used to miss.
    single {
        de.stubebox.tv.player.PlaybackEngines(
            player = get(),
            livePreview = get(),
            pool = get(),
            heroPreview = get(),
        )
    }
    // Whether the app can be seen and heard: the activity started and the television still connected.
    // MainActivity feeds it and frees / restores the engines on its changes.
    single { de.stubebox.tv.core.player.PlaybackVisibilityWatch(androidContext()) }
    // A screen of another app that Stubebox opens itself: no picture-in-picture, the same stop as Home.
    single {
        val engines = get<de.stubebox.tv.player.PlaybackEngines>()
        de.stubebox.tv.features.pip.AppHandOff(
            holdWindow = get<de.stubebox.tv.features.pip.PictureInPicture>()::holdWindow,
            stopPlayback = engines::onAppBackgrounded,
            restorePlayback = engines::onAppForegrounded,
        )
    }
    // Audio focus (duck-don't-pause) + the system MediaSession, driven by whichever engine is playing.
    single { de.stubebox.tv.player.PlaybackSession(androidContext()) }
    // Ends itself when the session detaches; what "stop" means is assigned by the shell.
    single { de.stubebox.tv.player.ScreenOff(androidContext()) }
    single { de.stubebox.tv.player.SleepTimer(active = get<de.stubebox.tv.player.PlaybackSession>().active, screenOff = get(), itemEnd = get<StubeboxPlayer>()) }
    // Bridges the playing item to the OpenSubtitles search. Bound here rather than with the rest of
    // the subtitle stack because it takes the player; it follows the engine to :player-core.
    single { de.stubebox.tv.core.subtitles.SubtitleController(get(), get(), get(), get()) }
}
