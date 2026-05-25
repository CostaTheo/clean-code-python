// build.gradle.kts (project level)
// This file sets up the build system for the WHOLE project
// Think of it as the "settings" for how the app is compiled

plugins {
    // Android application plugin — needed for any Android app
    id("com.android.application") version "8.2.2" apply false
    // Kotlin plugin — the programming language we use
    id("org.jetbrains.kotlin.android") version "1.9.22" apply false
}
