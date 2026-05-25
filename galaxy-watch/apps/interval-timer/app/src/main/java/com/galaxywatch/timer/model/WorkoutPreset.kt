package com.galaxywatch.timer.model

// ════════════════════════════════════════════════════════════
// WorkoutPreset.kt
// ════════════════════════════════════════════════════════════
//
// WHAT THIS FILE DOES:
// Defines all the workout presets — the ready-made interval
// configurations you can pick before starting a session.
//
// Adding a new preset is just adding a new line below!
// ════════════════════════════════════════════════════════════

// A WorkoutPreset is a data class — a simple container for values
// "data class" automatically gives you .equals(), .copy(), .toString()
data class WorkoutPreset(
    val id: String,                    // Unique ID for this preset
    val name: String,                  // Display name (e.g. "Tabata")
    val emoji: String,                 // Icon shown in the list
    val workSeconds: Int,              // How long the "work" phase lasts
    val restSeconds: Int,              // How long the "rest" phase lasts
    val rounds: Int,                   // How many work/rest cycles to do
    val description: String            // Short description for the user
)

// ── All available presets ────────────────────────────────────
// Add your own here! Just copy an existing one and change the values.
object WorkoutPresets {

    val TABATA = WorkoutPreset(
        id = "tabata",
        name = "Tabata",
        emoji = "🔥",
        workSeconds = 20,
        restSeconds = 10,
        rounds = 8,
        description = "20s on, 10s off × 8 rounds (4 min total)"
    )

    val HIIT_30_30 = WorkoutPreset(
        id = "hiit_30_30",
        name = "HIIT 30/30",
        emoji = "⚡",
        workSeconds = 30,
        restSeconds = 30,
        rounds = 10,
        description = "30s on, 30s off × 10 rounds (10 min total)"
    )

    val AMRAP = WorkoutPreset(
        id = "amrap",
        name = "AMRAP",
        emoji = "💪",
        workSeconds = 40,
        restSeconds = 20,
        rounds = 6,
        description = "40s on, 20s off × 6 rounds (6 min total)"
    )

    val BEGINNER = WorkoutPreset(
        id = "beginner",
        name = "Beginner",
        emoji = "🌱",
        workSeconds = 20,
        restSeconds = 40,
        rounds = 6,
        description = "20s on, 40s off — gentler for newcomers"
    )

    val ENDURANCE = WorkoutPreset(
        id = "endurance",
        name = "Endurance",
        emoji = "🏃",
        workSeconds = 60,
        restSeconds = 30,
        rounds = 8,
        description = "60s on, 30s off — builds stamina"
    )

    // Custom preset — values are set by the user in the app
    val CUSTOM = WorkoutPreset(
        id = "custom",
        name = "Custom",
        emoji = "⚙️",
        workSeconds = 30,    // Default values (user can change)
        restSeconds = 15,
        rounds = 5,
        description = "Set your own work/rest/rounds"
    )

    // All presets as a list (used to show the selection screen)
    val ALL = listOf(TABATA, HIIT_30_30, AMRAP, BEGINNER, ENDURANCE, CUSTOM)
}

// ── Timer phases ─────────────────────────────────────────────
// The timer cycles through these phases
// "enum class" = a fixed set of named values (like a list of options)
enum class TimerPhase {
    IDLE,       // Not started yet
    WORK,       // Active work interval — "GO!"
    REST,       // Rest interval — "Breathe"
    COMPLETE    // All rounds done — "Nice work!"
}

// ── Timer State ──────────────────────────────────────────────
// A snapshot of the timer at any moment in time
data class TimerState(
    val phase: TimerPhase = TimerPhase.IDLE,
    val currentRound: Int = 0,
    val totalRounds: Int = 0,
    val secondsRemaining: Int = 0,
    val totalPhaseSeconds: Int = 0,      // How long this phase lasts total
    val preset: WorkoutPreset = WorkoutPresets.TABATA,
    val isRunning: Boolean = false,
    val totalElapsedSeconds: Int = 0     // For session summary
) {
    // Computed property: progress from 0.0 to 1.0 within current phase
    // 1.0 = full (start of phase), 0.0 = empty (end of phase)
    val phaseProgress: Float
        get() = if (totalPhaseSeconds > 0) {
            secondsRemaining.toFloat() / totalPhaseSeconds.toFloat()
        } else 0f
}
