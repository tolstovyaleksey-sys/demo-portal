"""Watchdog: finds providers whose links broke and writes the daily report.

Writes data/repair_queue.json (providers needing the repair agent) and data/report.md.
A provider is queued when at least 10 links were checked and over 30% failed.
"""
import json, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = json.load(open(os.path.join(ROOT, "site", "data", "providers.json")))
rows, queue = p["providers"], []
for r in rows:
    if r["checked"] >= 10 and (r["fail_rate"] or 0) > 0.3:
        queue.append({"provider": r["provider"], "fail_rate": r["fail_rate"], "checked": r["checked"]})
json.dump(queue, open(os.path.join(ROOT, "data", "repair_queue.json"), "w"), indent=1)

tot = lambda k: sum(r[k] for r in rows)
lines = [f"# Report {datetime.date.today()}", "",
         f"Games: {tot('games')} | links: {tot('links')} | checked in frame: {tot('checked')} | "
         f"open in frame: {tot('frame_ok')} | blocked: {tot('frame_blocked')} | broken: {tot('broken')}", "",
         "## Needs repair" if queue else "## Needs repair: none", ""]
lines += [f"- {q['provider']}: {q['fail_rate']:.0%} of {q['checked']} failed" for q in queue]
lines += ["", "| Provider | Games | Links | Checked | Open | Blocked | Broken |", "|---|---|---|---|---|---|---|"]
lines += [f"| {r['provider']} | {r['games']} | {r['links']} | {r['checked']} | {r['frame_ok']} | {r['frame_blocked']} | {r['broken']} |" for r in rows]
open(os.path.join(ROOT, "data", "report.md"), "w").write("\n".join(lines) + "\n")
print(f"repair queue: {[q['provider'] for q in queue]}")
