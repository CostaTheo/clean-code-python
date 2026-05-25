// settings.gradle.kts
// This file tells Android Studio the name of your project
// and where to find the code libraries it needs

pluginManagement {
    repositories {
        google()           // Google's library repository
        mavenCentral()     // Central open-source library repository
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

// The name of this project (shows in Android Studio title bar)
rootProject.name = "HydrationTracker"

// The app module (the actual code lives here)
include(":app")
