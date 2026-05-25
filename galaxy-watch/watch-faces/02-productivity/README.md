# 📊 Productivity Watch Face

**Style**: Information-dense, dashboard-like  
**Vibe**: "Your day at a glance" — time, weather, health, and next event

---

## Preview

```
┌─────────────────────────┐
│  ☁️ 18°C  Partly Cloudy  │  ← Weather top bar
│                         │
│         09:15           │  ← Bold time, centre
│      Tuesday, 3 Jun     │  ← Date
│                         │
│  ────────────────────   │
│  📅 Team meeting 10:00  │  ← Next calendar event
│  ────────────────────   │
│                         │
│  ♥ 68  🏃 4,201  ⚡81%  │  ← Health row
└─────────────────────────┘
```

---

## Design Spec

| Element | Value |
|---------|-------|
| Background | Dark navy `#0A0E27` |
| Primary text | White `#FFFFFF` |
| Time font | Bold, size 88 |
| Secondary text | Light grey `#B0BEC5` |
| Weather accent | Sky blue `#81D4FA` |
| Calendar accent | Amber `#FFD54F` |
| Health row | Coral heart `#FF6B6B`, green steps `#69F0AE`, blue battery `#4FC3F7` |

---

## How to Build in Watch Face Studio

### Canvas Setup
1. New Project → Size: **450 × 450**
2. Background colour: `#0A0E27`

### Weather Bar (top strip)
1. **Add Layer** → **Complication** → **Short Text**
2. Set type: **Weather** (temperature)
3. Position: Top, Y: **60**, centred
4. Font size **26**, colour: `#81D4FA`
5. Also add: Weather condition text (another complication → Weather description)
6. Add a weather icon complication (Small Image type → Weather)

### Time (centre, slightly above middle)
1. **Add Layer** → **Text** → **Digital Clock**
2. Format: `HH:mm`, font size: **88**, bold
3. Colour: `#FFFFFF`
4. Position: Centre, Y: **190**

### Date
1. **Add Layer** → **Text** → **Digital Clock**
2. Format: `EEEE, d MMM`, size: **28**, colour: `#B0BEC5`
3. Position: Centre, Y: **248`**

### Divider Lines
1. **Add Layer** → **Shape** → **Rectangle** (thin, 300×1px, `#2D3561`)
2. Duplicate: one above the calendar event (Y: **280**), one below (Y: **330**)

### Calendar Event (centre strip)
1. **Add Layer** → **Complication** → **Long Text**
2. Set type: **Next Event** (calendar)
3. Show: event title + time
4. Font size: **24**, colour: `#FFD54F`
5.📅 icon before it (add as a text layer with emoji)
6. Position: Centre, Y: **305**
7. Limit text width so it doesn't overflow — set max width to **360px**

### Health Row (bottom)
Three complications side by side:

**Left — Heart Rate:**
1. Complication → Short Text → Heart Rate
2. Colour: `#FF6B6B`, size **26**
3. Position: X: **90**, Y: **385**

**Centre — Steps:**
1. Complication → Short Text → Step Count
2. Colour: `#69F0AE`, size **26**
3. Position: X: **225**, Y: **385**

**Right — Battery:**
1. Text layer → `[BATTERY_PERCENT]%`
2. Colour: `#4FC3F7`, size **26**
3. Position: X: **360**, Y: **385**

### Small Dots Between Health Items
1. Add two **Shape → Circle** layers (4×4px, `#555555`)
2. Place at X: **157**, Y: **385** and X: **293**, Y: **385**

---

## Complications You Can Customise

The calendar, weather, and health slots can all be changed by the **watch user** at runtime — just long-press the watch face on your watch → **Customise** → tap any complication slot.

Swappable options:
- 🎵 Spotify/music controls
- ⏰ Alarms
- 🌅 Sunrise/sunset
- 🏋️ Last workout
- 📊 Weekly step progress
- 💤 Sleep score
- 🧘 Stress level

---

## Ambient (Always-On Display) Mode

For AOD, simplify to save battery:
- Background: pure black `#000000`
- Show only: time + date + battery
- Hide: weather, calendar, steps
- Reduce brightness: set all text to 60% opacity

In Watch Face Studio: select a layer → in the **Properties panel** → set **Ambient Alpha** to `0` for elements to hide in AOD.

---

*See `watchface.xml` for the XML source of this design.*
