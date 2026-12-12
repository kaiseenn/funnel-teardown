import argparse
import fcntl
import json
import os
import shutil
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from tinyfish import AgentConfig, BrowserProfile, CaptureConfig, ProxyConfig, TinyFish

API = "https://agent.tinyfish.ai/v1"
DATA = ".funnel-teardown"

AD_LIBRARY_START = """This page is one ad in the Facebook Ad Library. Look at it the way a person scrolling their feed would: read the copy, look at the image or watch the video.
Decide who the ad speaks to and how aware it assumes they are (unaware, problem aware, solution aware, product aware or most aware). From now on you are that person, at that level of awareness.
Then click the ad's link or button and walk the purchase funnel from the page it opens to the checkout."""

AD_START = """You just saw this ad on Facebook and clicked it:
{ad}

You are the person this ad speaks to: {persona}. Judge how aware the ad assumes you are (unaware, problem aware, solution aware, product aware or most aware) and act that way: an unaware visitor needs convincing on every page, a most aware visitor goes straight for the offer. Walk the purchase funnel from this first page to the checkout."""

GOAL = """{start}
This run is recorded and a person watches the recording afterwards, so every page must be seen in full on screen.
On every page you land on (advertorial, listicle, quiz result, sales page, product page, cart), your first job is to scroll ALL the way down to the very end of the page: one screen at a time, a separate scroll action for each screen, until the footer is on screen and scrolling no longer moves the page. Pause on each screen long enough to read it.
Never read the page with text extraction instead of scrolling, and never press End or jump to a section.
Interact with the page the way a curious shopper would on the way down: click through the product image gallery, open the review, ingredient and FAQ sections, read any popup, quiz or offer that appears and answer or dismiss it the way that person would, then carry on scrolling from where you were. Keep going until you reach the end of the page.
Only after you have reached the end of the page, scroll back up and click the button that moves you forward in the funnel.
Treat every quiz question, interstitial and popup as its own view and answer one question per step, as that person would.
Pick the option the page recommends or marks as most popular (bundle, subscription or one-time), add it to the cart, and note any upsell, order bump, free gift or discount in the cart, side cart or popups. Accept nothing extra.
If something blocks you (a scratch card, a gate or a button that does not respond) after 3 tries, use the page's own links to reach the product page. Never restart the funnel from the beginning.
Continue to checkout and stop on the first checkout page. Do not enter an email, a name, an address or any payment details, and never place an order.
Record the ad's awareness stage and who it speaks to. For every page you pass, record its stage (quiz, advertorial, listicle, vsl, product page, popup, cart, checkout or other), its URL, headline, the main promise or proof copy, the offer (price, bundle, subscription, discount, guarantee), any upsells or order bumps, and the button you clicked."""

PAGE = {
    "type": "object",
    "properties": {k: {"type": "string"} for k in ["stage", "url", "headline", "keyCopy", "offer", "upsellsOrBumps", "cta"]},
    "required": ["stage", "url", "headline", "keyCopy", "offer", "upsellsOrBumps", "cta"],
}
SCHEMA = {
    "type": "object",
    "properties": {"awarenessStage": {"type": "string"}, "audience": {"type": "string"}, "pages": {"type": "array", "items": PAGE}, "finalCartTotal": {"type": "string"}, "stoppedAt": {"type": "string"}},
    "required": ["awarenessStage", "audience", "pages", "finalCartTotal", "stoppedAt"],
}


def load_key():
    if os.environ.get("TINYFISH_API_KEY"):
        return
    if os.path.exists(".env"):
        for line in open(".env"):
            if line.startswith("TINYFISH_API_KEY="):
                os.environ["TINYFISH_API_KEY"] = line.split("=", 1)[1].strip().strip('"')
                return
    sys.exit("TINYFISH_API_KEY is not set (environment or .env)")


def rest(path, raw=False):
    req = urllib.request.Request(API + path, headers={"X-API-Key": os.environ["TINYFISH_API_KEY"]})
    with urllib.request.urlopen(req, timeout=120) as resp:
        body = resp.read()
    return body if raw else json.loads(body)


def download(url, path):
    try:
        urllib.request.urlretrieve(url, path)
    except Exception as e:
        print(f"download failed {path}: {e}", flush=True)


class Slot:
    def __init__(self, n):
        self.dir = os.path.join(DATA, ".slots")
        os.makedirs(self.dir, exist_ok=True)
        self.n, self.fh = n, None

    def __enter__(self):
        while True:
            for i in range(self.n):
                fh = open(os.path.join(self.dir, f"{i}.lock"), "w")
                try:
                    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self.fh = fh
                    return self
                except BlockingIOError:
                    fh.close()
            time.sleep(5)

    def __exit__(self, *_):
        fcntl.flock(self.fh, fcntl.LOCK_UN)
        self.fh.close()


def ad_text(w):
    if not w.get("headline") and not w.get("text"):
        return "(no ad: you heard about this brand and opened its site)"
    parts = [f"Brand: {w.get('brand', '')}", f"Headline: {w.get('headline') or ''}", f"Text: {w.get('text') or ''}", f"Button: {w.get('cta') or ''}"]
    return "\n".join(p for p in parts if not p.endswith(": "))


def walk(w, slots, minutes):
    out = os.path.join(DATA, "runs", w["id"])
    if os.path.exists(os.path.join(out, "run.json")):
        prev = os.path.join(out, "previous")
        shutil.rmtree(prev, ignore_errors=True)
        os.makedirs(prev)
        for name in os.listdir(out):
            if name != "previous":
                shutil.move(os.path.join(out, name), prev)
    os.makedirs(os.path.join(out, "steps"), exist_ok=True)
    for kind, url in (w.get("adMedia") or {}).items():
        if url:
            download(url, os.path.join(out, f"ad.{'mp4' if kind == 'video' else 'jpg'}"))

    if "facebook.com/ads/library" in w["landingPage"]:
        start = AD_LIBRARY_START
    else:
        start = AD_START.format(ad=ad_text(w), persona=w.get("persona") or "a typical buyer for this product")
    goal = GOAL.format(start=start)
    client = TinyFish()
    with Slot(slots):
        print(f"{w['id']} started", flush=True)
        stream = client.agent.stream(
            url=w["landingPage"],
            goal=goal,
            output_schema=SCHEMA,
            browser_profile=BrowserProfile.STEALTH,
            proxy_config=ProxyConfig(enabled=True, country_code="US"),
            agent_config=AgentConfig(max_duration_seconds=minutes * 60),
            capture_config=CaptureConfig(recording=True),
        )
        run_id = None
        with open(os.path.join(out, "events.jsonl"), "w") as log:
            for ev in stream:
                log.write(ev.model_dump_json() + "\n")
                run_id = getattr(ev, "run_id", None) or run_id
                if ev.type == "PROGRESS":
                    print(f"{w['id']}: {ev.purpose}", flush=True)
                if ev.type == "COMPLETE":
                    break

    detail = rest(f"/runs/{run_id}?screenshots=url")
    json.dump({"winner": w, **detail}, open(os.path.join(out, "run.json"), "w"), indent=1)
    for i, step in enumerate(detail.get("steps") or []):
        try:
            img = rest(f"/runs/{run_id}/steps/{step['id']}/screenshot", raw=True)
            open(os.path.join(out, "steps", f"{i:03d}.jpg"), "wb").write(img)
        except Exception:
            pass
    if detail.get("video_url"):
        download(detail["video_url"], os.path.join(out, "recording.mp4"))
    print(f"{w['id']} done: {detail.get('status')}, {detail.get('num_of_steps')} steps", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--winners", default=os.path.join(DATA, "winners.json"))
    p.add_argument("--only", action="append", default=[])
    p.add_argument("--all", action="store_true")
    p.add_argument("--ours", help="our funnel: a link to our ad in the Meta Ad Library, or our landing page")
    p.add_argument("--persona", default="")
    p.add_argument("--slots", type=int, default=5)
    p.add_argument("--minutes", type=int, default=20)
    a = p.parse_args()
    load_key()

    if a.ours:
        todo = [{"id": "our-funnel", "brand": "Our funnel", "landingPage": a.ours, "persona": a.persona}]
    else:
        winners = json.load(open(a.winners))
        todo = [w for w in winners if a.all or w["id"] in a.only]
        if not todo:
            sys.exit("Nothing to walk: pass --all or --only <id> from winners.json")

    with ThreadPoolExecutor(max_workers=max(1, a.slots)) as pool:
        for f in [pool.submit(walk, w, a.slots, a.minutes) for w in todo]:
            f.result()


if __name__ == "__main__":
    main()
