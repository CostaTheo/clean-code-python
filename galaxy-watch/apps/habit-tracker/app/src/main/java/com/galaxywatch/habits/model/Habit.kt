package com.galaxywatch.habits.model

// ════════════════════════════════════════════════════════════
// Habit.kt
// ════════════════════════════════════════════════════════════
//
// WHAT THIS FILE DOES:
// Defines what a "Habit" is — its data, and helper functions.
//
// This is a pure data file — no Android/UI code here.
// Keeping data models separate makes the code easier to understand.
//
// ════════════════════════════════════════════════════════════

import kotlinx.serialization.Serializable

// @Serializable means this class can be saved to/from JSON
// (required for DataStore persistence)
@Serializable
data class Habit(
    val id: String,               // Unique identifier (never changes)
    val name: String,             // Display name (e.g., "Morning Stretch")
    val emoji: String,            // Visual icon (e.g., "🧘")
    val isCompletedToday: Boolean = false,    // Did you do it today?
    val streakDays: Int = 0,                  // Days in a row completed
    val streakFreezes: Int = 1,               // Available freeze tokens (max 1 per week)
    val lastCompletedDateEpoch: Long = 0L,    // For streak calculation (epoch day)
    val totalCompletions: Int = 0             // All-time completion count
) {
    // ── Computed properties ──────────────────────────────────

    // Which emoji to show next to the streak number
    // Changes as the streak grows — visual reward for consistency!
    val streakEmoji: String get() = when {
        streakDays >= 30 -> "⭐"   // Month-long streak: gold star
        streakDays >= 14 -> "🔥🔥" // Two weeks: double fire
        streakDays >= 7  -> "🔥"   // One week: fire
        streakDays >= 3  -> "✨"   // 3 days: sparkle
        streakDays > 0   -> "▸"   // Active: small arrow
        else             -> ""     // No streak: nothing
    }

    // Short description for accessibility / screen readers
    val statusDescription: String get() = when {
        isCompletedToday -> "Completed — $streakDays day streak"
        streakFreezes > 0 -> "Not done — streak freeze available"
        else -> "Not done — $streakDays day streak at risk"
    }
}

// ── Default habits ────────────────────────────────────────
// These are shown on first launch. Users can customise them later.
// Keep this list short — max 8 for watch readability.
fun defaultHabits(): List<Habit> = listOf(
    Habit(id = "h1", name = "Morning Stretch",      emoji = "🧘"),
    Habit(id = "h2", name = "Drink 8 glasses",      emoji = "💧"),
    Habit(id = "h3", name = "10 min walk",           emoji = "🚶"),
    Habit(id = "h4", name = "Read 10 pages",         emoji = "📖"),
    Habit(id = "h5", name = "No phone before 9am",  emoji = "🚫"),
    Habit(id = "h6", name = "Take vitamins",         emoji = "💊")
)
