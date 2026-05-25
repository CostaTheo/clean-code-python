// build.gradle.kts (app level)
// This file lists all the "ingredients" (libraries) our app needs
// and configures how it gets built and installed on your watch

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.galaxywatch.hydration"
    compileSdk = 34   // We compile against Android 14's SDK

    defaultConfig {
        applicationId = "com.galaxywatch.hydration"  // Unique ID for the app
        minSdk = 30    // Minimum: Wear OS 3.0 (Galaxy Watch 4+)
        targetSdk = 34
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release {
            // Shrinks the app size when building for release
            isMinifyEnabled = false
        }
    }

    // Enables the Compose UI toolkit
    buildFeatures {
        compose = true
    }

    composeOptions {
        kotlinCompilerExtensionVersion = "1.5.8"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_1_8
        targetCompatibility = JavaVersion.VERSION_1_8
    }

    kotlinOptions {
        jvmTarget = "1.8"
    }
}

dependencies {
    // ── Wear OS & UI ──────────────────────────────────────
    // The core Wear OS library
    implementation("androidx.wear:wear:1.3.0")

    // Compose for Wear OS — lets us build the UI with Kotlin code
    implementation("androidx.wear.compose:compose-material:1.3.0")
    implementation("androidx.wear.compose:compose-foundation:1.3.0")
    implementation("androidx.wear.compose:compose-navigation:1.3.0")

    // Standard Compose libraries
    val composeBom = platform("androidx.compose:compose-bom:2024.02.00")
    implementation(composeBom)
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-tooling-preview")

    // ── Architecture (how the app is organised) ───────────
    // ViewModel — the "brain" that holds app state
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.7.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.7.0")
    implementation("androidx.activity:activity-compose:1.8.2")

    // ── Data Storage ──────────────────────────────────────
    // DataStore — saves data like a tiny database (remembers your intake)
    implementation("androidx.datastore:datastore-preferences:1.0.0")

    // ── Coroutines — for background tasks (saving data without freezing UI)
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.7.3")

    // ── Watch Face Complication ───────────────────────────
    // Lets us provide a complication to your watch face
    implementation("androidx.wear.watchface:watchface-complications-data-source-ktx:1.2.1")
}
