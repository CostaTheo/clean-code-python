package com.galaxywatch.timer

// ════════════════════════════════════════════════════════════
// TimerViewModel.kt
// ════════════════════════════════════════════════════════════
//
// WHAT THIS FILE DOES:
// The countdown logic. Manages the work/rest cycle, round
// tracking, and haptic feedback. Uses Android's CountDownTimer
// which is efficient — it only wakes the CPU each second,
// not continuously. NO background services = battery-friendly.
//
// BATTERY EFFICIENCY:
// - CountDownTimer runs only when screen is visible
// - No always-on background service
// - Vibrator fires only at phase transitions
// - WakeLock held ONLY during active countdown (released on pause/stop)
//
// ════════════════════════════════════════════════════════════

import android.app.Application
import android.content.Context
import android.os.CountDownTimer
import android.os.PowerManager
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import androidx.lifecycle.AndroidViewModel
import com.galaxywatch.timer.model.TimerPhase
import com.galaxywatch.timer.model.TimerState
import com.galaxywatch.timer.model.WorkoutPreset
import com.galaxywatch.timer.model.WorkoutPresets
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

class TimerViewModel(application: Application) : AndroidViewModel(application) {

    // ── State ────────────────────────────────────────────────
    private val _timerState = MutableStateFlow(TimerState())
    val timerState: StateFlow<TimerState> = _timerState.asStateFlow()

    // Selected preset (shown on the preset picker screen)
    private val _selectedPreset = MutableStateFlow<WorkoutPreset>(WorkoutPresets.TABATA)
    val selectedPreset: StateFlow<WorkoutPreset> = _selectedPreset.asStateFlow()

    // ── Hardware ─────────────────────────────────────────────
    private val vibrator: Vibrator by lazy {
        val vm = application.getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager
        vm.defaultVibrator
    }

    // WakeLock: keeps CPU running during countdown so timer doesn't drift
    // Released immediately when timer stops/pauses — battery-friendly!
    private val wakeLock: PowerManager.WakeLock by lazy {
        val pm = application.getSystemService(Context.POWER_SERVICE) as PowerManager
        pm.newWakeLock(
            PowerManager.PARTIAL_WAKE_LOCK,  // CPU stays on, screen can dim
            "IntervalTimer:CountdownLock"
        )
    }

    // The active countdown timer (null when not running)
    private var countDownTimer: CountDownTimer? = null

    // Track elapsed time for session summary
    private var sessionStartTime: Long = 0L

    // ── Preset Selection ─────────────────────────────────────
    fun selectPreset(preset: WorkoutPreset) {
        _selectedPreset.value = preset
    }

    // ── Start / Resume ───────────────────────────────────────
    fun startTimer(preset: WorkoutPreset = _selectedPreset.value) {
        // Cancel any existing timer first
        countDownTimer?.cancel()

        sessionStartTime = System.currentTimeMillis()

        // Set initial state: Round 1, WORK phase
        _timerState.value = TimerState(
            phase = TimerPhase.WORK,
            currentRound = 1,
            totalRounds = preset.rounds,
            secondsRemaining = preset.workSeconds,
            totalPhaseSeconds = preset.workSeconds,
            preset = preset,
            isRunning = true
        )

        // Buzz to signal "Start!"
        vibrateStart()

        // Acquire WakeLock — CPU stays awake during active timer
        if (!wakeLock.isHeld) {
            wakeLock.acquire(
                (preset.workSeconds + preset.restSeconds).toLong()
                * preset.rounds * 1000L + 5000L  // Timeout = total workout + 5s buffer
            )
        }

        startCountdown(preset.workSeconds, preset)
    }

    fun resumeTimer() {
        val state = _timerState.value
        if (!state.isRunning && state.phase != TimerPhase.IDLE && state.phase != TimerPhase.COMPLETE) {
            _timerState.value = state.copy(isRunning = true)
            if (!wakeLock.isHeld) wakeLock.acquire(state.secondsRemaining * 1000L + 2000L)
            startCountdown(state.secondsRemaining, state.preset)
        }
    }

    // ── Pause ────────────────────────────────────────────────
    fun pauseTimer() {
        countDownTimer?.cancel()
        countDownTimer = null
        _timerState.value = _timerState.value.copy(isRunning = false)
        // Release WakeLock immediately when paused — saves battery!
        if (wakeLock.isHeld) wakeLock.release()
        vibrateShort()
    }

    // ── Skip current phase ───────────────────────────────────
    fun skipPhase() {
        countDownTimer?.cancel()
        val state = _timerState.value
        transitionToNextPhase(state.preset, state.currentRound, state.totalRounds, state.phase)
    }

    // ── Stop completely ──────────────────────────────────────
    fun stopTimer() {
        countDownTimer?.cancel()
        countDownTimer = null
        if (wakeLock.isHeld) wakeLock.release()
        _timerState.value = TimerState()  // Reset to idle
    }

    // ── Countdown Logic ──────────────────────────────────────
    // Starts a countdown for the given duration
    // CountDownTimer fires every 1 second — very lightweight
    private fun startCountdown(seconds: Int, preset: WorkoutPreset) {
        countDownTimer = object : CountDownTimer(seconds * 1000L, 1000L) {

            override fun onTick(millisUntilFinished: Long) {
                // Update the display each second
                val sRemaining = (millisUntilFinished / 1000L).toInt() + 1
                _timerState.value = _timerState.value.copy(
                    secondsRemaining = sRemaining,
                    totalElapsedSeconds = ((System.currentTimeMillis() - sessionStartTime) / 1000L).toInt()
                )

                // Buzz at 3 seconds remaining as a heads-up
                if (sRemaining == 3) vibrateCountdown()
            }

            override fun onFinish() {
                // Phase complete! Move to the next phase.
                val state = _timerState.value
                transitionToNextPhase(preset, state.currentRound, state.totalRounds, state.phase)
            }
        }.start()
    }

    // ── Phase Transitions ────────────────────────────────────
    // Called when a phase ends. Works out what comes next.
    private fun transitionToNextPhase(
        preset: WorkoutPreset,
        currentRound: Int,
        totalRounds: Int,
        currentPhase: TimerPhase
    ) {
        when (currentPhase) {
            TimerPhase.WORK -> {
                if (currentRound >= totalRounds) {
                    // Last round's work phase done → COMPLETE!
                    finishWorkout()
                } else {
                    // Move to REST phase
                    vibrateRest()
                    _timerState.value = _timerState.value.copy(
                        phase = TimerPhase.REST,
                        secondsRemaining = preset.restSeconds,
                        totalPhaseSeconds = preset.restSeconds
                    )
                    startCountdown(preset.restSeconds, preset)
                }
            }
            TimerPhase.REST -> {
                // REST done → next round's WORK phase
                val nextRound = currentRound + 1
                vibrateWork()
                _timerState.value = _timerState.value.copy(
                    phase = TimerPhase.WORK,
                    currentRound = nextRound,
                    secondsRemaining = preset.workSeconds,
                    totalPhaseSeconds = preset.workSeconds
                )
                startCountdown(preset.workSeconds, preset)
            }
            else -> { /* IDLE/COMPLETE — do nothing */ }
        }
    }

    // ── Workout Complete ─────────────────────────────────────
    private fun finishWorkout() {
        countDownTimer = null
        if (wakeLock.isHeld) wakeLock.release()
        _timerState.value = _timerState.value.copy(
            phase = TimerPhase.COMPLETE,
            secondsRemaining = 0,
            isRunning = false
        )
        vibrateDone()
    }

    // ── Haptic Patterns ──────────────────────────────────────
    // Short single buzz — acknowledges taps
    private fun vibrateShort() {
        vibrator.vibrate(VibrationEffect.createOneShot(80L, VibrationEffect.DEFAULT_AMPLITUDE))
    }

    // Countdown buzz — 3 quick pulses at 3 seconds remaining
    private fun vibrateCountdown() {
        val pattern = longArrayOf(0, 60, 60, 60, 60, 60)
        val amplitudes = intArrayOf(0, 180, 0, 180, 0, 180)
        vibrator.vibrate(VibrationEffect.createWaveform(pattern, amplitudes, -1))
    }

    // Work buzz — sharp, energetic (signals "GO!")
    private fun vibrateWork() {
        val pattern = longArrayOf(0, 50, 50, 200)
        val amplitudes = intArrayOf(0, 200, 0, 255)
        vibrator.vibrate(VibrationEffect.createWaveform(pattern, amplitudes, -1))
    }

    // Rest buzz — soft, slower (signals "breathe")
    private fun vibrateRest() {
        val pattern = longArrayOf(0, 200, 100, 200)
        val amplitudes = intArrayOf(0, 150, 0, 100)
        vibrator.vibrate(VibrationEffect.createWaveform(pattern, amplitudes, -1))
    }

    // Start buzz — single strong pulse
    private fun vibrateStart() {
        vibrator.vibrate(VibrationEffect.createOneShot(300L, 220))
    }

    // Done buzz — victory pattern: 3 escalating pulses
    private fun vibrateDone() {
        val pattern = longArrayOf(0, 150, 100, 200, 100, 300)
        val amplitudes = intArrayOf(0, 180, 0, 220, 0, 255)
        vibrator.vibrate(VibrationEffect.createWaveform(pattern, amplitudes, -1))
    }

    // ── Cleanup ──────────────────────────────────────────────
    // Called when the ViewModel is destroyed (app closes)
    override fun onCleared() {
        super.onCleared()
        countDownTimer?.cancel()
        if (wakeLock.isHeld) wakeLock.release()
    }
}
