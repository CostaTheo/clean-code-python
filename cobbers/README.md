# Cobbers: Opalheart

A complete role-playing game for the Game Boy Advance, set in a sunburnt island
state a lot like Australia. You wake a Cobber, a machine mate with an opal for a
mind. You build it from spare parts, take it to every country show between your
town and the sea that went missing, and find out why it knows a song that nobody
taught it.

It is the same *kind* of game as Medabots: three-a-side robot fights, parts you
can swap, a part as the prize. Everything in it was made for this project: name,
world, cast, robots, art, maps, text and music. It has no connection with the
owners of Medabots.

![The title screen, two towns, a stoush, the workshop, and the roof of a moving train](docs/shots.png)

## Play it

| On | With | How |
|---|---|---|
| iPhone, iPad | [Delta](https://apps.apple.com/app/id1048524688), free | Save `cobbers-opalheart.gba` to Files. In Delta, tap **+**, **Files**, then the game ([guide with pictures](https://www.macstories.net/stories/how-to-load-your-game-boy-games-onto-the-iphone-to-play-in-the-delta-emulator/)) |
| Android | [Lemuroid](https://play.google.com/store/apps/details?id=com.swordfish.lemuroid), free, no ads | Put the file in a folder and choose that folder when Lemuroid asks |
| Computer | [mGBA](https://mgba.io/downloads.html), free | File, Load ROM |
| Anything with a browser | `cobbers-opalheart.html` | The whole game in one page, with touch buttons. Open it from a web address or on a computer; phones often refuse to run a page opened from their own files |

Both files are in [`dist/`](dist). Saves move between the two versions: the page
can write and read the same `.sav` files an emulator uses.

## Buttons

| | Walking around | In a stoush |
|---|---|---|
| A | Talk, look, yes | Choose |
| B | Back; hold to run | Back |
| START | Menu: workshop, almanac, quest, save, options | Speed, auto-battle, retreat |
| SELECT | What to do next, and odd jobs you can follow | How to fight, on three short pages |
| L | Hold to skip through talk | |
| R | Guide arrow on or off | |

**Flashing.** Measured, not promised: a test plays seven whole games, at all
three battle speeds, with START, Options, Reduce flashing on and off, and checks
every frame against the web's
[limit](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html)
of three flashes a second. In 8.4 million frames it found none over the limit.
That's for the web page (never drawn larger than four times) or a phone. Much
larger screens weren't measured: there, use 1x speed and Reduce flashing. This is
a check by a computer and not medical advice.

## What is in it

- 15 chapters, then five side stories, one for each of your mates
- 52 Cobbers, 208 parts, any part on any Cobber
- Eight towns with a show each; three ribbons at every show
- 20 odd jobs, a fighting club with four cups, a ladder of legends, a secret or two
- One cartridge. You pick one of three partners, and lose no part of the story for it

**How long it takes.** A computer player, slowed to a person's pace (about 200
words a minute and five seconds for each battle order), needs about 6 hours for
the main story, 11 when it stops to talk to people and do the odd jobs, and
about 12½ for everything. No person has timed it yet.

For comparison, Medabots players report very different times: 12 hours on average
at [Backloggd](https://backloggd.com/games/medabots-rokusho/), about 30 the first
time through at [Nintendo Life](https://www.nintendolife.com/reviews/wiiu-eshop/medabots_metabee_and_rokusho_gba),
which adds that over half of that is random battles, and about 45 in two
GameFAQs polls ([Metabee](https://gamefaqs.gamespot.com/gba/915188-medabots-metabee/answers/1-how-long-does-it-take-to-beat-this-game),
[Rokusho](https://gamefaqs.gamespot.com/gba/915189-medabots-rokusho/answers/1-how-long-does-it-take-to-beat-this-game)).
So this game is about as long as the first figure, and much shorter than the last.

## What players said about Medabots, and what this game does

| Players said | Here |
|---|---|
| You can't choose which part to hit, so wins and losses feel like luck ([Nintendo Life](https://www.nintendolife.com/reviews/wiiu-eshop/medabots_metabee_and_rokusho_gba), [Backloggd](https://backloggd.com/reviews/everyone/eternity/liked/medabots-metabee/)) | You always choose who to hit and which part of them. The list shows the chance of hitting, the damage, and what breaking that part does for you |
| Break the leader's head and it's over, and you can't aim for it, so quick wins are mostly luck ([Nintendo Life](https://www.nintendolife.com/reviews/wiiu-eshop/medabots_metabee_and_rokusho_gba)) | A head's locked until another part of that Cobber has broken. Then you can go for it |
| A fight every three or four steps, even in towns ([GameFAQs](https://gamefaqs.gamespot.com/gba/915189-medabots-rokusho/reviews/114177), [Nintendo Life](https://www.nintendolife.com/reviews/wiiu-eshop/medabots_metabee_and_rokusho_gba)) | No random fights at all. Strays walk about in the open, and you can walk around them |
| You can't run without a special item ([GameFAQs](https://gamefaqs.gamespot.com/gba/915189-medabots-rokusho/reviews/101869)) | You can retreat from any fight the story doesn't need |
| Fights take up to three minutes, and there are hundreds ([GameFAQs](https://gamefaqs.gamespot.com/gba/915189-medabots-rokusho/reviews/114177), [one player counted 459](https://backloggd.com/u/Conger_Conger/review/3969538)) | Three speeds and auto-battle, and about 60 fights in the main story |
| Losing costs you a part, and prizes are pure chance (same reviews) | Losing costs nothing: try again, change parts, or ask for a fair go and the foes ease off. When you win, you pick the prize from up to three parts |
| Two cartridges with the same story ([MobyGames](https://www.mobygames.com/game/75151/medabots-rokusho/)) | One game, three partners |
| Praised: building your own robot out of parts | Still the heart of it, and you can tune a favourite part so that it lasts all game |

## Known limits

- A computer player has finished it from New Game to the last step, on the real
  ROM in the mGBA core and on the web version's engine. The page itself was
  tested in desktop Chromium, as a desktop and pretending to be a phone. Nobody
  has tried it on a real phone, in Delta or Lemuroid, or on a real Game Boy
  Advance, and no person has played it through.
- A real Game Boy Advance checks for a logo in the file's header that only its
  owner can supply, so that part is blank. mGBA doesn't mind. For a flash cart,
  run the free tool `gbafix` over the file first
  ([what it does and why](https://felixjones.github.io/gba-tutorial/02_setup/real-gba.html)).
- The licence file in the top folder of this repository came with the Python
  guide it was forked from. No licence has been chosen for the game.

## Work on it

```
sh tools/setup.sh   installs what it needs, on Ubuntu or Debian
make                the ROM (the first time it draws every picture: about a minute)
make web            the web page
make check          builds everything, runs every test side by side (about a minute)
```

| Folder | What |
|---|---|
| `story/`, `maps/` | The whole game in plain text. [How to write it](docs/LANGUAGE.md), [every name you can use](docs/NAMES.md) |
| `tools/` | Draws every picture, plays every note, compiles the text |
| `src/` | The engine, in C. The same code runs on the GBA, the desktop and the web |
| `tests/` | A computer player that finishes the game, and the checks around it |
| `starter/` | A small game to begin another one from |
| `docs/` | [The design](docs/DESIGN.md) (gives the ending away), and [how to make another game](docs/PLAYBOOK.md) with all this |

Handy while writing:

```
python3 tools/build.py --check                     read all the text and complain (1½ s)
grep coach build/index.txt                         who is where, and which script they start
python3 tools/view.py out.png bay pop_shed/Q       look at maps, or at one spot
python3 tools/look.py out.png mum cassius bigtap   look at anybody or anything, by name
python3 tools/move.py bay 'C>37,9' 'Z>36,10'       move people on a map
python3 tools/shots.py out.png "bay/C | a30 | 90"  photograph any scene, at any point in the story
python3 tests/play.py --story 1,2 --explorer 1,2   play the whole game a few times (3 s)
python3 tests/balance.py                           how often each fight is won
python3 tools/new_game.py ../mygame TITLE "SUB"     start another game with the same engine
```
