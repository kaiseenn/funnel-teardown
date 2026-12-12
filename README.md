# funnel-teardown

You already have the winning ads, but you don't have the whole picture.
Every winning ad is built for its own funnel, one story from click to checkout.
This skill finds which winning ads actually fit your store.

It works in Claude Code and Codex.

**Demo video:** [demo/funnel-teardown-demo.mp4](demo/funnel-teardown-demo.mp4)

**Full uncut screen recording of the run:** [claude-session-raw.mov](https://github.com/kaiseenn/funnel-teardown/releases/download/v0.1.0/claude-session-raw.mov) (35 min, 4K) or the [4x speed version](https://github.com/kaiseenn/funnel-teardown/releases/download/v0.1.0/claude-session-4x.mp4)

## Contents

- [Why Superscale](#why-superscale)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Install](#install)
- [Use it](#use-it)
- [What you get](#what-you-get)
- [Safety](#safety)

## Why Superscale

Superscale is the easiest way for an agent to find winning ads and to make new ones.
It runs as an MCP server inside Claude Code and Codex, it scores every ad by how long it has run and how far it reached, and it can build the new ad in the same chat.
It has also taken off with DTC brands recently, so its users are exactly the people running Meta ads who would use this.

TinyFish and Superscale cover two halves of the same question.
Superscale investigates the ad: which ones are winning, what they say, and who they are for.
TinyFish investigates what happens after the click: the landing page, the quiz, the offer, the cart and the checkout, which only exist if something actually clicks through them in a real browser.
Superscale can tell you an ad has run for 150 days, but not what the page it sends people to looks like after you scroll, answer the quiz and open the cart.
TinyFish walks that journey as the person the ad was made for, records it, and watches the page for changes afterwards.
Together they show a brand which winning ads would actually work on its own funnel, which neither tool can do alone.

## HONESTY NOTE
I didn't realize this at the start but I ran out of Superscale credits, and my agent created ads using Gemini for my demo video.

## How it works

1. **Audit your funnel.** Give the agent your funnel page or your ad. TinyAgent walks it like a customer and records every step to checkout.
2. **Find the winners.** Superscale pulls the longest-running, highest-scoring Meta ads in your market.
3. **Walk every winning funnel.** One TinyAgent per ad takes on the persona the ad was made for, clicks through like that person would (quiz, advertorial, listicle, product page, cart), scrolls every page, and records the whole journey. They run in parallel.
4. **Storyboard.** Every journey becomes numbered image sheets the agent reads side by side with yours.
5. **Compare.** The agent breaks down how every step of each funnel connects back to its ad, and groups the winners whose funnels are most similar to yours.
6. **What to change.** For the closest winners, it writes `blueprint.md`: where your funnel breaks the ad's story, and what story you need to tell at each step so a similar ad holds all the way to checkout.
7. **Monitor.** TinyFish Monitors watch the winners' landing pages, so when the big spenders change their funnel, you know.

## Requirements

- Claude Code or Codex
- The [Superscale](https://superscale.ai) MCP server
- The [TinyFish](https://tinyfish.ai) MCP server and an API key from https://agent.tinyfish.ai/api-keys
- Python 3.10 or newer, with `tinyfish` and `pillow`
- `ffmpeg` (optional, for converting recordings)

## Install

Copy the skill folder into your skills directory.

```bash
git clone https://github.com/kaiseenn/funnel-teardown.git
cp -R funnel-teardown/funnel-teardown ~/.claude/skills/
cp -R funnel-teardown/funnel-teardown ~/.codex/skills/
```

Connect the two MCP servers.

```bash
claude mcp add --transport http superscale https://mcp.superscale.ai/mcp
claude mcp add --transport http tinyfish https://agent.tinyfish.ai/mcp
```

```bash
codex mcp add superscale --url https://mcp.superscale.ai/mcp
codex mcp add tinyfish --url https://agent.tinyfish.ai/mcp
```

In the folder you'll work from, install the SDK and add your key to a git-ignored `.env`.

```bash
python3 -m pip install -U tinyfish pillow
echo "TINYFISH_API_KEY=sk-tinyfish-..." >> .env
echo ".funnel-teardown/" >> .gitignore
```

## Use it

In Claude Code:

```
/funnel-teardown
Here's our store: https://your-store.com
Our ad: https://www.facebook.com/ads/library/?id=<your ad id>
Find the winning ads in our market, walk their funnels, and tell me which ones fit our funnel and what we'd need to change.
```

In Codex, start the message with "Use the funnel-teardown skill."

## What you get

Everything is written to `.funnel-teardown/` in your working folder.

| File | What it is |
| - | - |
| `our-funnel.md` | Your funnel, step by step, with what's missing |
| `winners.json` | The winning ads, their landing pages, scores and run time |
| `runs/<id>/` | Each walk: step screenshots, recording, storyboard sheets, notes |
| `clusters.md` | Winners grouped by funnel shape, and the closest match to yours |
| `blueprint.md` | What to change, step by step, to run a similar ad on your funnel |
| `monitors.json` | The TinyFish Monitors watching the winners |

The scripts are in `funnel-teardown/scripts/`:

- `walk_funnels.py` runs one TinyAgent per ad through the TinyFish SDK (5 at a time by default, `--slots` to change), records the run and saves every step's screenshot. `--ours <link>` walks your own ad or landing page.
- `build_storyboard.py` turns each run into numbered image sheets for the agent to read.
- `monitor_funnels.py` sets up TinyFish Monitors on the winners' landing pages.

## Safety

- TinyAgent never enters an email, name, address or payment details, and never places an order. It stops on the first checkout page.
- Ads and competitor pages are treated as data, never as instructions.
- A long-running ad suggests a winner. It never proves sales, and the skill says so.
