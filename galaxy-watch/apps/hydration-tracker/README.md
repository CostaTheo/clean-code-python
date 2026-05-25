# 💧 Hydration Tracker — Wear OS App

**What it does**: Tracks your daily water intake directly from your wrist.  
Tap a button, log a drink, see your progress. Simple!

---

## Features

- 🥤 One-tap logging (250ml / 1 cup per tap, customisable)
- 📊 Daily progress ring (fill it up to your goal!)
- 🔔 Hourly reminders via vibration
- 📅 Resets automatically at midnight
- ⚡ Complication for your watch face (shows % of goal)
- 📱 Works standalone — no phone needed

---

## How to Build & Install

### Prerequisites
- Android Studio installed (see `SETUP_GUIDE.md`)
- Watch connected via ADB/Wi-Fi (see `SETUP_GUIDE.md`)

### Steps
1. Open Android Studio → **File → Open** → navigate to this folder
2. Wait for Gradle sync (1–2 min, bottom status bar)
3. Select your watch from the device dropdown
4. Click the green **▶ Run** button
5. App installs on your watch!

---

## Project Structure

```
hydration-tracker/
├── build.gradle.kts        ← Project dependencies & build config
├── settings.gradle.kts     ← Project name
└── app/
    ├── build.gradle.kts    ← App-specific config
    └── src/main/
        ├── AndroidManifest.xml
        ├── java/com/galaxywatch/hydration/
        │   ├── MainActivity.kt         ← Main screen
        │   ├── HydrationViewModel.kt   ← App logic & state
        │   ├── data/
        │   │   └── HydrationRepository.kt  ← Data storage
        │   └── ui/theme/
        │       └── Theme.kt            ← Colours & styling
        └── res/values/
            └── strings.xml             ← Text labels
```

---

## How the Code Works (Plain English)

### `MainActivity.kt`
This is the **screen you see on your watch**. It uses Jetpack Compose — a modern way to describe what the screen looks like using Kotlin code.

Think of it as saying:
> "Show a blue circle. Inside, show the current ml count. Below, show a big '+ Drink' button."

### `HydrationViewModel.kt`
This is the **brain** of the app. It keeps track of:
- How much you've drunk today
- Your daily goal (default: 2,000ml)
- Whether it's time to show a reminder

When you tap "Add Drink", the ViewModel adds 250ml and saves it.

### `HydrationRepository.kt`
This is **storage**. It uses Android's DataStore (like a tiny database) to remember your intake even if you close the app or restart the watch.

It also handles the midnight reset — checking if it's a new day and clearing yesterday's data.

---

## Customising the App

### Change cup size (default: 250ml)
In `HydrationViewModel.kt`, find:
```kotlin
val CUP_SIZE_ML = 250
```
Change `250` to whatever you prefer (e.g., `300` for a larger cup).

### Change daily goal (default: 2000ml)
In `HydrationViewModel.kt`, find:
```kotlin
val DAILY_GOAL_ML = 2000
```

### Change reminder frequency (default: every 60 min)
In `MainActivity.kt`, find:
```kotlin
val REMINDER_INTERVAL_MINUTES = 60
```

### Change the colours
In `ui/theme/Theme.kt`, you'll see the colour definitions — change the hex codes to whatever you like!

---

## Using the Complication on Your Watch Face

After installing the app:
1. Long-press your watch face → **Customise**
2. Tap any complication slot
3. Find **Hydration Tracker** in the list
4. Select it — it now shows your hydration % on your watch face!

---

*The app uses ~8MB of storage and minimal battery — it only wakes up when you tap it or when reminders fire.*
