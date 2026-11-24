package de.stubebox.tv.di

import de.stubebox.tv.features.sports.SportsPlayback
import de.stubebox.tv.features.pip.PictureInPicture
import de.stubebox.tv.features.sports.SportsSettingsViewModel
import de.stubebox.tv.features.sports.SportsViewModel
import org.koin.core.module.dsl.viewModel
import org.koin.core.module.dsl.singleOf
import org.koin.core.module.dsl.viewModelOf
import de.stubebox.tv.features.more.MoreCountsViewModel
import de.stubebox.tv.features.shell.RailCountsViewModel
import org.koin.dsl.module
import de.stubebox.tv.features.categorylock.CategoryLockViewModel
import de.stubebox.tv.features.customize.CustomizeItemsViewModel
import de.stubebox.tv.features.customize.CustomizeViewModel
import de.stubebox.tv.features.settings.lock.SettingsPinViewModel
import de.stubebox.tv.features.downloads.DownloadsViewModel
import de.stubebox.tv.features.recordings.RecordingsViewModel
import de.stubebox.tv.features.epg.EpgViewModel
import de.stubebox.tv.core.content.SearchReader
import de.stubebox.tv.core.home.HomeFeedReader
import de.stubebox.tv.core.live.GuideReader
import de.stubebox.tv.core.live.LiveEpgReader
import de.stubebox.tv.features.home.HomeViewModel
import de.stubebox.tv.features.live.LiveViewModel
import de.stubebox.tv.features.movies.MovieViewModel
import de.stubebox.tv.features.profiles.ProfileGateSessionViewModel
import de.stubebox.tv.features.profiles.ProfilesViewModel
import de.stubebox.tv.features.search.SearchViewModel
import de.stubebox.tv.features.series.SeriesViewModel
import de.stubebox.tv.features.settings.LocalAutoSyncViewModel
import de.stubebox.tv.features.settings.LocalSyncViewModel
import de.stubebox.tv.features.settings.BackupViewModel
import de.stubebox.tv.features.settings.ChannelNameCleanupViewModel
import de.stubebox.tv.features.settings.DeleteSubtitlesViewModel
import de.stubebox.tv.features.settings.EpgSourcesViewModel
import de.stubebox.tv.features.settings.HomeSettingsViewModel
import de.stubebox.tv.features.settings.LanguageSettingsViewModel
import de.stubebox.tv.features.settings.OpenSubtitlesViewModel
import de.stubebox.tv.features.settings.PlayerButtonsSettingsViewModel
import de.stubebox.tv.features.settings.SettingsViewModel
import de.stubebox.tv.features.setup.DisplaySizeViewModel
import de.stubebox.tv.features.setup.SetupViewModel
import de.stubebox.tv.features.shell.ShellViewModel
import de.stubebox.tv.features.subtitles.FolderSubtitleViewModel
import de.stubebox.tv.features.subtitles.SubtitleSearchViewModel

/**
 * Root Koin module. Each feature will contribute its own bindings as the app grows;
 * for now this wires settings persistence and the shell view model.
 *
 * ViewModels are bound with `viewModelOf(::X)` constructor references, never positional `get()`
 * lists: with 15-23 parameters, a positional list only has to *count* right, so inserting or
 * reordering two same-typed parameters would silently swap two dependencies at runtime with no
 * compile error and no Koin error. A constructor reference binds by the declared constructor, so
 * reordering is safe and a missing binding fails immediately, naming the type.
 */
val appModule = module {
    viewModelOf(::ShellViewModel)
    // Home's rails are core's, shared with the phone app; the view model only decorates them.
    // LiveEpgReader is registered because GuideReader now needs one: a guide row whose stored data
    // has run out falls back to the provider's short-EPG, which is this reader's to fetch. One
    // instance, so the grid, the Live rows and the preview pane share its cache instead of each
    // asking the provider the same question.
    singleOf(::LiveEpgReader)
    singleOf(::GuideReader)
    singleOf(::SearchReader)
    singleOf(::HomeFeedReader)
    // Sports Hub: which match the playing channel came from. Lazy; nothing runs until it is asked.
    singleOf(::SportsPlayback)
    // Picture-in-picture when leaving the app: one instance shared by the activity and the shell.
    singleOf(::PictureInPicture)
    // Process-long scope for work that must outlive the screen that started it (a first-run restore).
    single<kotlinx.coroutines.CoroutineScope> {
        kotlinx.coroutines.CoroutineScope(kotlinx.coroutines.SupervisorJob() + kotlinx.coroutines.Dispatchers.Default)
    }
    viewModelOf(::HomeViewModel)
    viewModelOf(::SetupViewModel)
    viewModelOf(::DisplaySizeViewModel)
    // Takes a Context first; Koin resolves it from androidContext().
    //
    // Spelled out rather than `viewModelOf(::LiveViewModel)`: that reflective helper is generated for
    // up to 22 constructor parameters and this class now has 25. The failure is a "none of the
    // following candidates is applicable" at the call above, which says nothing about arity — hence
    // this note. Every argument is resolved by type, so the order here does not matter.
    viewModel {
        LiveViewModel(
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
        )
    }
    viewModelOf(::MovieViewModel)
    viewModelOf(::SportsViewModel)
    viewModelOf(::SportsSettingsViewModel)
    viewModelOf(::PlayerButtonsSettingsViewModel)
    viewModelOf(::SeriesViewModel)
    viewModelOf(::SearchViewModel)
    viewModelOf(::ProfilesViewModel)
    // Activity-scoped session state for the profile gate (configuration-only retention, no saved
    // state — see ProfileGateSessionViewModel).
    viewModelOf(::ProfileGateSessionViewModel)
    // 24 constructor parameters — past the highest arity Koin's `*Of` DSL generates, so this one
    // binding stays explicit. Named arguments give it the same guarantee viewModelOf gives the rest:
    // reordering the constructor is safe, and adding a parameter is a compile error here, not a
    // silently mis-wired dependency at runtime.
    viewModel {
        SettingsViewModel(
            profileDao = get(),
            sourceDao = get(),
            sourceRepository = get(),
            settings = get(),
            importFinalizer = get(),
            channelDao = get(),
            categoryDao = get(),
            customizationStore = get(),
            navVisibility = get(),
            userDataWriter = get(),
            epgRepository = get(),
            epgSourceStore = get(),
            launcherIntegrationRepository = get(),
            catalogSyncScheduler = get(),
            okHttpClient = get(),
            metadataProvider = get(),
            metadataRepository = get(),
            metadataBudget = get(),
            stalkerAuth = get(),
            stalkerClient = get(),
            xtreamClient = get(),
            sourceTester = get(),
            companion = get(),
            vodEngineStore = get(),
            forceMpvStore = get(),
            playbackPrefs = get(),
            connectionLimits = get(),
            player = get(),
            livePreview = get(),
            enginePool = get(),
            importer = get(),
            sourceEditor = get(),
        )
    }
    viewModelOf(::LocalSyncViewModel)
    viewModelOf(::LocalAutoSyncViewModel)
    viewModelOf(::HomeSettingsViewModel)
    viewModelOf(::LanguageSettingsViewModel)
    viewModelOf(::OpenSubtitlesViewModel)
    viewModelOf(::DeleteSubtitlesViewModel)
    viewModelOf(::SubtitleSearchViewModel)
    viewModelOf(::FolderSubtitleViewModel)
    viewModelOf(::DownloadsViewModel)
    viewModelOf(::RecordingsViewModel)
    // 22 constructor parameters — spelled out like LiveViewModel, at the edge of what viewModelOf generates.
    viewModel {
        EpgViewModel(
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
            get(),
        )
    }
    viewModelOf(::CustomizeViewModel)
    viewModelOf(::SettingsPinViewModel)
    viewModelOf(::CustomizeItemsViewModel)
    viewModelOf(::BackupViewModel)
    viewModelOf(::EpgSourcesViewModel)
    viewModelOf(::ChannelNameCleanupViewModel)
    // The counts the More rows and the Favourites / History tabs carry.
    viewModelOf(::MoreCountsViewModel)
    // The counts beside the sections in the open Stage rail.
    viewModelOf(::RailCountsViewModel)
    viewModelOf(::CategoryLockViewModel)
    single { de.stubebox.tv.features.settings.lock.MenuChangeGate(get()) }
}
