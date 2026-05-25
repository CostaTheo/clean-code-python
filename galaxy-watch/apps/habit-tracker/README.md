# ✅ Habit Tracker — Wear OS App

**What it does**: A wrist-based micro-habit tracker with streak counting.  
See your habits. Tick them off with a tap. Protect your streaks.

---

## What makes this unique

Most habit trackers are phone apps you forget to open. This one **lives on your wrist**:
- Swipe through your habits in a round, Wear OS-native list
- One-tap check-off with a satisfying buzz
- Your **streak counter** is right there — hard to ignore
- **Streak freeze** mechanic: earn one free skip per week per habit
- **Completion ring** on the watch face complication (optional)

---

## Features

- 📋 Up to 8 daily habits (ideal for watch screen)
- 🔥 Streak tracking per habit (days in a row completed)
- ❄️ One streak freeze available per week per habit
- 📊 Daily completion percentage
- 🌅 Resets each morning at your chosen time
- 📳 Haptic feedback on check-off
- ⌚ Watch face complication: "X/8 habits done today"

---

## Built-in habit templates (customisable)

You start with these — edit them in the settings screen or in the code:

| # | Habit | Icon |
|---|-------|------|
| 1 | Morning stretch | 🧘 |
| 2 | 8 glasses of water | 💧 |
| 3 | 10 min walk | 🚶 |
| 4 | Read 10 pages | 📖 |
| 5 | No social media before 9am | 🚫 |
| 6 | Vitamins / supplements | 💊 |

---

## How to Build & Install

1. Open Android Studio → **File → Open** → this folder
2. Gradle sync (1–2 min)
3. Select your watch → click **▶ Run**

---

## Project Structure

```
habit-tracker/
├── build.gradle.kts
├── settings.gradle.kts
└── app/src/main/
    └── java/com/galaxywatch/habits/
        ├── MainActivity.kt              ← Main habits list screen
        ├── HabitsViewModel.kt           ← Logic: streaks, resets, completions
        ├── model/
        │   └── Habit.kt                ← Habit data model
        └── data/
            └── HabitsRepository.kt     ← JSON persistence (DataStore)
```

---

## How the Code Works (Plain English)

### `Habit.kt`
A simple data structure: "A habit has a name, emoji, streak count, and today's status."

### `HabitsRepository.kt`
Saves all habit data as JSON in DataStore. Checks on each load if it's a new day — if so, clears today's completions (but keeps streaks).

### `HabitsViewModel.kt`
The logic layer. Handles:
- Toggling a habit (complete/incomplete)
- Streak increment/reset when day resets
- Applying/consuming streak freezes
- Calculating daily completion %

### `MainActivity.kt`
The watch screen. Shows a scrollable list of habits — each one shows:
- Name and emoji
- Streak count with fire emoji 🔥
- ✅ checkbox (tap to complete)

---

## Customising Your Habits

In `HabitsViewModel.kt`, find the `defaultHabits` list and edit the entries:

```kotlin
Habit(
    id = "1",
    name = "Morning Stretch",  // ← Change the name
    emoji = "🧘",               // ← Change the emoji
)
```

### Add a new habit
Copy one of the existing entries and give it a new `id`. Max 8 habits recommended for watch readability.

### Change daily reset time
In `HabitsRepository.kt`:
```kotlin
val RESET_HOUR = 5  // Resets at 5:00 AM (change to whatever you like)
```

---

## Streak Rules

| Situation | What happens |
|-----------|-------------|
| Complete habit today | Streak + 1 |
| Miss a day | Streak resets to 0 |
| Miss a day (have a freeze) | Streak preserved, freeze consumed |
| Complete again next day | Streak continues from where it was |
| 7-day streak | 🔥 icon becomes 🔥🔥 |
| 30-day streak | 🔥 icon becomes ⭐ |
