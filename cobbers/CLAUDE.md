# Notes for working in this folder

A GBA-style role-playing game made from plain text. One C engine, three builds: ROM, web page, and a desktop version that plays
itself. The name is in `game.txt`. README.md is for players, docs/DESIGN.md has the world and the story.

On a new machine: `sh tools/setup.sh`.

## Look here first, not in the source

| To know | Read |
|---|---|
| How to write a scene, a map, a fight, a job | `docs/LANGUAGE.md` (the build fails if a word is missing from it) |
| Which people, robots, things, songs, pictures, themes exist | `docs/NAMES.md` |
| Who stands where, what starts a script, where a flag is set, which marker letter is taken | `grep WORD build/index.txt` after a check |
| How to start another game, and what took the time in this one | `docs/PLAYBOOK.md` |
| What a test or tool takes | its first lines; `tests/check.py` lists the tests |

`tools/content.py` (the compiler) and `src/battle.c` are long. Search them for the one thing you need.

## The loop

```
python3 tools/build.py --check                            after every scene (1.5 s): names, width, reach, hidden people
python3 tools/view.py OUT.png MAP                         the whole map, with everybody on it
python3 tools/shots.py OUT.png "MAP/Marker,step | a30"    the scene as it plays. Look at every new one
python3 tools/shots.py OUT.png -d "fight TEAM | a130 | 40@60+60"   straight into a fight, only the pictures that say something new
python3 tests/play.py --story 1,2 --explorer 1,2 --late 1,2   the whole game six times (4 s)
make -s check                                             before every commit (about a minute). Logs in build/logs
```

More, when it matters: `tests/balance.py` (how often each fight is won; `--tune`), `tests/rings.py` (the shows),
`tests/play.py --human 1` (hours of play), `tests/flicker.py` after touching anything that moves in a fight (a minute;
`--whole` takes six, before a release), `tests/fullplay.py 400000 DIR` (a picture at every step).

## Where things are

- `story/`, `maps/`: read in name order. `tools/`: `content.py` compiles them, `build.py` puts everything in the ROM,
  `models` `people` `objs` `scenes` `music` hold what's drawn and played, `sdf` `parts` `tiles` `font` `fx` draw it.
- `src/`: `world` walking, `script` scenes, `battle` fights, `menu` menus and saves, `ring` shows, `autopilot` the self-player,
  `ppu` the GBA's picture unit in software, `plat_pc` and `plat_web` the other two platforms. `src/gen/` is written by the build.
- Pictures are kept in `build/cache` (`COB_CACHE` puts it somewhere else) and drawn again only when their code changes.
  The first build draws everything (about a minute on four cores); after that it's seconds.

## Rules that aren't obvious

- **Saves.** They hold numbers that come from the order of names in the story. `saves.txt` keeps the released order: new flags and
  maps are fine anywhere, new steps, keepsakes, robots, opals and shows only after the others. The build says so if it goes wrong.
  After a release, run `python3 tools/build.py --check --release`, then `python3 tests/play.py --story 1 --explorer 1 --pack
  tests/saves/N.sav`, and commit both. Every later version is made to play on from those saves (`--resume`).
- **Many seeds, and different habits.** Three runs of the self-player passed while 8 to 24 of them found real bugs. All of those did
  every job the moment it was given. Going on from old saves showed two jobs that can't be done late, so now some leave them (`--late`).
- **What the self-player reports** besides getting stuck: people who walk through things or are missing from their own scene, odd jobs
  that can't be finished, and words that don't fit. `--tapper` and `--fumbler` fight through the lists; the others use auto-battle.
- **A shared picture cache can hide a mistake.** `tests/fresh.py` draws a sample again from nothing.
- **Don't write numbers from memory** (length, counts, safety) into a document. Each has a test that prints it.
- No light or colour effect without `tests/flicker.py`. The limit and how it is measured are in `src/plat_pc.c`.
- Everything is original: no names, looks, sounds or words from other games, brands or real people.
- `make clean` throws the picture cache away. There's rarely a reason to.
