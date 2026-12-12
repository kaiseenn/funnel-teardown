import argparse
import json
import os
import sys

from tinyfish import TinyFish

DATA = ".funnel-teardown"
PURPOSE = "The offer, price, bundle, free gift, headline, quiz steps or page structure changes"


def load_key():
    if os.environ.get("TINYFISH_API_KEY"):
        return
    if os.path.exists(".env"):
        for line in open(".env"):
            if line.startswith("TINYFISH_API_KEY="):
                os.environ["TINYFISH_API_KEY"] = line.split("=", 1)[1].strip().strip('"')
                return
    sys.exit("TINYFISH_API_KEY is not set (environment or .env)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cluster", help="cluster name as written in winners.json")
    p.add_argument("--only", action="append", default=[])
    p.add_argument("--all", action="store_true")
    p.add_argument("--cron", default="0 9 * * *")
    p.add_argument("--webhook")
    p.add_argument("--list", action="store_true")
    a = p.parse_args()
    load_key()
    client = TinyFish()
    path = os.path.join(DATA, "monitors.json")
    saved = json.load(open(path)) if os.path.exists(path) else {}

    if a.list:
        for m in client.monitors.list().monitors:
            print(m.id, m.status, m.schedule_cron, m.name, m.last_error or "")
        return

    winners = json.load(open(os.path.join(DATA, "winners.json")))
    todo = [w for w in winners if a.all or w["id"] in a.only or (a.cluster and w.get("cluster") == a.cluster)]
    if not todo:
        sys.exit("No winners match: pass --all, --only <id> or --cluster <name>")

    for w in todo:
        if w["id"] in saved:
            print(f"{w['id']}: already monitored ({saved[w['id']]['monitorId']})")
            continue
        created = client.monitors.create(
            "fetch",
            {"url": w["landingPage"], "format": "markdown"},
            a.cron,
            name=f"Funnel: {w.get('brand', w['id'])} ({w['id']})",
            purpose=PURPOSE,
            webhook_url=a.webhook,
        )
        saved[w["id"]] = {"monitorId": created.monitor.id, "url": w["landingPage"], "cron": a.cron}
        print(f"{w['id']}: monitor {created.monitor.id} on {w['landingPage']}")
        json.dump(saved, open(path, "w"), indent=1)


if __name__ == "__main__":
    main()
