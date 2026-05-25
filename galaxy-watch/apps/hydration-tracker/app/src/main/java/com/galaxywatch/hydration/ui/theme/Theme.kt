package com.galaxywatch.hydration.ui.theme

// ════════════════════════════════════════════════════════════
// Theme.kt
// ════════════════════════════════════════════════════════════
//
// WHAT THIS FILE DOES:
// Defines the visual style (colours, typography) for the whole app.
// By centralising colours here, you can retheme the entire app
// by changing values in just this one file.
//
// ════════════════════════════════════════════════════════════

import androidx.compose.runtime.Composable
import androidx.wear.compose.material.MaterialTheme

// ── Colours ─────────────────────────────────────────────────
// These are used throughout the app. Change them to customise!
object HydrationColors {
    // Primary action colour — the main blue of the app
    // Change this to make the whole app feel different
    val Primary = androidx.compose.ui.graphics.Color(0xFF4FC3F7)     // Sky blue

    // Success/goal-reached colour
    val Success = androidx.compose.ui.graphics.Color(0xFF32D74B)     // Lime green

    // Warning — low hydration
    val Warning = androidx.compose.ui.graphics.Color(0xFFFFA726)     // Amber

    // Background — dark for AMOLED screens (saves battery!)
    val Background = androidx.compose.ui.graphics.Color(0xFF0D0D0D)  // Near-black

    // Surface — slightly lighter than background
    val Surface = androidx.compose.ui.graphics.Color(0xFF1E1E1E)

    // Text colours
    val TextPrimary = androidx.compose.ui.graphics.Color(0xFFFFFFFF)
    val TextSecondary = androidx.compose.ui.graphics.Color(0xFF888888)
}

// ── Theme Wrapper ────────────────────────────────────────────
// Every app screen is wrapped in this to get the right colours & fonts
@Composable
fun HydrationTheme(content: @Composable () -> Unit) {
    MaterialTheme(content = content)
}
