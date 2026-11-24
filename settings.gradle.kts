pluginManagement {
    repositories {
        google {
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("com\\.google.*")
                includeGroupByRegex("androidx.*")
            }
        }
        mavenCentral()
        gradlePluginPortal()
    }
}
plugins {
    id("org.gradle.toolchains.foojay-resolver-convention") version "1.0.0"
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        // A libmpv built on this PC (Stubebox_libmpv's buildscripts/wsl_build.sh), only while
        // the build command carries -Pstubebox.libmpvLocalRepo=<folder> (never a file) — core's :player-core then asks
        // for version "local". Core's settings carry the same lines.
        providers.gradleProperty("stubebox.libmpvLocalRepo").orNull?.let { dir ->
            maven {
                name = "LocalLibmpv"
                url = uri(file(dir))
                content { includeVersion("de.stubebox.tv", "libmpv", "local") }
            }
        }
        google()
        mavenCentral()
        // Stubebox's own Maven repository — public, no login: de.stubebox.tv:core and :player-core
        // (built from https://github.com/sir-crackalot/Stubebox_Core) and de.stubebox.tv:libmpv, the mpv engine
        // (https://github.com/sir-crackalot/Stubebox_libmpv). Served from Stubebox_Core's gh-pages branch.
        maven {
            name = "Stubebox"
            url = uri("https://sir-crackalot.github.io/Stubebox_Core/maven")
            content { includeGroup("de.stubebox.tv") }
        }
    }
}

// Local development: build against core's own source instead of the published artifact, so a core
// edit reaches this app with no publish step. Gradle substitutes the dependency automatically
// because Stubebox_Core publishes under the same group and artifact ids this app asks for. CI leaves
// stubebox.corePath unset and resolves the pinned version instead.
// Set it in ~/.gradle/gradle.properties, never here:  stubebox.corePath=/pfad/zu/Stubebox_Core
providers.gradleProperty("stubebox.corePath").orNull?.takeIf { it.isNotBlank() }?.let { includeBuild(it) }

rootProject.name = "Stubebox"
include(":app")
// Baseline-profile generator. Test-only module: it ships nothing to users, it records
// the cold-start journey on a device and writes the profile :app packages.
include(":baselineprofile")
 