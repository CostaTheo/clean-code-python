# As Advertised

The gate-and-horde shooter from the mobile ads, as an actual game. You steer, the
squad shoots on its own, and everything on the road carries its real number: gates
that add, multiply or take away, barrels with soldiers and guns inside, hordes, and a
boss at the end of every level.

50 fixed levels in five places, plus an endless road that moves on to the next place
and presses 30% harder after every boss. Nothing to buy, no ads, no timers, no accounts
and no network requests.

## Play it

It is plain HTML and JavaScript with no build step, but browsers will not load modules
from a file, so it needs a small web server:

    cd as-advertised
    npm start

Open <http://localhost:8080>. To play on a phone, connect it to the same Wi-Fi and use
the computer's IP address instead of `localhost`.

| | Steer | Pause |
| --- | --- | --- |
| Phone | Drag anywhere | Button, top right |
| Mouse | Point | Button, Esc or P |
| Keyboard | Arrow keys, or A and D | Esc or P |

## How it stays fair

- **One set of numbers.** The simulation in `src/sim` knows nothing about graphics. The
  renderer reads it and never writes to it, so the number on a barrel is the damage it
  takes to break.
- **Fixed levels.** A level is generated from its number alone. It never looks at how
  you are doing, how often you have lost, or what time it is.
- **Everything is announced.** Slams, lane sweeps and goo paint the road at least 0.8
  seconds before they land, and a thrown barrel rolls in all the way from the boss.
- **Proven beatable.** `npm run verify` has a test player clear every level from
  scratch. It steers at the same top speed as you, reacts a quarter of a second late
  and has to guess at anything random. The same command fails if a level can be won
  by staying in one spot.

How hard each level presses is measured, not guessed. `npm run calibrate` has a weaker
test player attempt every level dozens of times and sets the pressure so that its win
rate falls steadily, from nearly every attempt on the first ten levels to about one in
four on the last ten. Test players are not people, so take that as the shape of the
climb rather than a promise about how hard any one level will feel to you.

## Working on it

    npm test             rules, levels and saving
    npm run verify       every level can be beaten, and none by standing still
    npm run calibrate    set the difficulty again after changing any rule

| | |
| --- | --- |
| `src/sim/rules.js` | Every number that decides a fight |
| `src/sim/sim.js` | The game itself, 60 steps a second, the same result every time |
| `src/sim/levels.js` | Set pieces, and how levels are built from them |
| `src/sim/tuning.js` | Written by `npm run calibrate` |
| `src/sim/bot.js` | The test players, one of which plays behind the title |
| `src/view/` | Everything you see, drawn with three.js |
| `src/ui/`, `src/audio.js`, `src/save.js` | Signs and panels, synthesised sound, progress |

Progress is kept in the browser. When the game runs as a Claude artifact it is also
kept in that person's private store there, so a phone and a laptop agree.

## Licences

The game is under the same MIT licence as the rest of this repository. It includes
[three.js](https://threejs.org) (MIT, `vendor/three.LICENSE.txt`) and the
[Overpass](https://overpassfont.org) typeface (SIL Open Font License,
`assets/overpass.LICENSE.txt`), a descendant of the lettering on highway signs.

It is an original game in a genre the ads made famous, with its own art, sound, levels
and code. It is not connected to any game that has been advertised this way.
