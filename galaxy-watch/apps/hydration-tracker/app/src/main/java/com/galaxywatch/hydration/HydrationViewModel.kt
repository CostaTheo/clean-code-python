package com.galaxywatch.hydration

// ════════════════════════════════════════════════════════════
// HydrationViewModel.kt
// ════════════════════════════════════════════════════════════
//
// WHAT THIS FILE DOES:
// This is the "brain" of the app — the logic layer between
// the screen (what you see) and the data (what's stored).
//
// ANALOGY: If the Repository is a notebook, and MainActivity
// is the display screen, then the ViewModel is the person
// reading from the notebook and deciding what to show.
//
// KEY CONCEPTS:
// - StateFlow: a value that the UI "watches" — when it changes,
//   the screen automatically redraws. Like a live TV feed.
// - viewModelScope: a built-in place to run background tasks
//   safely — they auto-cancel if the user closes the app.
//
// ════════════════════════════════════════════════════════════

import android.app.Application
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.content.Context
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.galaxywatch.hydration.data.HydrationRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.launch

// The UI state — everything the screen needs to display
// Think of this as a "snapshot" of what the app looks like right now
data class HydrationUiState(
    val intakeMl: Int = 0,           // How much you've drunk today
    val goalMl: Int = 2000,          // Your daily goal
    val cupSizeMl: Int = 250,        // Amount added per tap
    val progressPercent: Float = 0f, // 0.0 to 1.0 (for the progress ring)
    val isGoalReached: Boolean = false,
    val showCelebration: Boolean = false,
    val lastActionWasUndo: Boolean = false
)

class HydrationViewModel(application: Application) : AndroidViewModel(application) {

    // Create the repository (our data storage)
    private val repository = HydrationRepository(application)

    // The vibrator — for haptic feedback when you log a drink
    private val vibrator: Vibrator by lazy {
        val vibratorManager = application.getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager
        vibratorManager.defaultVibrator
    }

    // The current UI state — starts with defaults, gets updated
    // _uiState is private (only this ViewModel can change it)
    // uiState is public (the screen can read it)
    private val _uiState = MutableStateFlow(HydrationUiState())
    val uiState: StateFlow<HydrationUiState> = _uiState.asStateFlow()

    // ── Initialise ──────────────────────────────────────────
    // This runs when the ViewModel is first created.
    // It starts "observing" the stored data so the UI stays in sync.
    init {
        // Combine the intake and goal into one UI state update
        // Whenever either changes, this block runs and updates the screen
        viewModelScope.launch {
            combine(
                repository.intakeMl,
                repository.goalMl,
                repository.cupSizeMl
            ) { intake, goal, cupSize ->
                // Calculate progress (capped at 100%)
                val progress = (intake.toFloat() / goal.toFloat()).coerceIn(0f, 1f)
                HydrationUiState(
                    intakeMl = intake,
                    goalMl = goal,
                    cupSizeMl = cupSize,
                    progressPercent = progress,
                    isGoalReached = intake >= goal
                )
            }.collect { newState ->
                // "collect" means: "every time there's a new value, run this"
                _uiState.value = newState
            }
        }
    }

    // ── Add a drink ─────────────────────────────────────────
    // Called when the user taps the "+ Drink" button
    fun addDrink() {
        viewModelScope.launch {
            val cupSize = _uiState.value.cupSizeMl
            val wasGoalAlreadyReached = _uiState.value.isGoalReached

            repository.addDrink(cupSize)

            // Haptic feedback — short buzz on tap
            vibrateShort()

            // Celebrate if goal just reached!
            if (!wasGoalAlreadyReached && _uiState.value.intakeMl >= _uiState.value.goalMl) {
                vibrateCelebration()
                _uiState.value = _uiState.value.copy(showCelebration = true)
            }
        }
    }

    // ── Undo last drink ─────────────────────────────────────
    fun undoLastDrink() {
        viewModelScope.launch {
            repository.undoLastDrink(_uiState.value.cupSizeMl)
            vibrateShort()
        }
    }

    // ── Reset today ─────────────────────────────────────────
    fun resetToday() {
        viewModelScope.launch {
            repository.resetToday()
        }
    }

    // ── Dismiss celebration ─────────────────────────────────
    fun dismissCelebration() {
        _uiState.value = _uiState.value.copy(showCelebration = false)
    }

    // ── Haptic Feedback ─────────────────────────────────────
    // Short buzz — acknowledges a button tap
    private fun vibrateShort() {
        vibrator.vibrate(
            VibrationEffect.createOneShot(
                80L,                              // Duration: 80 milliseconds
                VibrationEffect.DEFAULT_AMPLITUDE // Default strength
            )
        )
    }

    // Celebration pattern — three pulses for reaching the goal!
    private fun vibrateCelebration() {
        val pattern = longArrayOf(0, 100, 100, 100, 100, 200)
        val amplitudes = intArrayOf(0, 255, 0, 200, 0, 255)
        vibrator.vibrate(VibrationEffect.createWaveform(pattern, amplitudes, -1))
    }

    // ── Formatting helpers (used by the UI) ────────────────
    // Convert ml to a readable string like "750ml" or "1.2L"
    fun formatAmount(ml: Int): String {
        return if (ml >= 1000) {
            "%.1fL".format(ml / 1000f)
        } else {
            "${ml}ml"
        }
    }
}
