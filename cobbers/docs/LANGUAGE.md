# How to write the game

The whole game is plain text: what happens is in `story/*.txt`, where it happens
is in `maps/*.txt`. Files are read in name order. Nothing in C has to change to
add a town, a fight or a chapter.

```
python3 tools/build.py --check      reads everything and complains (1.5 s). Run it after every few lines
make && make check                  builds the ROM, plays it, tests it
```

- Every name you can use (people, robots, songs, pictures, things to put on a map) is in [NAMES.md](NAMES.md).
- Everything that *exists* (who stands where, which script they start, where a flag is set) is in
  `build/index.txt` after a check: `grep coach build/index.txt`.
- The build fails if a word in this language is missing from this page, so it can be trusted.

## Story files

A line at the left edge starts something; the indented lines under it belong to it. `//` starts a comment.

```
chapter 2 "The Coast Road"
step c2_start "Follow the Coast Road. It starts on the east side of Saltbush Bay." coast1/Y
step c2_climb "Climb the lighthouse and find out what's calling the Cobbers." light3/T night

script c2_priya @coast1
  if step < c2_point
    priya: Shh! | ...There. Did you hear that?
    priya happy: I'm {c:Priya}. Will you help?
    ask Of course | Maybe later
    if 1
      step c2_point
      hide Y
    end
  end
```

| Line | Means |
|---|---|
| `chapter N "Name"` | The steps and shops below it belong to chapter N |
| `step ID "What to do" map/Marker [map2/Marker2] [flag=map/M ...] [night\|dusk]` | The main story is one long list of steps, in the order they're written. The text is the quest log; the first place is where the arrow points, the second is used when there's no way to the first. `flag=map/M` sends the arrow to M until the flag is set (several are done in order). `night` and `dusk` tint outdoor maps for as long as the step lasts |
| `script ID [@map]` | What happens. `@map` says whose markers it talks about; a script that somebody on a map starts knows by itself |
| `team ID "Name" opt=... : MODEL, MODEL+PART.slot@opal^2` | Up to three foes, the Captain first. Under it, `lose "what they say when you win"` and `hail "what they say first"`. Options: `lv=` level, `bg=` backdrop, `music=`, `cast=` whose face, `ai=0`–`3` how clever, `money=`, `tune=` how well tuned the parts are, `might=` percent of normal strength, `you=N` at most N of your Cobbers. `^2` is two levels above the team's |
| `ring ID "Name" bg=... prize=MODEL.slot : MODEL ...` | One of the town shows: 4 to 12 models to draw from. Under it, 4 to 12 regulars, `person "Name" "before" "after"`; the last one is the champion |
| `shop ID "Name" : MODEL.slot MODEL.* ...` | Up to 16 parts for sale; `.*` is the whole set |
| `job FROM[+FROM2...] TO "Title" "line" [map/Marker ...] [after STEP] [slow]` | An odd job, listed from the moment flag FROM is set (all of them, if there are several) until TO is. With a place, the player can follow it with the arrow, and the self-player's explorers check that it can be finished. A job in steps is several lines with the same title: each starts with the flag that ended the one before. Having keepsake `hat` is the flag `key_hat`. Three things to fetch in any order are three jobs from the same flag, and a fourth from `a+b+c` to go and hand them in. The log says "not yet" while there is no way to the place, or before STEP. **Whoever a job names has to do their bit from the moment it is given**: check that at the top of their script, before the story goes on. **And until the very end**: if they move about, name every place they can be found, and the arrow leads to the one where they are today. The build refuses a job that nobody is left to take. `slow` is for one that takes the whole game (the self-player doesn't wait for it). |
| `key ID "Name" "description"` | A keepsake |
| `stop "Name" map/Marker flag` | A coach stop, listed once the flag is set (16 at most) |
| `absent who who step..step map ...` | Those people are away from their usual spots between two steps, except on the maps listed |
| `flash ID "Name" "what it does" kind cost power` | A special move. Kinds: `tide mendall wave lance freeze rush wall` |
| `opal ID "Name" "description" gem= grow= flash= temper=` | An opal: colour, how fast each of four skills grows, three specials, and a temper |
| `credits` | The lines under it roll at the end |

Slots: `h` head, `r` right arm, `l` left arm, `g` legs.

Every game has these, because the engine asks for them by name: `script intro @map` (a new game starts with it, on marker `0` of
that map), `script partner_chat` (when the player turns round and talks to their own Cobber), the opals `wild`, `show` and `ace`,
and a first `opal` line that is the partner's. The first three robots in `tools/models.py` are the ones to choose from, the first
two people in `tools/people.py` are the player. The last step has no place: that's how the game knows the story is over. The
name of the game, of the player and of the coach line are in `game.txt`.

### Talking

`who: text`, or `who happy: text` (also `open`, `angry`, `sad`, `shock`).

- `*` is the narrator, `me` the player, `P` the partner. People and robots go by the keys in NAMES.md.
- `lady/Mags: text` gives somebody a name of their own (22 characters at most). Whoever started the script by being talked
  to keeps the name that the map gives them, so this is only needed for others.
- ` | ` starts a new page. Lines wrap by themselves; the check complains about a page of more than three lines.
- `{P}` is the player's name, `{C}` the partner's. `{c:word}` cyan, `{g:..}` gold, `{r:..}` red, `{n:..}` green.

### Statements

| Statement | Does |
|---|---|
| `ask A \| B \| C` | 2 to 5 answers. Afterwards `if 1`, `if 2`... tests which |
| `if TEST [and TEST]`, `elif`, `else`, `end` | See the tests below |
| `goto NAME`, `:NAME` | Jump. `stop` ends the script |
| `call SCRIPT` | Run another script, and come back |
| `step ID` | The story moves on (never backwards). The game saves itself |
| `flag X`, `unflag X` | Remember something. Flags need no declaring |
| `give part MODEL.slot`, `give money 50`, `give scrap 5`, `give opal ID`, `give key ID`, `give exp 40` | And a message, and a sound |
| `pay 30` | Takes money |
| `battle TEAM [may]` | A fight. With `may` the player can walk away. Afterwards test `won`; without `may` it goes on until it's won |
| `ring ID`, `ring rank 0`, `ring award`, `battle ring` | The town shows: walk in, pick novice/open/champion, fight, hand over the ribbon |
| `warp map/Marker [dir] [dark]` | Go there. Markers in the lines after it are the new map's. `dark` leaves it dark until `fade in`, to set the scene first |
| `show M`, `hide M` | M is a marker on this map (`M#2` is the second one there). Somebody listed as `hidden` waits to be shown. People come and go **on foot**, through the nearest door or from out of sight, round the furniture: never write that walk yourself. In the dark or behind a picture it takes no time. The next line of text waits for them |
| `show M to me`, `show M from W`, `hide M to N` | Where to, and where from: `me`, `P`, or any marker, person or not. To a person means: stop in front of them. `hide M to me` joins you (into a pocket, say) |
| `show M now`, `hide M now` | On the spot: ghosts, and whoever drops out of the ceiling |
| `walk M to N [&]` | Over to a person or a marker, round whatever's in the way. With `&` the script doesn't wait |
| `walk M d3 r2 [&]` | By hand: `u d l r` and how many steps. `Rd3` runs, `Nd1` steps back facing the same way, `Fl` only turns. Goes straight through walls if you tell it to, so the self-player complains if it does |
| `face M left`, `look M me`, `hop M` | Turn; turn towards somebody; jump |
| `emote M heart` | `heart dots huh cross note sweat zzz alert` |
| `pan 0 -3 [30]` | Slide the view by that many squares (and frames); `pan 0 0` comes back |
| `music SONG`, `music map`, `music off`, `sfx NAME` | |
| `shake 20`, `wait 30` | In frames, 60 to a second |
| `fade out`, `fade white 24`, `fade in` | |
| `pic NAME`, `pic off` | A full-screen picture |
| `weather rain`, `light night` | `none rain dust snow mist sea sparks ash lamp lights wind`; `day night dusk`. Put `light` after `warp`: every map starts with its own |
| `chapter N` | The chapter card |
| `follow 0`, `follow 1`, `away 0`, `away 1` | The partner walks behind you or not; the partner is out of the team or back |
| `shop ID`, `workshop`, `travel`, `rest`, `save` | The shop, the workshop, the coach list, a lie-down, a save |
| `tune N` | Tunes up the Captain's parts |
| `partner`, `name me`, `name partner`, `setlook`, `memory`, `credits`, `title` | For the beginning and the end: choose the frame, type a name; `setlook` and `memory` keep the last answer |

### Tests

`step < ID`, `step >= ID`, `step = ID`, `flag X`, `!flag X`, `key ID`, `!key ID`, `1`–`5` (the last answer), `won` (the last
fight; for the opposite use `else`), `money 50`, `scrap 5`, `parts 40`, `wins 10`, `own MODEL.slot`, `opal ID`, `starter cassius`,
`!starter cassius`, `look 0`, `memory 2`, `chance 30` (percent), `away`, `ribbons 3` (in this ring), `allribbons 24`.

## Map files

```
map bay_home "Marlow House" theme=home music=home
###############
#.h..h.#f.s.n.#
#b..a..#..M.a.#
#......#.t.c..#
#######AAA#####
--
M npc mum down if ..c1_lunch -> c1_kitchen
M npc mum right if c1_lunch.. : Your grandfather's on the hill. || c2_start: Ring me. || +mm1: You've got salt in your hair.
A exit bay/D
```

First the picture, then `--`, then what the capital letters mean.

### The header

`theme=` (see NAMES.md) decides what the characters look like. `music=`, `bg=` (backdrop for fights), `weather=`, `flags=home` (a safe
place), `enter=SCRIPT` (runs on arrival), `been=NAME` (remembers the visit, for the coach), `order=`, `x2` (every character is two squares
wide and high: for open country), `pad` (short rows carry on to the edge).

### The picture

| | |
|---|---|
| `.` ground, `:` path, `^` other ground | `,` long grass, `*` flowers, `'` shells or cracks |
| `#` wall, space: nothing there | `!` looks like ground, can't be walked on |
| `~` water, `-` boards, `=` asphalt, `_` paving, `%` sand | `+` ice (you slide), `> < { }` belts, `@` glow |
| small letters: trees, furniture | see the theme in NAMES.md |
| capitals, digits, `$&?/()[]\|` | markers, explained under the `--` |

**One marker is one square**, however big the thing is. It's the front left corner: the thing takes up the squares to the right and
behind (above) it, so leave them as `.`. For a building, it's the square with the door, and the building fits itself around it. Sizes
are in NAMES.md. Only exits and things to step on are drawn as an area, in one solid rectangle. If a person's letter is there several
times, one of them stands on each.

`let c = NAME [on GROUND]` gives a character a new meaning on this map. Ground under things follows its surroundings.

### What the markers mean

| Line | Means |
|---|---|
| `M npc person [dir] [move] ["Name"] [hidden] [behind]` | `move`: `still`, `look` (turns now and then), `wander`, `fixed` (never turns to you). `hidden`: only when a script says `show`. `behind`: meant to be half out of sight, or the build refuses |
| `M stoush person dir TEAM "Name" : before \|\| after` | Somebody who'd like a friendly fight |
| `M sign`, `M look [object]`, `M obj object` | Something to read; something to look at; just scenery |
| `M prop object` | Scenery one square wide that can come and go |
| `M thing object if a..b` | Scenery of any size that comes and goes with the story (steps only) |
| `M trig`, `M block` | Starts when stepped on; the same, and bars the way |
| `M item part:MODEL.slot` | Also `scrap:5`, `money:50`, `key:ID`, `opal:ID` |
| `M stray TEAM` | A wild Cobber that wanders and can be dodged |
| `M door building map/M` | A building with a working door. Without a place it's locked. `door stairs map/M` is a way up |
| `M exit map/M` | The edge of the map. The way back is made by itself |
| `M spot` | A place for scripts to talk about |
| `M link map/M [scene]` | Tells the arrow that somebody here takes you there; the build checks that they do, on every step. `scene`: the story takes you by itself, and the arrow leaves it alone |

After any of them: `if ...` conditions, then either ` -> SCRIPT` or ` : what they say`, not both. In a spoken line, ` || step_id: ...` and
` || +flag: ...` are what they say later on; the last one that's true wins.

Conditions: `a..b` from step a until step b begins, `a..`, `..b`, `=a` only then, `+flag`, `-flag` (one of each at most).

### When the land changes

`alt STEP from>to ... [weather=] [music=] [bloom=9]`: from that step on, ground and things are swapped, and flowers come up. That's how the
creek runs and the desert blooms.

## What the check catches

Unknown names, missing `end`s, text that's too long, places nobody can get to, people inside walls or hidden behind roofs and treetops,
teams and scripts that nothing starts, markers that mean nothing, quest steps the arrow can't reach.

Limits: 255 maps (counting changed versions), 250 steps, 760 flags, 64×64 squares and 120 things to a map, 24 people at once and 11
different sprites among them, 16 parts to a shop.

What it can't see: whether a scene is well staged. Take a picture: `python3 tools/shots.py out.png "pelican/M,c2_wait | a30 | 60@20+60"`.

## Habits that saved time

- Write one scene, `--check`, look at it with `tools/shots.py`, then the next.
- Look a marker up in `build/index.txt` before using it from another file. The same letter means something else on every map.
- Keep people two rows above a line of trees: the crowns hide them.
- After anything that moves the story, `python3 tests/play.py --story 1,2 --explorer 1,2,3` plays the whole game five times in three seconds.
