# Making the next game

What making *Cobbers: Opalheart* taught, measured from the log of the work, and what was changed so that the next game doesn't pay for it
again.

## Start here

```
sh tools/setup.sh                                     what has to be installed (half a minute on a new machine)
python3 tools/new_game.py ../mygame TITLE "SUBTITLE"  engine, tools, tests, guides, and a small game to change
cd ../mygame && make && make check                    the first build draws everything (under a minute), then it's 3 s
```

The small game (two chapters, five maps) is playable from the title screen to the credits, and passes every test. Everything in it is an
example: change it bit by bit, and run the check as you go.

| Carries over as it is | Yours to replace, or to use as a library |
|---|---|
| The engine, the compiler, the web page, the self-player, all the tests | `story/`, `maps/`, `game.txt` |
| The drawing kit: shapes, robot parts, ground, font, effects | Robots `tools/models.py`, people `people.py`, things `objs.py`, pictures `scenes.py` |
| The synthesiser | Songs and sounds `music.py` |

## An order of work that wastes less

1. **Write the target down first**: how many hours, how many chapters, what people disliked about the game it's modelled on, with links.
2. **Make chapter 1 completely**: maps, talk, fights, shop, the first boss. Look at every scene.
3. **Measure chapter 1 before writing chapter 2.** All of these multiply: `tests/play.py --human 1` (hours), `tests/balance.py`,
   `tests/flicker.py`, `make check`. Put the file on a real phone now, not at the end.
4. **Then a chapter at a time**, commit each: story, map, `--check`, `view.py`, `shots.py`, eight seeds.
   If side stories are planned, give their people a place on the maps from the start.
5. **Every third chapter**, `make check` and the hours again. Compare with the target while there's still room.
6. **Release**: `tests/flicker.py --whole`, `tools/build.py --check --release` (from then on, saves have to keep working), then the README, with
   numbers that a test printed.

## Where the time went

About six and a half hours of work in 1,300 steps. Sorted by what each step said it was doing, so read it as roughly right.

| | Steps | Minutes | Why | What's different now |
|---|---|---|---|---|
| Reading things again | 506 | 112 (28%) | Working memory ran out 17 times; afterwards the rules had to be found in the source again. The compiler was opened 94 times | `CLAUDE.md` loads by itself; `LANGUAGE.md` has the rules, `NAMES.md` every name, `build/index.txt` everything that exists. The build writes the last two, and fails if the guide leaves a word out |
| Writing new things | 114 | 102 (26%) | About two fifths of all the text written was engine, compiler, tests and drawing kit | `new_game.py` starts with all of that |
| Testing and measuring | 132 | 60 (15%) | One test after the other; five commands took over a minute, 47 over 20 seconds | `make check` runs them side by side: about a minute for this game, 35 s for the small one |
| Looking at pictures | 265 | 51 (13%) | One scene at a time, often from the wrong spot | `shots.py` takes places by name and many scenes at once, `view.py` whole maps, `look.py` anything by name |
| Repairing | 111 | 35 (9%) | Letters that were taken, people behind trees, scripts that led nowhere | The check refuses them. It spoke up 423 times, before anyone had to see it on a screen |
| The rest | 174 | 32 (9%) | | |

## Mistakes, and what stops each one now

| What happened | What it cost | Now |
|---|---|---|
| The length was first measured when all 13 chapters were written | Two chapters, five side stories and eight shows had to be fitted into finished maps | Step 3 above |
| "Nothing flashes" went into the README from memory. It wasn't true | Half an hour of redoing the fights, about nine rounds of it | `tests/flicker.py`, from the first fight on |
| Three self-played games were fine, 8 to 24 of them found real bugs | Found in the last hour | `make check` plays the whole game 23 times, and every show |
| A map viewer was written twice: the first one had been forgotten | Some minutes, and merging them | Every helper is in `tools/`, listed in the README, and explains itself in its first lines |
| A test was run on an old program, because the build before it had failed | Wrong conclusions | Tests build first, and stop if that fails |
| Something was committed before everything was tested | A second commit to repair it | One command, one minute, so there's no excuse |
| A stored picture was out of date: a new game had the old game's title | Found by looking, after every test had passed | `tests/fresh.py` draws a sample again from nothing |
| One new flag in an early chapter would have given old saves the wrong memories | Nothing yet, found in time | `saves.txt`, and the build refuses |
| The first build drew everything that stands on maps on one core | 47 s of 102 | 69 s altogether |
| People walked through walls and stood in furniture, in about 75 scenes. Three never turned up at all | The first person to play it saw it in the first minute | People find their own way round things, and the self-player reports anybody who goes through something or isn't there when a scene needs them |
| An odd job was given before there was any way to do it, and nothing said so | The same person, the same minute | `job` says who to see at each step and from when. The explorer does every job as soon as it's given |
| Two odd jobs couldn't be finished by anybody who left them too long: the person had gone away, the sheep weren't there any more. In five places the arrow led to a lift that had gone | Found by going on from old saves, after 17 self-played games a round had seen nothing | Players who leave every job till later, and players who go on from saves of every chapter and every release. The build refuses a job nobody is left to take, and an arrow that leads to nobody |
| The first fight was explained in four boxes of talk, beforehand. In the fight a message was gone in a fifth of a second | "A bit unintuitive" | Tips in the fight, when they matter; messages stay for as long as they take to read; two players who fight through the lists |

## Working habits

- Ask for several things in one go. Every request carries the whole conversation with it (about 240,000 tokens each time, here), so ten
  small questions cost nearly ten times as much as one with ten parts.
- Print the lines you need, not the file.
- Write to the guide, not to memory: when a rule has to be looked up in the source, put it in `LANGUAGE.md` the same minute. The small
  game was written from the guide; that showed three gaps in it, and they're filled.
- A test can be right and the game still look wrong. Look at it.
- Watch the first ten minutes as somebody who knows nothing: `shots.py -d` leaves out every picture that says nothing new. Everything
  the first player complained about was in those ten minutes, and 17 self-played games a round had never mentioned it. They all played the same way.

## Still not done by any of this

- Nobody has played the whole game by hand. A computer player says that it can be finished, not that it's fun. Put the first chapter in
  front of somebody before writing the second.
- It hasn't been on a real phone or a real Game Boy Advance. Somebody who has one should try it early next time, not last.
