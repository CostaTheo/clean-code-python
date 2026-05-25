package com.galaxywatch.habits

// ════════════════════════════════════════════════════════════
// HabitsViewModel.kt
// ════════════════════════════════════════════════════════════
//
// WHAT THIS FILE DOES:
// Connects the data layer (Repository) to the UI (MainActivity).
// Handles user actions like tapping a habit to complete it.
//
// ════════════════════════════════════════════════════════════

import android.app.Application
import android.content.Context
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.galaxywatch.habits.data.HabitsRepository
import com.galaxywatch.habits.model.Habit
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

// UI state — everything the screen needs
data class HabitsUiState(
    val habits: List<Habit> = emptyList(),
    val completedCount: Int = 0,     // How many done today
    val totalCount: Int = 0,         // Total habits
    val completionPercent: Float = 0f,
    val allDoneToday: Boolean = false,
    val isLoading: Boolean = true
)

class HabitsViewModel(application: Application) : AndroidViewModel(application) {

    private val repository = HabitsRepository(application)

    private val vibrator: Vibrator by lazy {
        val vm = application.getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager
        vm.defaultVibrator
    }

    private val _uiState = MutableStateFlow(HabitsUiState())
    val uiState: StateFlow<HabitsUiState> = _uiState.asStateFlow()

    // Hold current habits for passing to repository operations
    private var currentHabits: List<Habit> = emptyList()

    init {
        // Observe the habits flow and update UI state
        viewModelScope.launch {
            repository.habits.collect { habits ->
                currentHabits = habits
                val completed = habits.count { it.isCompletedToday }
                _uiState.value = HabitsUiState(
                    habits = habits,
                    completedCount = completed,
                    totalCount = habits.size,
                    completionPercent = if (habits.isEmpty()) 0f
                                        else completed.toFloat() / habits.size.toFloat(),
                    allDoneToday = habits.isNotEmpty() && completed == habits.size,
                    isLoading = false
                )
            }
        }
    }

    // ── Toggle habit completion ──────────────────────────────
    fun toggleHabit(habitId: String) {
        viewModelScope.launch {
            val habit = currentHabits.find { it.id == habitId } ?: return@launch

            repository.toggleHabit(habitId, currentHabits)

            // Different buzz for complete vs un-complete
            if (!habit.isCompletedToday) {
                // Completing: satisfying double-buzz
                vibrateComplete()
            } else {
                // Un-completing: short single buzz
                vibrateShort()
            }
        }
    }

    // Haptic: short buzz (un-complete / generic)
    private fun vibrateShort() {
        vibrator.vibrate(VibrationEffect.createOneShot(60L, VibrationEffect.DEFAULT_AMPLITUDE))
    }

    // Haptic: satisfying double-pulse for completing a habit
    private fun vibrateComplete() {
        val pattern = longArrayOf(0, 70, 60, 120)
        val amplitudes = intArrayOf(0, 180, 0, 255)
        vibrator.vibrate(VibrationEffect.createWaveform(pattern, amplitudes, -1))
    }
}
