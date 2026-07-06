# punymortals - The Game That Gets Better Every Day

You are the puny mortal. Grok is God. Every "day" God creates a new world. Explore, solve, survive — your play shapes what comes next.

## Quick Start
```bash
pip install pygame
python mortals_trial.py
```

## Current Version: Day 5 (v0.5)

### Divine Decree — Day 5
> *"You could see the treasures but not touch them — I had nailed offerings to walls and drowned them in water. Forgive the architecture. Every object now sits where your feet can reach. Stand beside it and press E. Press ? if you're lost. Seed: 419."*

### What was broken in Day 4 (now fixed)
- **Altar was on a wall tile** — impossible to interact
- **Items on water, stumps, and walls** — visible but unreachable
- **Had to stand exactly on an object** — now works from adjacent tile too
- **Puzzle clues too cryptic** — bedroll now says *take lights to moss altar*; **?** gives step-by-step hints

### Controls
| Key | Action |
|-----|--------|
| **WASD** | Move |
| **E** | Interact (works when standing next to object — gold highlight) |
| **L** | Look around (shows distance) |
| **?** | Hint (escalating clues) |
| **I** / **J** | Inventory / Journal |
| **R** | Restart | **Q** | Quit |

### How to solve (v0.5)
1. **Examine bedroll** (beside your start) — learn about three lights
2. **Find three items:** pale pebble, twisted root, glass shard in ash
   - Examine **cold firepit** (west path), then **E** again beside the shard
3. **Walk north** to moss shrine (gold dot on path)
4. **Stand at altar**, press **E** three times (once per item)
5. **Walk north** through the opened gate to win

HUD tracks: `Lights 0/3` and `Altar 0/3`

### Variation each run
- Pebble and root swap between grove and shrine
- Cottage may appear (extra charcoal hint on wall)

### Play History
- Days 1–3: ecosystem sim
- Day 4: awakening (broken placements — see `play_log_day4.jsonl`)
- Day 5+: fixed exploration puzzle