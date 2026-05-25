package com.galaxywatch.timer

// ════════════════════════════════════════════════════════════
// MainActivity.kt — Interval Timer
// ════════════════════════════════════════════════════════════
//
// TWO screens:
//   1. PresetPickerScreen — choose a workout preset
//   2. ActiveTimerScreen  — countdown with phase indicator
//
// Navigation between them is handled by a simple boolean flag
// (no need for complex navigation library for two screens).
// ════════════════════════════════════════════════════════════

import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.wear.compose.material.*
import com.galaxywatch.timer.model.TimerPhase
import com.galaxywatch.timer.model.WorkoutPreset
import com.galaxywatch.timer.model.WorkoutPresets

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Keep screen on while in this app (important for workout!)
        // FLAG_KEEP_SCREEN_ON is cleared automatically when app is backgrounded
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)

        setContent {
            IntervalTimerApp()
        }
    }
}

@Composable
fun IntervalTimerApp(vm: TimerViewModel = viewModel()) {
    val timerState by vm.timerState.collectAsState()

    // Simple nav: show timer screen when running, picker otherwise
    when {
        timerState.phase == TimerPhase.COMPLETE ->
            WorkoutCompleteScreen(
                timerState = timerState,
                onDone = { vm.stopTimer() }
            )

        timerState.phase != TimerPhase.IDLE ->
            ActiveTimerScreen(
                timerState = timerState,
                onPause = { vm.pauseTimer() },
                onResume = { vm.resumeTimer() },
                onSkip = { vm.skipPhase() },
                onStop = { vm.stopTimer() }
            )

        else ->
            PresetPickerScreen(
                onStart = { preset -> vm.startTimer(preset) }
            )
    }
}

// ════════════════════════════════════════════════════════════
// PresetPickerScreen — choose your workout
// ════════════════════════════════════════════════════════════
@Composable
fun PresetPickerScreen(onStart: (WorkoutPreset) -> Unit) {
    ScalingLazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF0D0D0D)),
        horizontalAlignment = Alignment.CenterHorizontally,
        contentPadding = PaddingValues(top = 36.dp, bottom = 36.dp)
    ) {
        item {
            Text(
                text = "⏱️ Interval Timer",
                fontSize = 16.sp,
                fontWeight = FontWeight.Bold,
                color = Color.White,
                textAlign = TextAlign.Center
            )
            Spacer(modifier = Modifier.height(4.dp))
            Text(
                text = "Choose workout",
                fontSize = 13.sp,
                color = Color(0xFF888888),
                textAlign = TextAlign.Center
            )
            Spacer(modifier = Modifier.height(8.dp))
        }

        // One chip per preset
        items(WorkoutPresets.ALL.size) { index ->
            val preset = WorkoutPresets.ALL[index]
            Chip(
                onClick = { onStart(preset) },
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 10.dp, vertical = 3.dp),
                colors = ChipDefaults.chipColors(
                    backgroundColor = Color(0xFF1E1E2E)
                ),
                label = {
                    Column {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(preset.emoji, fontSize = 18.sp)
                            Spacer(Modifier.width(8.dp))
                            Text(
                                preset.name,
                                fontWeight = FontWeight.Bold,
                                color = Color.White,
                                fontSize = 15.sp
                            )
                        }
                        Text(
                            "${preset.workSeconds}s on · ${preset.restSeconds}s off · ${preset.rounds} rounds",
                            fontSize = 11.sp,
                            color = Color(0xFF888888)
                        )
                    }
                }
            )
        }
    }
}

// ════════════════════════════════════════════════════════════
// ActiveTimerScreen — the main countdown display
// ════════════════════════════════════════════════════════════
@Composable
fun ActiveTimerScreen(
    timerState: com.galaxywatch.timer.model.TimerState,
    onPause: () -> Unit,
    onResume: () -> Unit,
    onSkip: () -> Unit,
    onStop: () -> Unit
) {
    // Animate the progress ring smoothly
    val animatedProgress by animateFloatAsState(
        targetValue = timerState.phaseProgress,
        animationSpec = tween(800),
        label = "timer_progress"
    )

    // Ring colour: red = WORK, blue = REST
    val phaseColour by animateColorAsState(
        targetValue = when (timerState.phase) {
            TimerPhase.WORK -> Color(0xFFFF6B6B)    // Coral red
            TimerPhase.REST -> Color(0xFF4FC3F7)    // Sky blue
            else -> Color(0xFF888888)
        },
        animationSpec = tween(500),
        label = "phase_colour"
    )

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF0D0D0D)),
        contentAlignment = Alignment.Center
    ) {
        // Progress ring
        CircularProgressIndicator(
            progress = animatedProgress,
            modifier = Modifier
                .fillMaxSize()
                .padding(8.dp),
            strokeWidth = 10.dp,
            indicatorColor = phaseColour,
            trackColor = Color(0xFF2D2D2D),
            strokeCap = StrokeCap.Round
        )

        // Content inside the ring
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            // Phase label
            Text(
                text = when (timerState.phase) {
                    TimerPhase.WORK -> "WORK!"
                    TimerPhase.REST -> "Rest"
                    else -> ""
                },
                fontSize = 18.sp,
                fontWeight = FontWeight.Bold,
                color = phaseColour
            )

            // Big countdown number
            Text(
                text = formatSeconds(timerState.secondsRemaining),
                fontSize = 52.sp,
                fontWeight = FontWeight.Bold,
                color = Color.White,
                lineHeight = 56.sp
            )

            // Round indicator
            Text(
                text = "Round ${timerState.currentRound} / ${timerState.totalRounds}",
                fontSize = 13.sp,
                color = Color(0xFF888888)
            )

            Spacer(modifier = Modifier.height(10.dp))

            // Control buttons row
            Row(
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                // Pause / Resume button
                CompactChip(
                    onClick = { if (timerState.isRunning) onPause() else onResume() },
                    colors = ChipDefaults.chipColors(
                        backgroundColor = Color(0xFF333333)
                    ),
                    label = {
                        Text(
                            if (timerState.isRunning) "⏸" else "▶",
                            color = Color.White,
                            fontSize = 16.sp,
                            textAlign = TextAlign.Center,
                            modifier = Modifier.fillMaxWidth()
                        )
                    }
                )

                // Skip button
                CompactChip(
                    onClick = onSkip,
                    colors = ChipDefaults.chipColors(
                        backgroundColor = Color(0xFF333333)
                    ),
                    label = {
                        Text(
                            "⏭",
                            color = Color(0xFFAAAAAA),
                            fontSize = 16.sp,
                            textAlign = TextAlign.Center,
                            modifier = Modifier.fillMaxWidth()
                        )
                    }
                )

                // Stop button
                CompactChip(
                    onClick = onStop,
                    colors = ChipDefaults.chipColors(
                        backgroundColor = Color(0xFF3D1515)
                    ),
                    label = {
                        Text(
                            "⏹",
                            color = Color(0xFFFF6B6B),
                            fontSize = 16.sp,
                            textAlign = TextAlign.Center,
                            modifier = Modifier.fillMaxWidth()
                        )
                    }
                )
            }
        }
    }
}

// ════════════════════════════════════════════════════════════
// WorkoutCompleteScreen — shown when all rounds are done
// ════════════════════════════════════════════════════════════
@Composable
fun WorkoutCompleteScreen(
    timerState: com.galaxywatch.timer.model.TimerState,
    onDone: () -> Unit
) {
    val totalMin = timerState.totalElapsedSeconds / 60
    val totalSec = timerState.totalElapsedSeconds % 60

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
            Text("🏁", fontSize = 42.sp)
            Spacer(Modifier.height(6.dp))
            Text("Done!", fontSize = 24.sp, fontWeight = FontWeight.Bold, color = Color(0xFF32D74B))
            Spacer(Modifier.height(4.dp))
            Text(
                "${timerState.totalRounds} rounds complete",
                fontSize = 14.sp, color = Color(0xFF888888)
            )
            Text(
                "Total: ${totalMin}m ${totalSec}s",
                fontSize = 14.sp, color = Color(0xFF888888)
            )
            Spacer(Modifier.height(14.dp))
            Chip(
                onClick = onDone,
                colors = ChipDefaults.chipColors(backgroundColor = Color(0xFF1A3A1A)),
                label = {
                    Text("Back", color = Color.White, textAlign = TextAlign.Center,
                         modifier = Modifier.fillMaxWidth())
                }
            )
        }
    }
}

// Format 73 seconds as "1:13", 45 as "0:45"
fun formatSeconds(totalSeconds: Int): String {
    val m = totalSeconds / 60
    val s = totalSeconds % 60
    return "%d:%02d".format(m, s)
}
