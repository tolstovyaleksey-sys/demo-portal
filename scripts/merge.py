"""Merge data/raw/*.csv + data/checks.csv into the published catalog.

Outputs (all under site/data/, served as the public API):
  games.json      one record per game, with a stable id
  providers.json  per-provider counts and health
  games.csv       the same catalog as CSV
  lobby.json, g/, sl/   small files for the portal and embeds, see lobby.py
"""
import csv, glob, hashlib, json, os, re, datetime
import lobby

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
CHECKS = os.path.join(ROOT, "data", "checks.csv")
OUT = os.path.join(ROOT, "site", "data")
COLS = ["id", "provider", "game_name", "game_type", "provider_game_code", "demo_url",
        "link_status", "direct_check", "iframe_check", "checked_at"]


def gid(provider, code):
    return hashlib.sha1(f"{provider}|{code}".encode()).hexdigest()[:10]


def load_checks():
    out = {}
    if os.path.exists(CHECKS):
        for r in csv.DictReader(open(CHECKS, encoding="utf-8")):
            out[r["id"]] = r
    return out


def main():
    checks = load_checks()
    games, seen = [], set()
    for path in sorted(glob.glob(os.path.join(RAW, "*.csv"))):
        for r in csv.DictReader(open(path, encoding="utf-8")):
            code = (r.get("provider_game_code") or "").strip()
            prov = (r.get("provider") or "").strip()
            if not code or not prov:
                continue
            i = gid(prov, code)
            if i in seen:
                continue
            seen.add(i)
            url = (r.get("demo_url") or "").strip()
            if url and not url.startswith("https://"):
                url = ""
            g = {c: (r.get(c) or "").strip() for c in COLS}
            g.update(id=i, provider=prov, provider_game_code=code, demo_url=url)
            c = checks.get(i)
            if c:  # checker results win over collector guesses
                g["direct_check"] = c.get("direct_check") or g["direct_check"]
                g["iframe_check"] = c.get("iframe_check") or g["iframe_check"]
                g["checked_at"] = c.get("checked_at") or g["checked_at"]
            games.append(g)

    provs = {}
    for g in games:
        p = provs.setdefault(g["provider"], {"provider": g["provider"], "games": 0, "links": 0,
                                             "frame_ok": 0, "frame_blocked": 0, "broken": 0, "checked": 0})
        p["games"] += 1
        p["links"] += bool(g["demo_url"])
        p["frame_ok"] += g["iframe_check"] == "ok"
        p["frame_blocked"] += g["iframe_check"] == "blocked"
        p["broken"] += g["direct_check"] == "broken"
        p["checked"] += g["iframe_check"] in ("ok", "blocked", "broken")
    for p in provs.values():
        p["fail_rate"] = round((p["frame_blocked"] + p["broken"]) / p["checked"], 3) if p["checked"] else None

    os.makedirs(OUT, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    json.dump({"updated": stamp, "games": games}, open(os.path.join(OUT, "games.json"), "w"), ensure_ascii=False)
    json.dump({"updated": stamp, "providers": sorted(provs.values(), key=lambda x: -x["games"])},
              open(os.path.join(OUT, "providers.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "games.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(games)
    print(f"{len(games)} games, {len(provs)} providers")
    lobby.build(ROOT, games)


if __name__ == "__main__":
    main()
