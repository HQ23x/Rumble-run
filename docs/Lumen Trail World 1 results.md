# Rumble Run: The Lumen Trail, World 1 (test 38)

Branch `living-village`. **Not merged, not published.** `index.html`, `live/`, `fair.js` and `crush.js` are identical to `main`.

**Base:** `main` at `d58fb71` (test 36: holds `pacing-v3` and the verified test 34 fixes) plus `3e2c1ef` (test 37: the pink haze fix in 4-3).

## What is playable
Play, opening, 1-1, results, Next Stage / Visit Village / Replay, village, scarf, Continue, 1-2, 1-3, Thornback, first Heart, World 2.

- **Test as a new player:** add `?fresh` to the address. It uses its own save. `?fresh=reset` starts it over.
- **Open every stage (test page only):** add `?unlock`. It opens stages, it does not finish them.

## Three-minute walkthrough
1. Open with `?fresh`, tap Play. Watch the Hearts blow away, or tap to skip.
2. In 1-1, follow the small tracks off the wide clearing at about 350 m, before the river splits. Pip is there.
3. Finish. The results name Pip only if he was found. Tap Visit Village.
4. Walk to Pip, then Scarves: tap a colour to see it, buy it once you have the apples.
5. Open the Book, then tap Play 1-2.
6. To see the first Heart without playing 1-2 and 1-3: add `?fresh&unlock`, beat Thornback, tap Bring it home.

## Objectives

| Stage | Star 1 | Star 2 | Star 3 | Friend | Hint |
|---|---|---|---|---|---|
| 1-1 | Reach the gate | 80% of the apples on your path | Path behind the waterfall | Pip | Tracks off the wide clearing before the river splits |
| 1-2 | Reach the gate | 3 marked springs in a row | Treetop lookout | Hazel | Tall stumps before the last vines |
| 1-3 | Reach the gate | 3 water wheels | 5 paw marks in one crossing | Ollie | Left where the river paths meet |
| 1-B | Beat Thornback | No damage | Before his 9th charge | none | none |

Stars are kept for good and can come from different runs. Friends are counted apart from stars.

### Substitutions
| Brief | Built | Why |
|---|---|---|
| Thornback in three attack cycles | Before his 9th charge | He has 6 health and loses 1 per stun, so three cannot be done |
| Marked bridge without falling | Step on all 5 marks in one crossing, a fall starts it over | Shows on screen what counts |
| 80% of 1-1 apples | 80% of what one river side can reach (173 of 216) | The stage holds 237, but the river splits and nobody can pass both sides |

### Reached by real movement
Steered input with the game's own movement and collision, enemies' damage not judged: Pip and back, waterfall path, three springs, Hazel, lookout, three wheels, Ollie, five bridge marks. No falls. The vines at 236 to 259 m in 1-2 were crossed 4 times out of 4, and both 1-2 extras come before them. **Thornback's two feats were not reached by a player or robot**, only their counting was tested.

## Apples and scarves
One pass holds up to 216 (1-1), 123 (1-2) and 118 (1-3) apples. Scarves cost 120, 220 and 350, red is free, gold is for both golden apples of World 1. Colour only. An animal's rescue never costs apples.

## Saves
- New data sits in `save.prog` with a version number. The old fields keep their shape.
- An existing player's save is copied aside before the first change (`.before-village`), and every stage stays open. No rescue or win is invented.
- A win is stored before any animation, once per run.
- **Rollback, tested:** the previous build opened a new save, won 1-3 and saved. Going forward again kept Pip, apples, scarf and the 1-3 win. To roll back, use the base commit. Nothing on the live game has to be undone.

## Test results
All in software Chromium with touch emulation.

| Check | Result |
|---|---|
| `node tools/test/progress.js`, `node tools/test/save.js` | Pass |
| `village.py new`: the whole World 1 loop | 38 of 38 |
| `village.py old`: existing player | 7 of 7 |
| `village.py robust`: pause, fall, restart, quit, rotation, background, blocked storage, damaged save, speed test page | 17 of 17 |
| `village.py memory`: ten village and stage round trips | Pass. From trip 3 to 9: 516 shapes, 68 textures, 116 shaders each time; script memory 211 to 212 MB |
| `v3.py stars, presets, tabs, recover`: older checks | Pass |
| Layout at 956 x 330 and 956 x 386 | Looked at: title, results, village, book, scarves |

In the scripted loop Rumble is placed next to things and the game does the rest.

## Drawing work against the base
Same points on the route, same settings, counted, not timed.

| Average | 1-1 base | 1-1 new | 4-3 base | 4-3 new |
|---|---|---|---|---|
| Triangles, main picture | 231,000 | 230,000 | 177,500 | 177,500 |
| Draw calls, main picture | 149 | 150 | 138 | 139 |
| Draw calls, shadows | 39 | 38 | 43 | 43 |

Shadow triangles in 1-1 vary from run to run with moving things, so they are not compared.

Village: 99,000 triangles and 61 calls at the start, 127,000 and 75 after the first Heart, 150,000 and 103 with all eight. It loads on first visit and is removed on leaving.

## iPhone speed (28 Dec 2026, `?bench`, one run per build, 956 x 330, Auto)

| | 1-1 test 37 | 1-1 test 38 | 1-1 test 39 | 4-3 test 37 | 4-3 test 38 | 4-3 test 39 |
|---|---|---|---|---|---|---|
| Average fps | 58.1 | 57.7 | 58.3 | 59.2 | 59.3 | 59.3 |
| Slowest 1% fps | 45.8 | 40.3 | 45.5 | 45.0 | 44.7 | 47.0 |
| Worst frame | 41 ms | 222 ms | 36 ms | 39 ms | 36 ms | 36 ms |
| Step-down at the end | 0 | 2 | 0 | 0 | 0 | 0 |

**Reading:** test 39 has the same stages as test 38 and matches test 37, so the slow 1-1 run of test 38 was most likely a one-off (heat or something in the background).

**Test 39:** the 222 ms frame came as smoothing went from 4x to 2x, which builds new picture buffers. Smoothing now changes only while a stage loads. While playing, sharpness may drop a little further instead (1.08, was 1.25). Checked by script (`v3.py presets`). The phone run ended at full quality with 4x smoothing in every slow frame listed, so it probably never got slow enough to need the new path. The village's speed on the phone is not measured.

## Not done
- **No human has played this build.** Difficulty, hint clarity and touch feel are open.
- iPhone speed of the village, and real Safari storage. Losing the picture (graphics reset) while in the village.
- Worlds 2 to 8: new objectives and friends. Those stages keep their old star rules. Their eight village changes exist and were looked at with scripted saves, not earned by play.
- Secret challenges at 9 and 12 stars, and more things to buy. The game does not mention them.
