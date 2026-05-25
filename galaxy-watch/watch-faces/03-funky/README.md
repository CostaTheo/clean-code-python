# 🎨 Funky Watch Face

**Style**: Bold, colourful, energetic, fun  
**Vibe**: Makes people ask "whoa, what watch face is that?"

---

## Preview

```
┌─────────────────────────────┐
│   ·  ·  ·  ·  ·  ·  ·  ·   │  ← Dot pattern background
│                             │
│   ██████████████████████    │  ← Thick colour progress ring
│   █                    █   │
│   █     0 8 : 3 7      █   │  ← Chunky, spaced digits
│   █                    █   │
│   ██████████████████████    │
│                             │
│       ▓▓▓▓▓▓▓░░░           │  ← Colour step bar
│     4,201 / 10,000 steps    │
│                             │
│  💜 FRI    ♥ 74    🔋 88%  │  ← Bottom row
└─────────────────────────────┘
```

---

## Design Spec

| Element | Detail |
|---------|--------|
| Background | Dark charcoal `#1A1A2E` with subtle dot grid |
| Time digits | Extra-bold, letter-spaced, gradient text (purple → cyan) |
| Outer ring | Animated thick progress ring (minutes hand as arc) |
| Accent 1 | Electric purple `#BF5AF2` |
| Accent 2 | Neon cyan `#32ADE6` |
| Accent 3 | Hot coral `#FF6B6B` |
| Accent 4 | Lime green `#32D74B` |
| Step bar | Multi-colour gradient progress bar |

---

## How to Build in Watch Face Studio

### Canvas & Background
1. New Project → 450×450
2. Background: `#1A1A2E`
3. **Add dot pattern overlay:**
   - Add Layer → **Image** → create/import a transparent PNG with a subtle dot grid
   - Or: use Watch Face Studio's background pattern options
   - Opacity: 15% so it's subtle

### The Outer Colour Ring (most eye-catching element)
1. **Add Layer** → **Progress Arc** (or Analog Clock second hand as arc)
2. Make it thick: **stroke width 18px**
3. Colour: **Gradient** — purple `#BF5AF2` → cyan `#32ADE6`
4. This arc represents **minutes** (full circle = 60 minutes)
   - In Watch Face Studio: bind to **MINUTE** value, range 0–60
5. Track colour (the empty part): `#2D2D4E` — visible but dark
6. Size: almost full circle, leaving small gap at top
7. The ring animates as time passes — very satisfying!

### Optional: Second inner ring
1. Another Progress Arc, thinner (stroke 6px)
2. Colour: hot coral `#FF6B6B`
3. Bind to **SECONDS**, range 0–60
4. Inside the minute ring

### The Time — Chunky, Spaced
1. **Add Layer** → **Text** → **Digital Clock**
2. Format: `HH  mm` (two spaces between hours and minutes)
3. Font: **bold condensed** — try "Oswald Bold" or "Barlow Condensed ExtraBold"
4. Font size: **82**
5. Colour: White `#FFFFFF` with a subtle purple drop shadow
6. Position: Centre, Y: **210**

### Colon / Separator
1. Add a **Text** layer between hours and minutes
2. Content: `:` or a custom separator like `·`
3. Colour: `#BF5AF2` (accent purple)
4. This blinks on/off every second:
   - In Watch Face Studio: **Expression** on Alpha: `[SECOND] % 2 == 0 ? 255 : 0`

### Step Progress Bar
1. **Add Layer** → **Progress Bar** (horizontal)
2. Width: **300px**, Height: **12px**
3. Bind to **STEP_COUNT**, max value: **10000** (your daily goal)
4. Gradient colours: coral → purple → cyan (left to right)
5. Position: Centre, Y: **320**
6. Add step count text below: `%s / 10,000 steps` in `#888888`, size 22

### Bottom Row
Three items with colour-coded icons:

**Day of week (left):**
- Text → `EEE` format (Mon, Tue, etc.)
- Colour: `#BF5AF2`
- Add calendar emoji before it

**Heart rate (centre):**
- Complication → Short Text → Heart Rate
- Colour: `#FF6B6B`

**Battery (right):**
- Text → battery %
- Colour: `#32D74B` when >50%, amber when low

---

## Colour Palettes — Pick Your Vibe

### "Midnight Neon" (default)
```
Background: #1A1A2E
Ring 1: #BF5AF2 → #32ADE6
Ring 2: #FF6B6B
Text: #FFFFFF
Step bar: #FF6B6B → #BF5AF2 → #32ADE6
```

### "Tropical"
```
Background: #0D2137
Ring 1: #FFB347 → #FF6B6B
Ring 2: #FFE066
Text: #FFFFFF
Step bar: #FFE066 → #FF6B6B → #FFB347
```

### "Forest Rave"
```
Background: #071A12
Ring 1: #32D74B → #00BFA5
Ring 2: #69F0AE
Text: #FFFFFF
Step bar: #00BFA5 → #32D74B
```

### "Bubblegum"
```
Background: #1A0D1F
Ring 1: #FF2D78 → #FF9F0A
Ring 2: #FF6B6B
Text: #FFFFFF
Step bar: #FF9F0A → #FF2D78
```

---

## Animation Tips

- **The minute ring** naturally animates as time passes
- **Blinking colon** — use second-based alpha expression
- **Heartbeat pulse** — bind the heart rate icon size to a slight pulse animation
- Watch Face Studio supports **Motion** on layers — try a subtle scale pulse on the time at each minute change

---

*See `watchface.xml` for the XML source, or use the guide above in Watch Face Studio.*
