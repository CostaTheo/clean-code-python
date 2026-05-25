package com.galaxywatch.habits.data

// ════════════════════════════════════════════════════════════
// HabitsRepository.kt
// ════════════════════════════════════════════════════════════
//
// WHAT THIS FILE DOES:
// Saves and loads habit data using DataStore + JSON serialisation.
//
// WHY JSON?
// A list of habits is too complex for simple key-value storage.
// We serialise the whole list to a JSON string and store that.
// JSON looks like: [{"id":"h1","name":"Morning Stretch",...},...]
//
// EFFICIENCY:
// - DataStore (not Room) = simpler, less memory overhead
// - Reads/writes only on user action — no background polling
// - kotlinx.serialization is tiny (~100KB) vs Gson/Moshi
//
// ════════════════════════════════════════════════════════════

import android.content.Context
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import com.galaxywatch.habits.model.Habit
import com.galaxywatch.habits.model.defaultHabits
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import java.time.LocalDate

private val Context.dataStore by preferencesDataStore("habits_data")

// Daily reset hour: habits reset at 5:00 AM (when most people wake up)
// Change this constant to suit your schedule
const val RESET_HOUR = 5

class HabitsRepository(private val context: Context) {

    companion object {
        private val KEY_HABITS_JSON = stringPreferencesKey("habits_json")
        private val KEY_LAST_RESET_DATE = stringPreferencesKey("last_reset_date")

        // Lenient JSON: ignores unknown fields when loading old saved data
        private val json = Json { ignoreUnknownKeys = true }
    }

    // ── Load habits ──────────────────────────────────────────
    // Returns a Flow of the habit list — auto-updates UI when data changes
    val habits: Flow<List<Habit>> = context.dataStore.data.map { prefs ->
        val habitsJson = prefs[KEY_HABITS_JSON]
        val lastResetDate = prefs[KEY_LAST_RESET_DATE] ?: ""

        // Decode saved habits, or use defaults on first launch
        val loadedHabits: List<Habit> = if (habitsJson != null) {
            try {
                json.decodeFromString(habitsJson)
            } catch (e: Exception) {
                // If JSON is corrupted, fall back to defaults
                defaultHabits()
            }
        } else {
            defaultHabits()  // First launch!
        }

        // Check if we need a daily reset
        val today = LocalDate.now().toString()  // "2024-05-25"
        val currentHour = java.time.LocalTime.now().hour

        val needsReset = lastResetDate != today && currentHour >= RESET_HOUR

        if (needsReset) {
            // New day! Clear today's completions.
            // But: break streaks that were missed, and restore freezes.
            loadedHabits.map { habit ->
                val yesterday = LocalDate.now().minusDays(1).toEpochDay()
                val wasCompletedYesterday = habit.lastCompletedDateEpoch == yesterday

                when {
                    wasCompletedYesterday -> {
                        // ✅ Completed yesterday — streak is safe, just reset today
                        habit.copy(isCompletedToday = false)
                    }
                    habit.streakDays > 0 && habit.streakFreezes > 0 -> {
                        // ❄️ Missed, but has a freeze — use it!
                        habit.copy(
                            isCompletedToday = false,
                            streakFreezes = habit.streakFreezes - 1
                        )
                    }
                    else -> {
                        // ❌ Missed and no freeze — streak resets
                        habit.copy(
                            isCompletedToday = false,
                            streakDays = 0
                        )
                    }
                }
            }
        } else {
            loadedHabits
        }
    }

    // ── Save habits ──────────────────────────────────────────
    suspend fun saveHabits(habits: List<Habit>) {
        context.dataStore.edit { prefs ->
            prefs[KEY_HABITS_JSON] = json.encodeToString(habits)
            prefs[KEY_LAST_RESET_DATE] = LocalDate.now().toString()
        }
    }

    // ── Toggle a habit's completion ──────────────────────────
    suspend fun toggleHabit(habitId: String, currentHabits: List<Habit>) {
        val updatedHabits = currentHabits.map { habit ->
            if (habit.id != habitId) return@map habit  // Leave others unchanged

            val today = LocalDate.now().toEpochDay()

            if (habit.isCompletedToday) {
                // Un-complete: reverse the streak increment
                habit.copy(
                    isCompletedToday = false,
                    streakDays = maxOf(0, habit.streakDays - 1),
                    totalCompletions = maxOf(0, habit.totalCompletions - 1),
                    lastCompletedDateEpoch = habit.lastCompletedDateEpoch
                )
            } else {
                // Complete: increment streak
                habit.copy(
                    isCompletedToday = true,
                    streakDays = habit.streakDays + 1,
                    totalCompletions = habit.totalCompletions + 1,
                    lastCompletedDateEpoch = today
                )
            }
        }
        saveHabits(updatedHabits)
    }
}
