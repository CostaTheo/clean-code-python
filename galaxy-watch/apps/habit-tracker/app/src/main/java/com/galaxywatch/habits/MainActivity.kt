package com.galaxywatch.habits

// ════════════════════════════════════════════════════════════
// MainActivity.kt — Habit Tracker
// ════════════════════════════════════════════════════════════
//
// TWO SCREENS:
//   1. HabitListScreen  — scrollable list of habits with streaks
//   2. AllDoneScreen    — celebratory screen when all habits done
//
// The habit list uses Wear OS's ScalingLazyColumn — items near
// the edge of the round screen shrink slightly, which looks great.
//
// ════════════════════════════════════════════════════════════

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.wear.compose.material.*
import com.galaxywatch.habits.model.Habit

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { HabitTrackerApp() }
    }
}

@Composable
fun HabitTrackerApp(vm: HabitsViewModel = viewModel()) {
    val uiState by vm.uiState.collectAsState()

    if (uiState.allDoneToday) {
        AllDoneScreen(completedCount = uiState.totalCount)
    } else {
        HabitListScreen(
            uiState = uiState,
            onToggleHabit = { habitId -> vm.toggleHabit(habitId) }
        )
    }
}

// ════════════════════════════════════════════════════════════
// HabitListScreen — the main scrollable list
// ════════════════════════════════════════════════════════════
@Composable
fun HabitListScreen(
    uiState: HabitsUiState,
    onToggleHabit: (String) -> Unit
) {
    ScalingLazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF0D0D0D)),
        horizontalAlignment = Alignment.CenterHorizontally,
        contentPadding = PaddingValues(top = 32.dp, bottom = 32.dp)
    ) {

        // ── Header: progress summary ─────────────────────
        item {
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                modifier = Modifier.padding(bottom = 6.dp)
            ) {
                Text(
                    text = "Today's Habits",
                    fontSize = 15.sp,
                    fontWeight = FontWeight.Bold,
                    color = Color.White
                )
                Text(
                    text = "${uiState.completedCount} / ${uiState.totalCount} done",
                    fontSize = 13.sp,
                    color = if (uiState.completedCount == uiState.totalCount)
                        Color(0xFF32D74B) else Color(0xFF888888)
                )

                // Mini progress bar
                Spacer(modifier = Modifier.height(6.dp))
                LinearProgressIndicator(
                    progress = uiState.completionPercent,
                    modifier = Modifier
                        .width(180.dp)
                        .height(4.dp),
                    indicatorColor = Color(0xFF4FC3F7),
                    trackColor = Color(0xFF2D2D2D)
                )
            }
        }

        // ── Habit items ──────────────────────────────────
        items(uiState.habits.size) { index ->
            HabitItem(
                habit = uiState.habits[index],
                onToggle = { onToggleHabit(uiState.habits[index].id) }
            )
        }
    }
}

// ════════════════════════════════════════════════════════════
// HabitItem — a single habit row
// ════════════════════════════════════════════════════════════
@Composable
fun HabitItem(
    habit: Habit,
    onToggle: () -> Unit
) {
    // Background colour: slightly blue-tinted when completed
    val bgColour by animateColorAsState(
        targetValue = if (habit.isCompletedToday) Color(0xFF0D2137) else Color(0xFF1E1E2E),
        animationSpec = tween(300),
        label = "habit_bg"
    )

    // Text colour: dimmed when completed (shows it's "done")
    val textColour = if (habit.isCompletedToday) Color(0xFF666666) else Color.White

    Chip(
        onClick = onToggle,
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 8.dp, vertical = 3.dp),
        colors = ChipDefaults.chipColors(backgroundColor = bgColour),
        label = {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween,
                modifier = Modifier.fillMaxWidth()
            ) {
                // Left: emoji + name + streak
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    modifier = Modifier.weight(1f)
                ) {
                    // Habit emoji
                    Text(
                        text = habit.emoji,
                        fontSize = 20.sp,
                        modifier = Modifier.padding(end = 8.dp)
                    )
                    Column {
                        // Habit name (strikethrough when done)
                        Text(
                            text = habit.name,
                            fontSize = 14.sp,
                            fontWeight = FontWeight.Medium,
                            color = textColour,
                            textDecoration = if (habit.isCompletedToday)
                                TextDecoration.LineThrough else TextDecoration.None,
                            maxLines = 1
                        )
                        // Streak display
                        if (habit.streakDays > 0) {
                            Text(
                                text = "${habit.streakEmoji} ${habit.streakDays}d streak",
                                fontSize = 11.sp,
                                color = if (habit.isCompletedToday) Color(0xFF444466)
                                        else Color(0xFF888888)
                            )
                        }
                    }
                }

                // Right: checkmark or empty box
                Text(
                    text = if (habit.isCompletedToday) "✅" else "⬜",
                    fontSize = 20.sp,
                    modifier = Modifier.padding(start = 4.dp)
                )
            }
        }
    )
}

// ════════════════════════════════════════════════════════════
// AllDoneScreen — shown when every habit is checked off
// ════════════════════════════════════════════════════════════
@Composable
fun AllDoneScreen(completedCount: Int) {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF001A00)),
        contentAlignment = Alignment.Center
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            modifier = Modifier.padding(20.dp)
        ) {
            Text("🌟", fontSize = 48.sp)
            Spacer(Modifier.height(8.dp))
            Text(
                "All ${completedCount} habits done!",
                fontSize = 18.sp,
                fontWeight = FontWeight.Bold,
                color = Color(0xFF32D74B),
                textAlign = TextAlign.Center
            )
            Spacer(Modifier.height(4.dp))
            Text(
                "You're on a roll. \nKeep it up tomorrow!",
                fontSize = 13.sp,
                color = Color(0xFF888888),
                textAlign = TextAlign.Center
            )
        }
    }
}
