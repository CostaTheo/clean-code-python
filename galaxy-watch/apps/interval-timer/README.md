# ⏱️ Interval Timer — Wear OS App

**What it does**: Your wrist-based HIIT and workout interval timer.  
Set work/rest intervals, start your workout, and feel the buzz when it's time to switch.

---

## Features

- ⚡ Quick-start presets: Tabata, HIIT 30/30, AMRAP
- 🔢 Custom intervals: set work time, rest time, and rounds
- 📳 Distinct vibration patterns for "work!" vs "rest!" vs "done!"
- 📊 Visual countdown ring — fills as the interval progresses
- 🔊 Round announcements shown on screen
- ⏸️ Pause, resume, and skip any interval
- 🏁 Session summary at the end (total time, rounds completed)
- ⌚ Screen stays on during active workout (prevents dimming)

---

## Presets

| Name | Work | Rest | Rounds | Good for |
|------|------|------|--------|----------|
| Tabata | 20s | 10s | 8 | Max intensity bursts |
| HIIT 30/30 | 30s | 30s | 10 | Cardio intervals |
| Pyramid | 30s→60s→90s | 15s | Custom | Escalating effort |
| AMRAP | 40s | 20s | 6 | Strength circuits |
| Custom | ??? | ??? | ??? | Your choice! |

---

## How to Build & Install

1. Open Android Studio → **File → Open** → this folder
2. Wait for Gradle sync (1–2 min)
3. Select your watch → click **▶ Run**

---

## Project Structure

```
interval-timer/
├── build.gradle.kts
├── settings.gradle.kts
└── app/src/main/
    ├── AndroidManifest.xml
    └── java/com/galaxywatch/timer/
        ├── MainActivity.kt          ← Timer screen UI
        ├── TimerViewModel.kt        ← Timer logic & state machine
        └── model/
            └── WorkoutPreset.kt     ← Preset definitions
```

---

## How the Code Works (Plain English)

### The Timer State Machine
The timer can be in one of these states:
```
IDLE → WORK → REST → WORK → REST → ... → COMPLETE
         ↑__________________|
         (repeats for each round)
```

Think of it like a traffic light:
- 🟢 **WORK** = "Go! Push hard!"
- 🔴 **REST** = "Stop, recover"
- ⬛ **IDLE** = "Ready to start"
- 🏁 **COMPLETE** = "All done!"

### `TimerViewModel.kt`
The brain. It:
- Counts down using a `CountDownTimer`
- Switches between WORK/REST phases
- Sends vibrations at the right times
- Keeps score of rounds completed

### `MainActivity.kt`
The screen. It shows:
- A big countdown number
- A progress ring (fills as time runs out)
- Phase label ("WORK!" in red / "REST" in blue)
- Buttons: Start / Pause / Skip / Stop

---

## Customising

### Change Tabata timing
In `WorkoutPreset.kt`:
```kotlin
TABATA(workSeconds = 20, restSeconds = 10, rounds = 8)
```
Change the numbers, save, re-run.

### Add a new preset
In `WorkoutPreset.kt`, add a new entry:
```kotlin
data class WorkoutPreset(
    val name: String,
    val workSeconds: Int,
    val restSeconds: Int,
    val rounds: Int
)

// Add this:
val MY_WORKOUT = WorkoutPreset("My Workout", workSeconds = 45, restSeconds = 15, rounds = 6)
```

### Change vibration patterns
In `TimerViewModel.kt`, look for `vibrateWork()` and `vibrateRest()`.
Change the millisecond values to adjust the buzz pattern.
