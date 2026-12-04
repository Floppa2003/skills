# Platform Routes

Read only the selected platform's section. This file selects and sequences routes; [route-contracts.md](route-contracts.md) is the policy source of truth. For authorization, authentication, external effects, and stop conditions, apply the matching route contract.

## Telegram

Read [telegram.md](telegram.md); for comments, use [telegram-discussions.md](telegram-discussions.md).

## YouTube

Use `video-transcript-downloader` first for subtitles or a transcript unless the user explicitly selects another permitted source. Use the approved public browser or open-web route for discovery. Preserve video URL, channel, publication date, language, and timestamp for every quoted claim.

Consider TranscriptAPI for structured video or channel search, within-channel search, paginated channel or playlist listings, or an alternative transcript source when direct extraction is unavailable. Select it only under the YouTube TranscriptAPI contract in `route-contracts.md`; an existing key or a failed free route does not authorize its use. Load [youtube-transcriptapi.md](youtube-transcriptapi.md) only when considering or using this provider. If it is not authorized or available, retain the free route and report any access gap.

## Instagram

Read [instagram.md](instagram.md).

## Threads

For individual public posts, use the public browser route; open-web searches may find candidates on `threads.com` or older `threads.net` links. Follow public redirects and preserve the canonical post identity, author, time, root post, and observed reply relationships.

For keyword/topic search, prefer the official API when the Threads API contract is satisfied; read [threads-api.md](threads-api.md). Otherwise keep public-web coverage explicit. Search permission does not establish access to every conversation, reply, or private profile.

## TikTok

Use public browser/open-web discovery first. For a supplied public video URL, reuse `video-transcript-downloader` if its installed extractor supports that operation; record failures without importing account cookies. A listed extractor is not a successful live test, and profile/hashtag extraction can fail while a single video works.

For structured keyword, hashtag, or profile collection, consider the Apify collection contract and [apify-social.md](apify-social.md). Retrieve comment text separately when needed. Preserve video URL, author, publication and retrieval times, and distinguish description/hashtags, available subtitles, and actual audio or visual evidence; missing subtitles do not authorize a new transcription service.

## RuTube And VK Video

Start with the public video page using an approved browser or crawler. Capture canonical URL, title, uploader, date, description, visible captions, and relevant timestamp. Use a downloader or transcript tool only if it explicitly supports the supplied URL and is approved for the task.

## Habr And VC.ru

Treat these as public article and comment sources. Preserve the canonical article URL and date, and distinguish article text from comments. Report comments blocked by login or lazy loading as a coverage gap.

## X/Twitter

For a specific public post, use an approved browser route first. For search, threads, profiles, or repeatable collection, use the installed `twitter` CLI with structured output and a bounded result count. Report deleted, rate-limited, or login-gated material as unavailable.

## Reddit

For public one-off reading, use an approved browser route. For search plus full comment collection, use the installed `rdt` CLI with structured output and a bounded result count. Preserve subreddit, author, post date, score when visible, and whether comments were fully collected.

## LinkedIn

For individual public pages, profiles, companies, or jobs, use the existing user-authenticated browser session. The installed `linkedin` MCP server is available for profile, company, people, and job retrieval. Treat rate limits, login walls, and anti-automation challenges as blocking conditions.

## Hacker News

For discussions, search the [HN index](https://hn.algolia.com/api) at `/api/v1/search?tags=story&query=...` (use `tags=comment` for comment text). For a known story ID, fetch `/api/v1/items/{id}` and follow its nested `children` within the requested scope. Verify quoted comments in their original thread and cite `https://news.ycombinator.com/item?id={comment_id}`. The outbound article is a separate source; use it directly for article-only requests. Record the search or thread scope and missing/deleted text; a result page is not the whole discussion.

## App Store Reviews

Confirm the requested storefront and app on its Apple listing or via `https://itunes.apple.com/lookup?id={app_id}&country={country}`; match the numeric ID and developer, not just the name. Read recent public reviews at `https://itunes.apple.com/{country}/rss/customerreviews/page={n}/id={app_id}/sortby=mostrecent/json` starting at page 1. Set a hard page limit and honor any smaller requested review count; keep only review entries with text and rating, deduplicate by review ID, and stop on an empty page, no new usable IDs, error, or either limit. Cite the listing and feed page; record storefront, ID, rating, review date when present, pages checked and unique count. This is a storefront sample, not all reviews or a substitute for aggregate ratings.

## Handoff To Analysis

For requested findings rather than raw sources, pass the collected bundle to `deep-research` or the relevant domain skill. The analysis must cite platform URLs and distinguish direct evidence from inference.

