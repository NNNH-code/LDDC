# LDDC Usage Guide

This guide matches the current state of this repository (including the Spotify / Apple Music sources). The upstream wiki is at <https://github.com/chenmozhijin/LDDC/wiki> for additional reference.

## 1. Install and run

**Prebuilt release**

Download the archive for your platform, extract it and run `LDDC.exe` (Windows) or the matching binary. No installation required.

**From source**

Python 3.10–3.12 is required (`audioop` was removed in 3.13, which breaks some dependencies):

```bash
pip install -r requirements.txt
python -m LDDC
```

## 2. Interface

The top bar is the search bar, the middle is the result list, the bottom shows task status.

- **Source**: pick "Aggregate" or a specific platform.
- **Search type**: song / album / playlist, limited by what the selected source supports.
- **Query**: "title artist" gives the best results.
- **Results**: double-click to preview, right-click to save.

## 3. Supported sources

| Source | Search types | Credentials | Notes |
| --- | --- | --- | --- |
| Aggregate | song / album / playlist | no | Searches all sources enabled in settings |
| QQ Music | song / album / playlist | no | Word-by-word lyrics (QRC) |
| Kugou Music | song / album / playlist | no | Word-by-word lyrics (KRC) |
| NetEase Cloud Music | song / album / playlist | no | Line / word lyrics |
| Lrclib | song | no | Public API, mostly line-synced |
| Spotify | song | yes (`sp_dc`) | Official lyrics, line / word synced |
| Apple Music | song / album | yes (`media-user-token`) | Official TTML lyrics, word-level, optional translations |

To include the new sources in aggregate search, enable them in **Settings → Search → Sources**.

## 4. Spotify / Apple Music credentials

Neither platform exposes anonymous lyrics endpoints, so a cookie from a logged-in browser session is required. Credentials are stored only in the local config file.

### Spotify

1. Log in at <https://open.spotify.com>.
2. Press `F12` → **Application → Cookies → https://open.spotify.com**.
3. Copy the value of `sp_dc`.
4. Paste it into **Settings → Lyrics source credentials → Spotify sp_dc**.

### Apple Music

1. Log in at <https://music.apple.com>.
2. Press `F12` → **Application → Cookies → https://music.apple.com**.
3. Copy the value of `media-user-token`.
4. Paste it into **Settings → Lyrics source credentials → Apple Music media-user-token**.
5. Set the **storefront**: a two-letter region code such as `cn`, `us`, `jp`. It decides which tracks are searchable and which have lyrics; switch regions if a song has no lyrics.

Notes:

- The Apple Music developer token is fetched automatically from the web frontend and cached until it expires.
- Apple Music **search** works without a cookie; the token is only needed for lyrics.
- An expired cookie shows up as 401/403 or "credentials invalid" — just copy a fresh one.

## 5. Matching local files

Drag audio files into the window; LDDC reads title/artist/album/duration from tags, searches the selected source and matches automatically.

- Multiple files can be dropped at once.
- Double-click a result to preview before saving.
- Files with complete tags match much more accurately.

## 6. Saving lyrics

- **Save as file**: written to the default save path, named by the "lyrics file name format".
- **Save to tag**: written into the audio file's lyrics tag (ID3 version configurable).

Placeholders available in paths:

| Placeholder | Meaning |
| --- | --- |
| `%<title>` | Title |
| `%<artist>` | Artist |
| `%<album>` | Album |
| `%<id>` | Track ID in the source |
| `%<langs>` | Languages contained, e.g. `orig-ts` |

Formats: word-by-word LRC, line LRC, enhanced LRC, SRT, ASS. Batch conversion is available for whole folders.

## 7. Other features

- **Lyrics language order**: arrange original / translation / romanization in settings.
- **Translation**: Bing, Google and OpenAI-compatible APIs, configurable in settings.
- **Desktop lyrics**: works with the foobar2000 plugin [foo_lddc](https://github.com/chenmozhijin/foo_lddc).
- **Batch conversion**: convert a folder of lyrics to another format.

## 8. Troubleshooting

**No search results**

Use a more precise query (title + artist); check network access to the platform; for Apple Music try another storefront; for Spotify verify `sp_dc` is still valid.

**Spotify says credentials invalid**

`sp_dc` expired — log in again and copy a new one.

**Apple Music says no lyrics**

The track has no lyrics in that storefront; try `us` or `jp`, or check `media-user-token`.

**Only "song" is available**

Spotify and Lrclib only expose song search; use another source for albums or playlists.

**Last subtitle in SRT/ASS has an odd duration**

Line-synced LRC has no end time for the last line, so LDDC estimates it from the median line duration, or uses the track duration when known.
