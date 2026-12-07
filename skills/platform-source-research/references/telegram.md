# Telegram

Apply the matching [route contract](route-contracts.md); read the sections needed for the task.

To read channel posts or a public channel feed, use the public Telegram page with an approved browser route first. For recurring public-source collection, preserve the public URL, collection time, and access limitation in task-local artifacts.

For comments under a public channel post, use the official public discussion widget per [telegram-discussions.md](telegram-discussions.md). A post preview, group landing card or displayed comment count is not a retrieved discussion. Collect actual message records, explicit reply links and snapshot coverage; the reference includes an offline parser for saved HTML.

For a public Telegram post attachment, use the post's available direct download or the ordinary [TelegramDownloader](https://telegramdownloader.net/ru/) form under the Public media downloader contract: submit the exact post URL, follow the generated download link and the site's normal screen/timer, then use the visible final file button. Verify the file opens in its expected format and matches the original post. Preserve the canonical post URL. A `?comment=...` URL identifies a discussion comment; a file from the channel post does not establish the comment's attachment was retrieved.

For free discovery across public Telegram sources:

1. Search the open web with the subject, alternative formulations, language variants, and bounded `site:t.me` queries. Treat results as discovery leads, not evidence.
2. Normalize candidates to canonical public Telegram URLs. Deduplicate channels, groups, mirrors, reposts, and repeated results before collection.
3. For public channels with a username, inspect browser-visible `https://t.me/s/<username>` feeds and preserve post URLs, dates, channel identity, excerpts, and the observed collection boundary. For groups, inspect only browser-visible history.
4. Expand candidates from observed public `t.me` links, forwards, mentions, and linked discussion groups. Re-run open-web discovery only when it addresses an identified coverage gap.
5. Store collected public material with `source_scope: public_web`, separate from `my_export`, and recheck saved candidates rather than restarting discovery.

Do not treat this as a complete Telegram index. Public-preview availability, web indexing, deletion, language, and source discovery limit coverage; record those limits.

For the user's exact requested chats, channels, or topics, first check whether an existing authorized Telegram connection or session exposes the requested history through approved tools. If it does, read that history directly without requiring an export. The request authorizes read-only collection within that scope, not access to other chats or accounts. Do not send, edit or delete messages, react, join chats, change account settings, set up authentication, or extract credentials, cookies, or tokens.

Preserve original message text, chat/topic identity, observed message IDs or verified permalinks, authors, message dates and visible edit dates, collection time, and coverage boundaries. Retain raw IDs when a permalink cannot be verified. Label this material with `source_scope: authorized_session`, separate from `public_web` and `my_export`; report missing history rather than claiming complete coverage.

Use `telegram-export-analysis` on an official Telegram Desktop JSON export when the user supplies one or when existing authorized access is unavailable or incomplete. Request only the exact chats or missing history needed to close the reported gap, after checking existing access; keep the private index outside Git. An export is a fallback, not a prerequisite for already accessible history.
