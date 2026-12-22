"""Small files for the player portal and for embeds, built from the merged catalog.

  site/data/lobby.json     every game that opens inside a frame (compact, for the portal page)
  site/data/g/<xx>.json    launch data by game id, sharded by the first two characters
  site/data/sl/<nn>.json   Slots Launch id -> game id, sharded by the last two digits
"""
import collections, csv, json, os, re, shutil

TYPES = [("bingo", r"bingo"), ("crash", r"crash|plinko|mine|instant|dice|casual|arcade|hilo"),
         ("mesa", r"table|blackjack|roulette|poker|card|banca|baccarat|sic bo|craps"),
         ("otros", r"fish|scratch|keno|virtual|lott|live")]


def kind(t):
    t = t.lower()
    return next((k for k, rx in TYPES if re.search(rx, t)), "slots")


def write(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def fresh(d):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)


def build(root, games):
    out = os.path.join(root, "site", "data")
    linked = [g for g in games if g["demo_url"]]
    state = lambda g: {"ok": 0, "blocked": 2, "broken": 3}.get(g["iframe_check"], 1)  # 1 = not checked yet
    by_id = {g["id"]: g for g in linked}

    shards = collections.defaultdict(dict)
    for g in linked:
        shards[g["id"][:2]][g["id"]] = [g["game_name"], g["provider"], g["demo_url"], state(g)]
    fresh(os.path.join(out, "g"))
    for k, v in shards.items():
        write(os.path.join(out, "g", k + ".json"), v)

    sl = {}
    path = os.path.join(root, "data", "sl_map.csv")
    if os.path.exists(path):
        for r in csv.DictReader(open(path, encoding="utf-8")):
            g = by_id.get(r["id"])
            if g and state(g) < 2 and (r["sl_id"] not in sl or state(g) < state(by_id[sl[r["sl_id"]]])):
                sl[r["sl_id"]] = g["id"]
    shards = collections.defaultdict(dict)
    for k, v in sl.items():
        shards[k[-2:].zfill(2)][k] = v
    fresh(os.path.join(out, "sl"))
    for k, v in shards.items():
        write(os.path.join(out, "sl", k + ".json"), v)

    path = os.path.join(root, "data", "featured.csv")
    top = [r["id"] for r in csv.DictReader(open(path, encoding="utf-8"))] if os.path.exists(path) else []
    rank = {i: n for n, i in enumerate(top)}
    play = sorted((g for g in linked if state(g) < 2),
                  key=lambda g: (rank.get(g["id"], len(rank)), state(g), g["game_name"].lower(), g["id"]))
    provs = sorted({g["provider"] for g in play}, key=str.lower)
    n = {p: i for i, p in enumerate(provs)}
    write(os.path.join(out, "lobby.json"), {"providers": provs, "featured": sum(g["id"] in rank for g in play),
          "games": [[g["id"], g["game_name"], n[g["provider"]], kind(g["game_type"])] for g in play]})
    print(f"portal: {len(play)} games, {len(provs)} providers, {len(sl)} Slots Launch ids")
