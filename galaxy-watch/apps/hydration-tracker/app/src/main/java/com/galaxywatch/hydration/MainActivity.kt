package com.galaxywatch.hydration

// ════════════════════════════════════════════════════════════
// MainActivity.kt
// ════════════════════════════════════════════════════════════
//
// WHAT THIS FILE DOES:
// This is the MAIN SCREEN — everything you see on your watch.
// It uses Jetpack Compose for Wear OS, which lets us describe
// the UI using Kotlin code (no XML layouts needed!).
//
// ANALOGY: Think of Compose as describing a meal:
//   "A plate. On it: a big bowl at the top, text in the middle,
//    and a button at the bottom."
// You describe what you want, and Android draws it.
//
// COMPOSE BASICS:
// @Composable = a function that draws something on screen
// remember { } = remembers a value across redraws
// collectAsState() = watches for data changes and redraws automatically
//
// ════════════════════════════════════════════════════════════

import android.os.Bundle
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
import com.galaxywatch.hydration.ui.theme.HydrationTheme

// ── The Activity ────────────────────────────────────────────
// An Activity is Android's word for "a screen you can interact with"
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // setContent says: "here's what the screen should show"
        setContent {
            HydrationTheme {
                HydrationApp()
            }
        }
    }
}

// ════════════════════════════════════════════════════════════
// HydrationApp — the root composable
// This is the top-level function that sets up the whole screen
// ════════════════════════════════════════════════════════════
@Composable
fun HydrationApp(
    viewModel: HydrationViewModel = viewModel()  // Gets or creates the ViewModel
) {
    // collectAsState() makes the UI redraw whenever the data changes
    // It's like subscribing to a news feed — you get updates automatically
    val uiState by viewModel.uiState.collectAsState()

    // Show celebration overlay if goal just reached
    if (uiState.showCelebration) {
        GoalReachedScreen(onDismiss = { viewModel.dismissCelebration() })
    } else {
        MainHydrationScreen(
            uiState = uiState,
            onAddDrink = { viewModel.addDrink() },
            onUndo = { viewModel.undoLastDrink() },
            formatAmount = { viewModel.formatAmount(it) }
        )
    }
}

// ════════════════════════════════════════════════════════════
// MainHydrationScreen — the main screen layout
// ════════════════════════════════════════════════════════════
@Composable
fun MainHydrationScreen(
    uiState: HydrationUiState,
    onAddDrink: () -> Unit,
    onUndo: () -> Unit,
    formatAmount: (Int) -> String
) {
    // Smooth animation for the progress ring
    // When intakeMl changes, the ring fills up smoothly over 500ms
    val animatedProgress by animateFloatAsState(
        targetValue = uiState.progressPercent,
        animationSpec = tween(durationMillis = 500),
        label = "progress_animation"
    )

    // Colour changes from blue → green when goal is reached
    val progressColour by animateColorAsState(
        targetValue = if (uiState.isGoalReached) Color(0xFF32D74B) else Color(0xFF4FC3F7),
        animationSpec = tween(durationMillis = 800),
        label = "colour_animation"
    )

    // ScalingLazyColumn = Wear OS's scrollable list that looks great on round screens
    // Items near the edge are slightly smaller, which looks natural
    ScalingLazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF0D0D0D)),  // Dark background
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(8.dp),
        contentPadding = PaddingValues(top = 40.dp, bottom = 40.dp)
    ) {

        // ── Item 1: Progress ring + amount ──────────────────
        item {
            Box(
                contentAlignment = Alignment.Center,
                modifier = Modifier.size(130.dp)
            ) {
                // The circular progress ring
                CircularProgressIndicator(
                    progress = animatedProgress,
                    modifier = Modifier.fillMaxSize(),
                    strokeWidth = 10.dp,
                    indicatorColor = progressColour,
                    trackColor = Color(0xFF2D2D4E),
                    strokeCap = StrokeCap.Round
                )

                // Text inside the ring — shows current intake
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    // The 💧 droplet emoji
                    Text(
                        text = "💧",
                        fontSize = 28.sp
                    )
                    // Current intake (e.g., "750ml" or "1.5L")
                    Text(
                        text = formatAmount(uiState.intakeMl),
                        fontSize = 20.sp,
                        fontWeight = FontWeight.Bold,
                        color = Color.White
                    )
                    // "of 2L" goal indicator
                    Text(
                        text = "of ${formatAmount(uiState.goalMl)}",
                        fontSize = 12.sp,
                        color = Color(0xFF888888)
                    )
                }
            }
        }

        // ── Item 2: Percentage text ──────────────────────────
        item {
            Text(
                text = "${(uiState.progressPercent * 100).toInt()}% of daily goal",
                fontSize = 14.sp,
                color = if (uiState.isGoalReached) Color(0xFF32D74B) else Color(0xFF888888),
                textAlign = TextAlign.Center
            )
        }

        // ── Item 3: Add Drink button ─────────────────────────
        item {
            // Chip = a large, tappable button (Wear OS style)
            Chip(
                onClick = onAddDrink,
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp),
                colors = ChipDefaults.chipColors(
                    backgroundColor = Color(0xFF1565C0)  // Blue
                ),
                label = {
                    Text(
                        text = "+ ${formatAmount(uiState.cupSizeMl)}",
                        fontWeight = FontWeight.Bold,
                        fontSize = 16.sp,
                        color = Color.White,
                        textAlign = TextAlign.Center,
                        modifier = Modifier.fillMaxWidth()
                    )
                }
            )
        }

        // ── Item 4: Undo button ──────────────────────────────
        item {
            // CompactChip = smaller button for secondary actions
            CompactChip(
                onClick = onUndo,
                modifier = Modifier.padding(horizontal = 32.dp),
                colors = ChipDefaults.chipColors(
                    backgroundColor = Color(0xFF333333)
                ),
                label = {
                    Text(
                        text = "↩ Undo",
                        fontSize = 13.sp,
                        color = Color(0xFFAAAAAA),
                        textAlign = TextAlign.Center,
                        modifier = Modifier.fillMaxWidth()
                    )
                }
            )
        }
    }
}

// ════════════════════════════════════════════════════════════
// GoalReachedScreen — celebratory overlay
// Shows briefly when you hit your daily goal!
// ════════════════════════════════════════════════════════════
@Composable
fun GoalReachedScreen(onDismiss: () -> Unit) {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Color(0xFF001A00)),
        contentAlignment = Alignment.Center
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
            modifier = Modifier.padding(24.dp)
        ) {
            Text(
                text = "🎉",
                fontSize = 48.sp
            )
            Spacer(modifier = Modifier.height(8.dp))
            Text(
                text = "Goal Reached!",
                fontSize = 22.sp,
                fontWeight = FontWeight.Bold,
                color = Color(0xFF32D74B),
                textAlign = TextAlign.Center
            )
            Spacer(modifier = Modifier.height(4.dp))
            Text(
                text = "Great work staying hydrated today!",
                fontSize = 14.sp,
                color = Color(0xFF888888),
                textAlign = TextAlign.Center
            )
            Spacer(modifier = Modifier.height(16.dp))
            CompactChip(
                onClick = onDismiss,
                colors = ChipDefaults.chipColors(
                    backgroundColor = Color(0xFF1A3A1A)
                ),
                label = {
                    Text("Done", color = Color.White, textAlign = TextAlign.Center,
                         modifier = Modifier.fillMaxWidth())
                }
            )
        }
    }
}
