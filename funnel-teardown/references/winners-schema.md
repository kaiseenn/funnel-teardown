# winners.json

A JSON array, one object per winning ad, written to `.funnel-teardown/winners.json`.

```json
[
  {
    "id": "primal-queen-quiz",
    "brand": "Primal Queen",
    "adId": "3f2a5cc3-22e2-4956-8333-7d629af1ef94",
    "headline": "[QUIZ] Are You Missing the Nutrients Your Body Is Starving For?",
    "text": "You're doing everything right...",
    "cta": "Learn more",
    "landingPage": "https://try.primalqueen.com/c2/0CCBP3FH?utm_source=facebook&utm_medium=paid_social",
    "adMedia": { "image": "https://cdn.superscale.ai/...", "video": null },
    "score": 100,
    "rank": "2 of 11358",
    "days": 24,
    "versions": 24,
    "persona": "a woman in her 30s who feels tired and suspects her hormones",
    "funnelType": "",
    "cluster": ""
  }
]
```

| Field | Meaning |
| - | - |
| `id` | Short slug, unique, used as the folder name under `runs/`. |
| `brand` | The advertiser's name. |
| `adId` | Superscale's ad id, to read the ad again. |
| `headline`, `text`, `cta` | The ad copy. TinyAgent sees it before it starts, so it walks the funnel as someone who just read this ad. |
| `landingPage` | Where the ad's button goes. TinyAgent starts here. |
| `adMedia.image` / `adMedia.video` | Media URLs from Superscale. For a video, put its thumbnail in `image` too. |
| `score`, `rank`, `days`, `versions` | Why this ad counts as a winner. Shown on the storyboard. |
| `persona` | Who the ad speaks to, in one line. TinyAgent answers quizzes as this person. |
| `funnelType` | Filled after the walk, from `notes.md` (for example "Quiz to tailored product page"). |
| `cluster` | Filled in stage 5. `monitor_funnels.py --cluster` uses it. |
