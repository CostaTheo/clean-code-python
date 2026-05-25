# ⌚ Minimalist Watch Face

**Style**: Clean, elegant, distraction-free  
**Vibe**: "Less is more" — only what you need, nothing else

---

## Preview

```
┌─────────────────────┐
│                     │
│      10:42          │  ← Large, bold digital time
│   Monday, 25 May    │  ← Date in subtle text
│                     │
│  ♥ 72    ⚡ 84%     │  ← Heart rate + battery
│                     │
└─────────────────────┘
```

---

## Design Spec

| Element | Value |
|---------|-------|
| Background | Deep black `#0D0D0D` |
| Time font | Large, thin sans-serif, white `#FFFFFF` |
| Date | Small, grey `#888888` |
| Accent colour | Soft blue `#4FC3F7` |
| Heart rate icon | Coral `#FF6B6B` |
| Battery icon | Green→amber→red (based on level) |

---

## How to Build in Watch Face Studio

### Setting Up the Canvas
1. Open Watch Face Studio → **New Project**
2. Set **Width: 450**, **Height: 450**
3. Set background colour to `#0D0D0D`

### Adding the Time
1. Click **Add Layer** → **Text** → **Digital Clock**
2. Set format: `HH:mm` (24hr) or `hh:mm` (12hr)
3. Font: **Roboto Thin** or **Samsung Sans Thin**, size **110**
4. Colour: `#FFFFFF`
5. Position: Centre horizontally, Y position: **170**

### Adding AM/PM indicator (optional, for 12hr mode)
1. Add another **Text** → **Digital Clock** layer
2. Format: `a` (gives "AM" or "PM")
3. Font size: **30**, colour: `#888888`
4. Position: next to the time, vertically aligned

### Adding the Date
1. **Add Layer** → **Text** → **Digital Clock**
2. Format: `EEEE, d MMM` (e.g. "Monday, 25 May")
3. Font: **Roboto Light**, size **32**
4. Colour: `#888888`
5. Position: Centre, Y: **255**

### Adding Heart Rate Complication
1. **Add Layer** → **Complication** → **Short Text**
2. Set complication type: **Heart Rate**
3. Style the text to colour `#FF6B6B`, size **28**
4. Add a small ♥ icon before it (use an SVG or emoji)
5. Position: Left side, Y: **320**

### Adding Battery Complication
1. **Add Layer** → **Complication** → **Ranged Value** (for arc) or **Short Text** (for %)
2. Set type: **Battery**
3. For the text %, colour: conditional:
   - `> 50%` → `#66BB6A` (green)
   - `20-50%` → `#FFA726` (amber)
   - `< 20%` → `#EF5350` (red)
   - (Watch Face Studio lets you set colour expressions)
4. Position: Right side, Y: **320**

### Adding a Subtle Second Ring (optional)
1. **Add Layer** → **Analog Clock** → **Second Hand**
2. Make it a thin dot or short tick on the outer ring
3. Opacity: **30%** so it's there but not distracting

### Final Touches
1. Add a thin **divider line** between time/date and complications
   - **Add Layer** → **Shape** → **Rectangle**
   - Size: 200×1 pixels, colour: `#333333`
   - Position: Centre, Y: **290**
2. Preview in **Round** mode to check it looks good

---

## Complications Available

You can swap out the bottom row for any of these:
- 🏃 Step count
- 🌡️ Weather temperature  
- 📅 Next calendar event
- 🎵 Music controls
- ⏱️ Stopwatch

In Watch Face Studio: right-click a complication layer → **Change Complication Type**

---

## Colour Variations

### Dark Blue
```
Background: #0A0A1A
Time: #FFFFFF
Accent: #82B1FF
```

### Dark Green
```
Background: #0A1A0A
Time: #FFFFFF  
Accent: #69F0AE
```

### Pure AMOLED Black (battery-saving)
```
Background: #000000
Time: #EEEEEE
Accent: #BDBDBD
```

---

*See `watchface.xml` for the Watch Face Format version of this design.*
