import pygame
import json
import random
import textwrap
from datetime import datetime
from pathlib import Path

# Day 5 — fix unreachable objects; adjacent interact; clearer puzzle trail
CONFIG = {
    "version": "0.5",
    "day": 5,
    "rng_seed": 419,
    "tile_size": 32,
    "map_cols": 22,
    "map_rows": 14,
    "text_panel_h": 165,
    "interact_range": 1,
    "event_interval_ticks": 480,
    "event_chance": 0.45,
}

TILE_WALKABLE = {".", "_", "s"}
TILE_COLORS = {
    "#": (34, 60, 34),
    ".": (48, 92, 48),
    "_": (120, 100, 72),
    "~": (40, 90, 140),
    "o": (70, 55, 40),
    "s": (90, 90, 110),
    "g": (55, 55, 65),
}

LIGHT_ITEMS = {
    "moon_pebble": "pale light",
    "root_twist": "twisted root",
    "ember_glass": "sleeping spark",
}

pygame.init()
panel_h = CONFIG["text_panel_h"]
screen = pygame.display.set_mode(
    (CONFIG["map_cols"] * CONFIG["tile_size"], CONFIG["map_rows"] * CONFIG["tile_size"] + panel_h)
)
pygame.display.set_caption(f"The Awakening v{CONFIG['version']} — Day {CONFIG['day']}")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 22)
small_font = pygame.font.SysFont(None, 20)
log_path = Path("play_log.jsonl")

rng = random.Random(CONFIG["rng_seed"])
running = True
tick = 0
message = ""
message_timer = 0
show_inventory = False
show_journal = False
won = False
events_seen = set()
hint_level = 0

player = {"scene": "grove", "x": 11, "y": 11}
inventory = []
journal = []
flags = {"offerings": 0, "gate_open": False, "ember_revealed": False}
objects = {}
scenes = {}
world_variants = {}


def log_event(event_type, extra=None):
    entry = {
        "timestamp": datetime.now().isoformat(),
        "day": CONFIG["day"],
        "version": CONFIG["version"],
        "tick": tick,
        "event": event_type,
        "scene": player["scene"],
        "pos": [player["x"], player["y"]],
        "inventory": inventory.copy(),
        "flags": flags.copy(),
        "extra": extra or {},
    }
    with open(log_path, "a") as f:
        f.write(json.dumps(entry) + "\n")


def say(text, journal_entry=None):
    global message, message_timer
    message = text
    message_timer = 280
    if journal_entry and journal_entry not in journal:
        journal.append(journal_entry)
        log_event("journal_add", {"entry": journal_entry})


def tile_at(scene, x, y):
    if scene not in scenes:
        return "#"
    row = scenes[scene][y]
    return row[x] if 0 <= x < len(row) and 0 <= y < len(scenes[scene]) else "#"


def walkable(scene, x, y):
    return tile_at(scene, x, y) in TILE_WALKABLE


def add_object(obj_id, scene, x, y, kind, **meta):
    tile = tile_at(scene, x, y)
    if tile not in TILE_WALKABLE:
        raise ValueError(f"Object {obj_id} placed on blocked tile {tile!r} at {scene} ({x},{y})")
    objects[obj_id] = {"scene": scene, "x": x, "y": y, "kind": kind, "taken": False, **meta}


def build_world():
    global scenes, world_variants, player, inventory, journal, flags, won, events_seen, tick, message, hint_level

    rng.seed(CONFIG["rng_seed"])
    inventory = []
    journal = []
    flags = {"offerings": 0, "gate_open": False, "ember_revealed": False}
    won = False
    events_seen = set()
    hint_level = 0
    tick = 0
    message = ""
    objects.clear()

    world_variants = {
        "moon_in_shrine": rng.random() < 0.5,
        "has_cottage": rng.random() < 0.55,
        "wake_line": rng.choice(
            [
                "Cold ground. Pine smell. You don't remember falling asleep here.",
                "Your head throbs. Birdsong. This clearing wasn't in your plans.",
            ]
        ),
    }

    scenes = {
        "grove": [
            "######################",
            "#....................#",
            "#..o......~~......o..#",
            "#....................#",
            "#......####..........#",
            "#......#..#..........#",
            "#......#..#..........#",
            "#........_...........#",
            "#..o....._.....o.....#",
            "#........_...........#",
            "#...s.........s......#",
            "#....................#",
            "#........_...........#",
            "######################",
        ],
        "moss_shrine": [
            "######################",
            "#....................#",
            "#..o..............o..#",
            "#....................#",
            "#......####..........#",
            "#......#..#..........#",
            "#......#..#..........#",
            "#........_...........#",
            "#..~~...._....~~.....#",
            "#..~~...._....~~.....#",
            "#....................#",
            "#...s.........s......#",
            "#........_...........#",
            "######################",
        ],
        "ruin_gate": [
            "######################",
            "#gggggggggggggggggggg#",
            "#g..................g#",
            "#g......####........g#",
            "#g......#..#........g#",
            "#g......#..#........g#",
            "#g......####........g#",
            "#g..................g#",
            "#g...s..............g#",
            "#g..................g#",
            "#g..................g#",
            "#g..................g#",
            "#gggggggggggggggggggg#",
            "######################",
        ],
    }

    if world_variants["has_cottage"]:
        scenes["hearth"] = [
            "######################",
            "#....................#",
            "#..o..............o..#",
            "#....................#",
            "#......######........#",
            "#......#....#........#",
            "#......#....#........#",
            "#......######........#",
            "#....................#",
            "#...s.........s......#",
            "#....................#",
            "#....................#",
            "#........_...........#",
            "######################",
        ]

    player["scene"] = "grove"
    player["x"], player["y"] = 11, 11

    add_object("bedroll", "grove", 10, 10, "examine", label="bedroll")
    add_object("standing_stone", "grove", 5, 10, "examine", label="standing stone")
    add_object("mushroom_ring", "grove", 8, 2, "examine", label="mushroom ring")
    add_object("dead_fire", "grove", 5, 8, "examine", label="cold firepit")
    add_object("ember_glass", "grove", 6, 8, "take", item="ember_glass", hidden=True, label="glass shard")
    add_object("to_shrine", "grove", 11, 1, "exit", target="moss_shrine", tx=11, ty=12)

    if world_variants["moon_in_shrine"]:
        add_object("moon_pebble", "moss_shrine", 14, 2, "take", item="moon_pebble", label="pale pebble")
        add_object("root_twist", "grove", 16, 8, "take", item="root_twist", label="twisted root")
    else:
        add_object("moon_pebble", "grove", 16, 2, "take", item="moon_pebble", label="pale pebble")
        add_object("root_twist", "moss_shrine", 5, 10, "take", item="root_twist", label="twisted root")

    add_object("altar", "moss_shrine", 11, 5, "altar", label="moss altar")
    add_object("shrine_pool", "moss_shrine", 7, 8, "examine", label="shallow pool")
    add_object("to_grove_from_shrine", "moss_shrine", 11, 12, "exit", target="grove", tx=11, ty=2)
    add_object("to_gate", "moss_shrine", 11, 1, "exit", target="ruin_gate", tx=11, ty=10, locked=True)

    add_object("sealed_gate", "ruin_gate", 10, 5, "gate", label="iron gate")
    add_object("wall_inscription", "ruin_gate", 6, 8, "examine", label="inscription")
    add_object("to_shrine_from_gate", "ruin_gate", 11, 11, "exit", target="moss_shrine", tx=11, ty=2)

    if world_variants["has_cottage"]:
        add_object("to_hearth", "grove", 2, 11, "exit", target="hearth", tx=11, ty=11)
        add_object("charcoal_scrawl", "hearth", 7, 7, "examine", label="charcoal marks")
        add_object("to_grove_from_hearth", "hearth", 11, 12, "exit", target="grove", tx=2, ty=11)

    say(
        world_variants["wake_line"] + " Stand next to something glowing and press E to interact.",
        "I woke in a forest clearing with no memory of how I got there.",
    )
    log_event("world_generated", {"variants": world_variants})


def object_distance(obj):
    return abs(obj["x"] - player["x"]) + abs(obj["y"] - player["y"])


def nearby_objects(include_hidden=False):
    found = []
    for oid, obj in objects.items():
        if obj["scene"] != player["scene"] or obj.get("taken"):
            continue
        if obj.get("hidden") and not include_hidden:
            continue
        dist = object_distance(obj)
        if dist <= CONFIG["interact_range"]:
            found.append((dist, oid, obj))
    found.sort(key=lambda t: t[0])
    return found


def lights_collected():
    return sum(1 for item in LIGHT_ITEMS if item in inventory or item_was_offered(item))


def item_was_offered(item):
    return flags.get(f"offered_{item}", False)


def move_player(dx, dy):
    nx, ny = player["x"] + dx, player["y"] + dy
    if not walkable(player["scene"], nx, ny):
        say("Something blocks the way — trees, water, or stone.")
        return
    for _, _, obj in nearby_objects():
        if obj["x"] == nx and obj["y"] == ny and obj["kind"] == "exit":
            if obj.get("locked"):
                say("The path north is sealed until the shrine accepts its offerings.")
                log_event("exit_blocked", {"target": obj["target"]})
                return
            player["scene"] = obj["target"]
            player["x"], player["y"] = obj["tx"], obj["ty"]
            say(f"You pass into {obj['target'].replace('_', ' ')}.")
            log_event("scene_change", {"to": obj["target"]})
            on_enter_scene()
            return
    player["x"], player["y"] = nx, ny
    log_event("move", {"to": [nx, ny]})


def on_enter_scene():
    if player["scene"] == "moss_shrine":
        say(
            "Moss carpets ancient stone. A low altar sits ahead — three bowls wait.",
            "The moss shrine has an altar with three bowls.",
        )
    elif player["scene"] == "ruin_gate":
        say("A rusted gate. Three empty clasps. It watches without blinking.")


def interact():
    global won

    targets = nearby_objects(include_hidden=True)
    if not targets:
        say("Nothing to interact with nearby. Press L to look around.")
        log_event("interact_empty")
        return

    _, oid, obj = targets[0]
    kind = obj["kind"]

    if kind == "take":
        if obj.get("hidden"):
            obj["hidden"] = False
            say(f"You find a {obj['label']} in the ashes. Press E again to take it.")
            flags["ember_revealed"] = True
            return
        item = obj["item"]
        inventory.append(item)
        obj["taken"] = True
        say(f"You take the {obj['label']}. ({lights_collected()}/3 lights found)", f"Picked up {item}.")
        log_event("take", {"item": item, "object": oid})
        if lights_collected() == 3:
            say("All three lights in hand. The moss altar should know what to do.")

    elif kind == "examine":
        if oid == "bedroll":
            say(
                "A warm bedroll. A scrap reads: 'Three lights open the way — pale, twisted, sleeping spark. "
                "Leave them at the moss altar.'",
                "Riddle: three lights go to the moss altar.",
            )
        elif oid == "standing_stone":
            say(
                "Runes and three hollows: crescent, knot, flame. The shrine altar mirrors this.",
                "Standing stone shows moon, root, flame.",
            )
        elif oid == "mushroom_ring":
            say("A fairy ring of mushrooms. Soil inside is soft — something was taken long ago.")
        elif oid == "dead_fire":
            flags["ember_revealed"] = True
            objects["ember_glass"]["hidden"] = False
            say(
                "Cold ash. Something glints to the east — step beside it and press E to search.",
                "Ash hides a sleeping spark (ember).",
            )
        elif oid == "shrine_pool":
            say("Still water. Roots curl at the edge — one looks ready to pluck nearby.")
        elif oid == "charcoal_scrawl":
            say(
                "Charcoal on the wall: 'Pale stone in the open. Root at the shrine. Spark in the ash.'",
                "Hint: pebble outside, root at shrine, spark in ash.",
            )
        elif oid == "wall_inscription":
            if flags["gate_open"]:
                won = True
                say("The gate opens. Beyond, light — for now, enough.", "I opened the gate.")
                log_event("victory")
            else:
                say("Three empty clasps. Offer the lights at the altar first.")
        else:
            say(f"You study the {obj['label']}.")
        log_event("examine", {"object": oid})

    elif kind == "altar":
        if try_place_offering():
            return
        have = [LIGHT_ITEMS[i] for i in LIGHT_ITEMS if i in inventory]
        if have:
            say(f"Stand at the altar and press E with offerings in hand: {', '.join(have)}.")
        else:
            say("Three moss-lined bowls. Find the pale, twisted, and sleeping lights first.")
        log_event("altar_interact", {"offerings": flags["offerings"]})

    elif kind == "exit":
        if obj.get("locked") and not flags["gate_open"]:
            say("Sealed. Complete the altar offerings first.")
            log_event("exit_blocked", {"object": oid})
            return
        player["scene"] = obj["target"]
        player["x"], player["y"] = obj["tx"], obj["ty"]
        say(f"You move into {obj['target'].replace('_', ' ')}.")
        log_event("scene_change", {"to": obj["target"]})
        on_enter_scene()

    elif kind == "gate":
        if flags["gate_open"]:
            won = True
            say("The gate yields. Daylight beyond.", "Victory — the gate opened.")
            log_event("victory")
        else:
            say("Won't budge. Three offerings at the altar first.")


def try_place_offering():
    offering_map = {
        "moon_pebble": "pale light settles in a bowl",
        "root_twist": "the twisted root nestles into place",
        "ember_glass": "the shard warms; a spark wakes inside the glass",
    }
    for item in list(inventory):
        if item in offering_map and not flags.get(f"offered_{item}"):
            inventory.remove(item)
            flags[f"offered_{item}"] = True
            flags["offerings"] += 1
            say(
                f"Offering accepted — {offering_map[item]}. ({flags['offerings']}/3)",
                f"Placed offering: {item}.",
            )
            log_event("offering", {"item": item, "count": flags["offerings"]})
            if flags["offerings"] >= 3:
                flags["gate_open"] = True
                objects["to_gate"]["locked"] = False
                say(
                    "Stone grinds. The northern gate at the shrine opens.",
                    "All offerings placed. Gate opened.",
                )
            return True
    if inventory:
        say("Nothing in your pack fits the bowls. You need the three lights.")
    return False


def look_around():
    labels = []
    blocked = []
    for _, obj in objects.items():
        if obj["scene"] != player["scene"] or obj.get("taken") or obj.get("hidden"):
            continue
        dist = object_distance(obj)
        if dist > 5:
            continue
        name = obj.get("label", obj["kind"])
        if dist <= CONFIG["interact_range"]:
            labels.append(f"{name} (here — press E)")
        elif walkable(player["scene"], obj["x"], obj["y"]):
            labels.append(f"{name} ({dist} steps)")
        else:
            blocked.append(name)
    parts = []
    if labels:
        parts.append("Reachable: " + ", ".join(labels))
    if blocked:
        parts.append("Visible but blocked: " + ", ".join(blocked))
    say(parts[0] if parts else "Open ground. Paths lead north and outward.")
    if len(parts) > 1:
        say(parts[1])
    log_event("look")


def give_hint():
    global hint_level
    hints = [
        "Examine the bedroll beside you. It mentions three lights.",
        "Find pale pebble, twisted root, and ember in ash. Press L to scan.",
        "Walk north (up) to the moss shrine. Offer all three at the altar (E).",
        "After offerings, go north again through the gate to win.",
    ]
    if hint_level < len(hints):
        say(f"Hint: {hints[hint_level]}")
        hint_level += 1
    else:
        say("Hint: L=look, I=inventory, J=journal. All three lights on the altar, then north.")
    log_event("hint", {"level": hint_level})


def trigger_event(event_id, text, journal_entry=None):
    if event_id in events_seen:
        return
    events_seen.add(event_id)
    say(f"*{text}*", journal_entry)
    log_event("world_event", {"event_id": event_id})


def maybe_random_event():
    if rng.random() > CONFIG["event_chance"]:
        return
    pool = [
        ("fox_glance", "A fox crosses your path and vanishes.", None),
        ("leaf_whisper", "Wind whispers: 'The altar waits.'", None),
        ("ground_shiver", "The ground shivers briefly.", None),
    ]
    event_id, text, journal_entry = rng.choice(pool)
    trigger_event(event_id, text, journal_entry)


def draw_map():
    scene = player["scene"]
    for y, row in enumerate(scenes[scene]):
        for x, ch in enumerate(row):
            pygame.draw.rect(
                screen,
                TILE_COLORS.get(ch, (30, 30, 30)),
                (x * CONFIG["tile_size"], y * CONFIG["tile_size"], CONFIG["tile_size"], CONFIG["tile_size"]),
            )

    highlight = {oid for _, oid, _ in nearby_objects()}
    for oid, obj in objects.items():
        if obj["scene"] != scene or obj.get("taken") or obj.get("hidden"):
            continue
        ox = obj["x"] * CONFIG["tile_size"] + CONFIG["tile_size"] // 2
        oy = obj["y"] * CONFIG["tile_size"] + CONFIG["tile_size"] // 2
        if oid in highlight:
            pygame.draw.rect(
                screen,
                (255, 230, 120),
                (obj["x"] * CONFIG["tile_size"] + 4, obj["y"] * CONFIG["tile_size"] + 4, 24, 24),
                2,
            )
        color = (180, 160, 90) if obj["kind"] == "exit" and not obj.get("locked") else (220, 200, 120)
        if obj["kind"] == "exit" and obj.get("locked"):
            color = (120, 100, 80)
        pygame.draw.circle(screen, color, (ox, oy), 5)

    px = player["x"] * CONFIG["tile_size"] + CONFIG["tile_size"] // 2
    py = player["y"] * CONFIG["tile_size"] + CONFIG["tile_size"] // 2
    pygame.draw.circle(screen, (255, 240, 200), (px, py), 10)
    pygame.draw.circle(screen, (40, 40, 40), (px, py), 10, 2)


def draw_panel():
    map_h = CONFIG["map_rows"] * CONFIG["tile_size"]
    pygame.draw.rect(screen, (18, 18, 24), (0, map_h, screen.get_width(), panel_h))

    lights = lights_collected()
    header = (
        f"Day {CONFIG['day']} | {player['scene'].replace('_', ' ')} | "
        f"Lights {lights}/3 | Altar {flags['offerings']}/3"
    )
    screen.blit(small_font.render(header, True, (180, 180, 200)), (10, map_h + 8))

    lines = textwrap.wrap(message or "...", width=90)[:5]
    for i, line in enumerate(lines):
        screen.blit(font.render(line, True, (240, 240, 240)), (10, map_h + 28 + i * 22))

    hints = "WASD move | E interact (adjacent OK) | L look | ? hint | I inv | J journal | R restart | Q quit"
    screen.blit(small_font.render(hints, True, (130, 130, 150)), (10, map_h + panel_h - 22))

    if show_inventory:
        inv = "Inventory: " + (", ".join(inventory) if inventory else "(empty)")
        screen.blit(font.render(inv[:100], True, (255, 230, 150)), (10, map_h + panel_h - 44))

    if show_journal:
        recent = journal[-2:] if journal else ["(empty)"]
        screen.blit(small_font.render(("Journal: " + " | ".join(recent))[:110], True, (150, 200, 255)), (10, map_h + panel_h - 44))

    if won:
        screen.blit(font.render("— AWAKENING COMPLETE — Press R to dream again", True, (120, 255, 120)), (10, map_h + panel_h - 66))


def run_game():
    global running, event_cooldown, tick, message_timer, show_inventory, show_journal
    running = True
    log_path.touch(exist_ok=True)
    build_world()
    event_cooldown = CONFIG["event_interval_ticks"]

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                log_event("key_press", {"key": pygame.key.name(event.key)})

                if event.key == pygame.K_q:
                    running = False
                elif event.key == pygame.K_r:
                    build_world()
                    event_cooldown = CONFIG["event_interval_ticks"]
                    log_event("world_reset")
                elif event.key in (pygame.K_e, pygame.K_SPACE):
                    interact()
                elif event.key == pygame.K_l:
                    look_around()
                elif event.key == pygame.K_SLASH or event.key == pygame.K_QUESTION:
                    give_hint()
                elif event.key == pygame.K_i:
                    show_inventory = not show_inventory
                    show_journal = False
                elif event.key == pygame.K_j:
                    show_journal = not show_journal
                    show_inventory = False
                elif not won:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        move_player(0, -1)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        move_player(0, 1)
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        move_player(-1, 0)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        move_player(1, 0)

        tick += 1
        if message_timer > 0:
            message_timer -= 1

        event_cooldown -= 1
        if event_cooldown <= 0 and not won:
            maybe_random_event()
            event_cooldown = CONFIG["event_interval_ticks"] + rng.randint(-60, 90)

        draw_map()
        draw_panel()
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()
    print(f"Session ended. Log saved to {log_path}")


if __name__ == "__main__":
    run_game()