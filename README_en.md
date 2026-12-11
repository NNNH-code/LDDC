<p align="center">
  <img src="LDDC/res/img/icon/logo.png" width="112" alt="LDDC">
</p>

# LDDC

[中文](./README.md) | English | [日本語](./README_ja.md)

[![GitHub Downloads (all assets, all releases)](https://img.shields.io/github/downloads/NNNH-code/LDDC/total)](https://github.com/NNNH-code/LDDC/releases/latest)
[![Static Badge](https://img.shields.io/badge/Python-3.10%2B-brightgreen)](https://www.python.org/downloads/)
[![Static Badge](https://img.shields.io/badge/License-GPLv3-blue)](https://github.com/NNNH-code/LDDC/blob/main/LICENSE)
[![release](https://img.shields.io/github/v/release/NNNH-code/LDDC?color=blue)](https://github.com/NNNH-code/LDDC/releases/latest)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

> **This repository is a modified version of [chenmozhijin/LDDC](https://github.com/chenmozhijin/LDDC)**, adding Spotify and Apple Music lyrics sources and several bug fixes. Build artifacts and usage docs are provided by this repository.

LDDC is a simple and precise lyric (character-level lyric) download and matching tool.

## Key Features

1. ⚡ **Multithreaded Fast Matching**: All lyric matching functions use multithreading technology for **automatic search** and **extremely fast and accurate matching** of each lyric.
2. 📝 **Character-Level Lyric Format**: Most songs can get **character-level lyrics** that are precisely synchronized with each character.
3. 💾 **Multiple Format Support**: Supports saving lyrics in **character-level LRC**, **line-level LRC**, **enhanced LRC**, **SRT**, and **ASS** formats to meet different needs.
4. 🎵 **Multi-Music Platform Lyric Search**: Supports searching for singles, albums, and playlists on **QQ Music**, **Kugou Music**, and **NetEase Cloud Music**, and supports fetching lyrics from **[Lrclib](https://lrclib.net/)**, plus official word-by-word lyrics from **Spotify** and **Apple Music** when logged-in credentials are configured.
5. 🖱️ **Drag-and-Drop Search**: Drag and drop song files into the interface for **multithreaded matching** to quickly search for matching lyrics.
6. 🎯 **Local Lyric Matching**: One-click accurate matching of lyrics for local song files using **multithreading** to improve matching speed.
7. 📥 **Album/Playlist Lyric Download**: One-click download of lyrics for entire **albums** or **playlists**.
8. 👀 **Lyric Preview and Save**: Double-click to preview lyrics, support saving as **lyric files** or directly writing to **song tags**.
9. 🛠️ **Diverse Lyric Combinations**: Flexibly combine **original lyrics**, **translations**, and **romanization** to meet personalized lyric needs.
10. 💻 **Multi-System Support**: Supports **Windows**, **macOS**, and **Linux** operating systems to meet the needs of different users.
11. 🔧 **Flexible Save Paths**: Supports using various path placeholders to customize save paths.
12. 🔓 **Encrypted Lyric Support**: Supports opening local encrypted lyric files.
13. 🎤 **Desktop Lyrics (foobar2000 plugin: [foo_lddc](https://github.com/chenmozhijin/foo_lddc))**:
    - 🚀 **Multithreaded Fast Matching** for played songs.
    - 🎶 Supports **karaoke-style** lyric display.
    - 🖊️ Supports **multi-line lyric display**, showing original, translated, and romanized lyrics separately.
    - 🌈 Supports **fade-in/fade-out** effects for lyrics and automatically matches screen refresh rate for smooth lyric display.
    - 🔍 Provides a search-like window for manually selecting lyrics.
    - ✨ Implements **character caching** to reduce system resource usage.
    - 🌟 Supports **custom character gradient color** effects.
14. 🔁 **Lyric Translation Function**: Supports lyric translation using **Bing/Google/OpenAI compatible APIs**.
15. ♻️ **Batch Format Conversion**: Supports batch conversion of lyric formats.

## Preview

### Drag-and-Drop Search

![gif](img/drop.gif)

### Search Interface

![image](img/en_1.jpg)

### Local Matching

![image](img/en_2.jpg)

### Open Lyrics/Settings Interface

![image](img/en_3.jpg)

### Desktop Lyrics

![image](img/en_4.jpg)
![gif](img/desktop_lyrics.gif)

### Batch Conversion

![image](img/en_5.jpg)

## Usage

See the [Usage Guide](./docs/usage.md); the [upstream wiki](https://github.com/chenmozhijin/LDDC/wiki) is also available.

## Lyrics Source Credentials (Spotify / Apple Music)

These two platforms do not expose anonymous lyrics endpoints. Copy the cookie from a logged-in browser session and fill it in **Settings → Lyrics source credentials**:

| Source | Field | How to get it |
| --- | --- | --- |
| Spotify | `sp_dc` | Log in at [open.spotify.com](https://open.spotify.com), press F12 → Application → Cookies → `https://open.spotify.com`, copy `sp_dc` |
| Apple Music | `media-user-token` | Log in at [music.apple.com](https://music.apple.com), press F12 → Application → Cookies → `https://music.apple.com`, copy `media-user-token` |

- For Apple Music you also need the **storefront** (two-letter region code, e.g. `cn`, `us`, `jp`), which decides search results and lyrics availability.
- Credentials are stored only in the local config file and are never uploaded. Copy a new cookie when the old one expires.
- The Apple Music developer token is fetched from the web frontend and cached automatically.

## Thanks

Some features are implemented based on the following projects:

### Lyric Decryption

[![Readme Card](https://github-readme-stats.zcy.dev/api/pin/?username=WXRIW&repo=QQMusicDecoder)](https://github.com/WXRIW/QQMusicDecoder)
[![Readme Card](https://github-readme-stats.zcy.dev/api/pin/?username=jixunmoe&repo=qmc-decode)](https://github.com/jixunmoe/qmc-decode)
