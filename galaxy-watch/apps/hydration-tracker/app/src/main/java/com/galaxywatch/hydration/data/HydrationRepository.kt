package com.galaxywatch.hydration.data

// ════════════════════════════════════════════════════════════
// HydrationRepository.kt
// ════════════════════════════════════════════════════════════
//
// WHAT THIS FILE DOES:
// This is the "memory" of the app. It saves and loads your
// hydration data using Android's DataStore — a reliable
// key-value storage that persists even when the app closes.
//
// ANALOGY: Think of this as a notebook where the app writes:
//   "Today's intake: 750ml"
//   "Last updated: 2024-05-25"
// ...and can read it back whenever needed.
//
// ════════════════════════════════════════════════════════════

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.intPreferencesKey
import androidx.datastore.preferences.core.longPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import java.time.LocalDate
import java.time.ZoneId

// Creates the DataStore — like opening the notebook
// This line creates a "dataStore" property on Context
private val Context.dataStore: DataStore<Preferences> by preferencesDataStore(
    name = "hydration_data"  // The "filename" for our storage
)

class HydrationRepository(private val context: Context) {

    // ── Storage Keys ────────────────────────────────────────
    // These are like labels on notebook entries
    companion object {
        private val KEY_INTAKE_ML = intPreferencesKey("intake_ml")      // Today's intake
        private val KEY_GOAL_ML = intPreferencesKey("goal_ml")          // Daily goal
        private val KEY_LAST_DATE = longPreferencesKey("last_date")     // When last saved
        private val KEY_CUP_SIZE = intPreferencesKey("cup_size_ml")     // Per-drink size

        // Default values
        const val DEFAULT_GOAL_ML = 2000
        const val DEFAULT_CUP_SIZE_ML = 250
    }

    // ── Read today's intake ─────────────────────────────────
    // This is a "Flow" — it automatically delivers new values whenever
    // the data changes. Think of it as a live-updating display.
    val intakeMl: Flow<Int> = context.dataStore.data.map { preferences ->
        val savedDate = preferences[KEY_LAST_DATE] ?: 0L
        val today = LocalDate.now().toEpochDay()

        // If the saved date is from yesterday or earlier → reset to 0
        // This is how the midnight reset works!
        if (savedDate < today) {
            0  // New day — start fresh
        } else {
            preferences[KEY_INTAKE_ML] ?: 0
        }
    }

    // Read the daily goal (defaults to 2000ml)
    val goalMl: Flow<Int> = context.dataStore.data.map { preferences ->
        preferences[KEY_GOAL_ML] ?: DEFAULT_GOAL_ML
    }

    // Read the per-cup size (defaults to 250ml)
    val cupSizeMl: Flow<Int> = context.dataStore.data.map { preferences ->
        preferences[KEY_CUP_SIZE] ?: DEFAULT_CUP_SIZE_ML
    }

    // ── Add a drink ─────────────────────────────────────────
    // Called every time you tap the "Add Drink" button
    // "suspend" means this runs in the background without freezing the UI
    suspend fun addDrink(amountMl: Int) {
        context.dataStore.edit { preferences ->
            val today = LocalDate.now().toEpochDay()
            val savedDate = preferences[KEY_LAST_DATE] ?: 0L

            // Start fresh if it's a new day
            val currentIntake = if (savedDate < today) 0 else (preferences[KEY_INTAKE_ML] ?: 0)

            // Save the new total and today's date
            preferences[KEY_INTAKE_ML] = currentIntake + amountMl
            preferences[KEY_LAST_DATE] = today
        }
    }

    // ── Undo last drink ─────────────────────────────────────
    // In case you tapped by accident!
    suspend fun undoLastDrink(amountMl: Int) {
        context.dataStore.edit { preferences ->
            val current = preferences[KEY_INTAKE_ML] ?: 0
            // Don't go below 0
            preferences[KEY_INTAKE_ML] = maxOf(0, current - amountMl)
        }
    }

    // ── Reset today's count ─────────────────────────────────
    suspend fun resetToday() {
        context.dataStore.edit { preferences ->
            preferences[KEY_INTAKE_ML] = 0
            preferences[KEY_LAST_DATE] = LocalDate.now().toEpochDay()
        }
    }

    // ── Update daily goal ───────────────────────────────────
    suspend fun setGoal(goalMl: Int) {
        context.dataStore.edit { preferences ->
            preferences[KEY_GOAL_ML] = goalMl
        }
    }

    // ── Update cup size ─────────────────────────────────────
    suspend fun setCupSize(sizeMl: Int) {
        context.dataStore.edit { preferences ->
            preferences[KEY_CUP_SIZE] = sizeMl
        }
    }
}
