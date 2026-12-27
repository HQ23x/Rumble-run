# Rumble Run: results for brief V3 (test 34)

Branch `pacing-v3`, from `main` at `67e6449`. **Not merged, not published.** Projectiles (`fair.js`) and crushers (`crush.js`) were not edited or assessed.

| | Commit | Preview |
|---|---|---|
| Baseline: measurement only, no rendering change | `1730b99` | [phone test](https://raw.githack.com/HQ23x/Rumble-run/1730b99e224916891a165d118b6f8887fe8cba7c/test.html?bench) |
| Candidate: all fixes | `ba2c37b` | [phone test](https://raw.githack.com/HQ23x/Rumble-run/ba2c37bfba60e96987e3799533afcbaba9e9bb8b/test.html?bench) · [play](https://raw.githack.com/HQ23x/Rumble-run/ba2c37bfba60e96987e3799533afcbaba9e9bb8b/test.html) · [play with readout](https://raw.githack.com/HQ23x/Rumble-run/ba2c37bfba60e96987e3799533afcbaba9e9bb8b/test.html?fps) |

**Physical iPhone results: pending.** Nothing below is an iPhone speed. All checks ran in software Chromium with touch emulation.

## The seven findings

| # | Finding | Result | Change | Evidence |
|---|---|---|---|---|
| 1 | List shows zero stars | Fixed | One accessor reads the save in memory; no migration. World total enlarged, fade at the cut-off card | 9 of 9: new, partial, improved, reload, reset, stage win, boss win, map and list equal. Wins were scripted through `Game.win` |
| 2 | FPS sampler | Fixed | Rolling window and full-attempt histogram cleared together; attempt number changes on same-stage retry; first interval after pause, hide or load left out; stalls of 1 s or more listed separately | 10 of 10 unit tests, including the brief's case (25 fps, 40 ms) |
| 3 | Recovery stuck after retries | Fixed | Automatic and manual recovery separated; Try again and Back to title at the limit; count resets after 60 s healthy; no reload loop with blocked storage | 11 of 11: losses 1 to 4, retry, title, hidden tab, blocked storage. Retry restarts the stage, not the checkpoint, and says so |
| 4 | Ultra degrades and stays there | Fixed | Manual presets are now fixed. Only Auto adapts, and it climbs back one step at a time with growing waits. The memory guard still applies to all | 11 of 11: Auto, Ultra, Low, Auto; slow then light; rotation; saved 1.25 returns as 1.25 |
| 5 | Second tab read as a crash | Fixed | Each page keeps its own mark and answers others; test and speed-test pages keep separate marks; the reason is printed in reports | 8 of 8: three extra tabs give no alarm; a cut-off session is detected |
| 6 | Speed test changes the game | Fixed | Writes stay in temporary memory; bounded 90 s load wait; everything restored on success, cancel, stalled load and error; exit to the normal address | 7 of 7, with and without the story marker |
| 7 | Regression ledger | See below | | |

## Frame pacing: one cause found and reduced

Shaders were still being built, and data sent to the graphics chip, after the loading card had gone. The counts do not depend on the device. Their cost on an iPhone is **not yet measured**.

| After the stage is on screen | Baseline | Candidate |
|---|---|---|
| 4-3, shaders built in the first 60 m | 11 | 3 |
| 1-1, shaders built in the first 60 m | 10 | 2 |
| 4-3, shaders built in the first 130 m | 20 | 7 (3 belong to effects left out of scope or first use) |
| 4-3, largest first-frame upload | 6.2 MB | none over 0.25 MB |
| Average stage load, 36 stages, same machine | 4.5 s | 4.4 s |

Birds, small animals, the scarf, dust and stars were created on the first frames of play and repainted moments later. That now happens behind the loading card. The picture is unchanged.

**Still there:** uploads of 0.3 to 0.8 MB in 4-3 at 218, 344, 372, 582 and 584 m. Left alone because nothing yet shows they cause a slow frame.

## Regression ledger

| Item | Status |
|---|---|
| 002 reset, 003 paused input, 006 touch, 007 controller | Passed in emulation. Physical controller unplug untested |
| 004 loading | Passed for normal loads. Cold cache with failed or delayed assets not repeated |
| 008 Ultra | Passed (finding 4) |
| 009 memory | Passed in emulation: 10 restarts, 5 stages, boss and return, twice. 314 shapes, 68 textures and 307 MB of script memory both times |
| 011 recovery | Passed in emulation. Real device untested |
| 014 opening | Rumble's face stayed clear of the bars in all three beats sampled. The cut-off frame did not reproduce, so the scene was not changed |
| 015 saves | Passed, 14 of 14 |
| 016 hidden drawing | Title and settings: 0 scene draws in 10 s. Pause: 6 |
| 001, 005, 010, 012, 013, 017 | **Not retested in this pass**, except that T-1 to T-3 load without errors |

## Coverage

- **Scripted:** all 36 stages load without errors. All 9 bosses: phases, player death, defeat, exit.
- **Robot, no enemy damage:** 1-1, 1-3, 2-1, 3-2, 4-3, 5-3, 7-2 and 8-3 finished; 1-3 needed one assist. **1-2 was not finished:** it stuck at the vines from 243 m, which also happened on one of two test 33 runs.
- **Human:** none. Still needed: 1-2, 1-3, 8-1, 8-2, T-2 and T-3. The old 5-3 stall was not reproduced or specifically chased.

## Phone test

1. Open the baseline phone test, tap **Start**, wait about five minutes, tap **Copy report**.
2. Do the same with the candidate.
3. Repeat, alternating, three times each if possible. Same power mode and orientation.

It is a guided run: Rumble is carried along the same route at the same speed in both builds, so the pictures match. It reports each requested stretch separately. It does not test touch or difficulty.

- `?bench=long`: 16 minutes, first against last five minutes.
- `?bench=parts`: the old standing-still test.
- `?fps&trace`: frame-by-frame trace, downloadable as CSV. The readout costs about 0.5 ms a frame on the test machine; trace on and off measured the same.

## Repeat the checks

```
node tools/test/diag.js
node tools/test/save.js
python3 tools/test/browser/v3.py stars     # or recover, presets, tabs
```

The speed-test isolation, robot, boss and memory scripts are not in the repository.

## Changed files

`diag.js`, `gfx.js`, `stream.js`, `test.html`, `foes.js` and `life.js` (one line each), `tools/golive.py` (build label), `tools/test/diag.js`, `tools/test/browser/v3.py`, plus the generated `index.html` and `live/`.

## Rollback

Nothing is live. After a merge, revert that merge commit; the previous live version is `67e6449`. The save format is unchanged.
