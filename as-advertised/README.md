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
- **Everything is announced.** Slams, lane sweeps and goo mark the road, and turn
  whoever is standing there red, at least 0.8 seconds before they land. A thrown barrel
  rolls in all the way from the boss.
- **Proven beatable.** `npm run verify` has a test player clear every level from
  scratch. It steers at the same top speed as you, reacts a quarter of a second late
  and has to guess at anything random. The same command fails if a level can be won
  by staying in one spot.

How hard each level presses is measured, not guessed. `npm run calibrate` has a weaker
test player attempt every level dozens of times and sets the pressure so that its win
rate falls steadily, from nearly every attempt on the first ten levels to about one in
four on the last ten. Test players are not people, so take that as the shape of the
climb rather than a promise about how hard any one level will feel to you.

## The sandbox

A separate mode with every cheat and no limit on the number of soldiers: type any number,
or pick ∞. Choose an empty road, the endless one or any of the 50 levels, then set the gun,
damage, fire rate and how strong the horde is. Switch on soldiers who never die, one-hit
kills, gates that multiply or divide, or slow motion. During a run, buttons down the sides
multiply or divide your army, change its gun, shield it, and send in a horde, a boss, a
pair of gates or a blast that clears the road. Pausing opens the rest of the set-up, and a
change takes hold on the spot.

- The road holds 1,500 figures. Past that each one stands for more than one soldier: it
  shoots for all of them, and a saw or a barrel that hits it takes them all.
- What you send in is always a match for the army you have. The road's own hordes stay
  as strong as they are in the levels, unless you turn them up or let them keep up with you.
- Nothing that happens there counts. It gives no stars, records or progress, and the
  cheats live in `src/sim/sandbox.js`, which the levels never touch.

## Working on it

    npm test             rules, levels, sandbox and saving
    npm run verify       every level can be beaten, and none by standing still
    npm run calibrate    set the difficulty again after changing any rule

| | |
| --- | --- |
| `src/sim/rules.js` | Every number that decides a fight |
| `src/sim/sim.js` | The game itself, 60 steps a second, the same result every time |
| `src/sim/levels.js` | Set pieces, and how levels are built from them |
| `src/sim/tuning.js` | Written by `npm run calibrate` |
| `src/sim/bot.js` | The test players, one of which plays behind the title |
| `src/sim/sandbox.js` | The sandbox: every cheat, and armies of any size |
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
