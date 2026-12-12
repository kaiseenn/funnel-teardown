# Finding winning ads with Superscale

Superscale reads the public Meta and Google ad libraries for the advertisers it has collected.
Every call takes the `brand_id` of the person's own brand from `query_workspace({ from: "brands" })`.
Searches cost about 0.05 credits each; check the balance in any answer's `credits` field.

## 1. Start the task

```
ask_superscale({ request: "<the person's words>" })
query_workspace({ from: "brands" })
query_workspace({ from: "brand", brand_id })
```

The brand read gives the product, audience and the competitors Superscale already knows.

## 2. Build the advertiser list

```
render({ view: "competitors", brand_id })
query_research({ from: "followed", brand_id })
query_research({ from: "advertisers", brand_id, where: { query: "<brand name, site or Ad Library link>" } })
```

Each advertiser has pages with `activeAds`, `storedAds` and `researched`.
`researched: false` means Superscale has not collected that page yet, so its counts say nothing.
Collecting one is `generate({ what: "collection", brand_id, id: <pageId> })`, about 0.2 credits per page, and it cannot be stopped, so ask first.
New ads are searchable as they come in, but scores take 2 to 3 days to appear.
If a lookup answers `SAVED_INDEXING_PENDING`, call again with the same `where.query` and the `where.lookup_id` it gave.

Prefer advertisers with hundreds of running ads: that volume usually means the funnel converts.

## 3. Pull the best running ads per advertiser

One grouped search covers up to 20 advertisers:

```
query_research({
  from: "ads", brand_id, by: "advertiser", sort: "score",
  where: { scope: "all", status: "active", advertiser_ids: [...], ads_per_group: 9 }
})
```

Each ad has `headline`, `text`, `callToAction`, `landingPage`, `days`, `markers` (such as "24 versions") and `score` (`score`, `rank` of `of`, and percentiles for `runtime`, `reach` and `ads`).
The score compares an ad only with the same advertiser's other ads.

Choose winners like this:

- Skip ads with no `landingPage` (Google text ads and some catalog ads).
- Keep one ad per distinct landing page path; the best-scoring one wins.
- Prefer ads with high `runtime` percentiles and many versions.
- Keep a mix of funnel types: a quiz URL, a `/pages/` advertorial or listicle, a product page, an offer page.

## 4. Read each kept ad

```
query_research({ from: "ads", brand_id, id: <adId> })
```

`ad.creative.media.image.url`, `ad.creative.media.video.url` and `ad.creative.media.thumbnail.url` are the media.
Their URLs expire in about two days, so the walk script downloads them at once.
`ad.lifecycle.status` must still be `ACTIVE`: a high-scoring ad can have stopped since the search ran.
`analysis.persona` and `analysis.angles`, when present, help fill `persona` in `winners.json`.

## 5. Show the person

To show ads as Superscale's gallery instead of a table:

```
render({ view: "ads", brand_id, where: { ad_ids: [...] } })
```
