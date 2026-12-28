# Stubebox release keep rules (R8). Each rule guards a runtime lookup that R8 can't see
# statically — trim only with a full on-device regression (sync, both engines, backup).

# --- Crash reports: keep readable stack traces (mapping.txt still needed for names) ---
-keepattributes SourceFile,LineNumberTable
-renamesourcefileattribute SourceFile

# --- libmpv JNI: native code resolves MPVLib and its event callbacks by name ---
-keep class dev.jdtech.mpv.** { *; }

# --- WorkManager: workers are re-instantiated by FQCN string (KoinWorkerFactory matches
#     workerClassName against ::class.java.name, and WorkManager persists the name in its DB
#     across app updates) ---
-keep class * extends androidx.work.ListenableWorker

# --- Room: Room.getGeneratedImplementation() derives this exact class name and loads it
#     reflectively. Keep the generated database entry point in optimized release builds. ---
-keep class de.stubebox.tv.core.database.StubeboxDatabase_Impl { *; }

# --- Persisted enum names: DataStore prefs, backup JSON ("t" = MediaType.name), and
#     per-setting modes (ZoomMode, ThemeMode, StartupMode, AnimationLevel, ResumeMode,
#     EpgAutoRefresh, PlaylistAutoRefresh, ...) round-trip through Enum.name/valueOf.
#     Renaming a constant would silently reset settings and break old backups. ---
-keep enum de.stubebox.tv.** { *; }

# --- Chaquopy: the Python runtime is entered from JNI; keep its Java side intact ---
-keep class com.chaquo.python.** { *; }

# --- R8 optimization OFF (VerifyError fix, 1e.9.1): the optimizer miscompiles the
#     huge StubeboxShell composable (ART VerifyError at startup). Shrinking and
#     obfuscation stay enabled; only code optimization is disabled. AGP 9 dropped
#     the plain proguard-android.txt ruleset, so this goes in the project rules. ---
-dontoptimize
