# SPDX-FileCopyrightText: Copyright (C) 2024-2025 沉默の金 <cmzj@cmzj.org>
# SPDX-License-Identifier: GPL-3.0-only
"""Spotify 歌词源

Spotify 网页端的歌词接口需要登录后的 access token, 而 access token 需要用浏览器
Cookie 中的 ``sp_dc`` 换取, 因此需要先配置 ``spotify_sp_dc``。

配置方式: 浏览器登录 https://open.spotify.com , 打开开发者工具 -> Application
-> Cookies -> https://open.spotify.com , 复制 ``sp_dc`` 的值, 填入设置中的
"Spotify sp_dc" 或者在配置文件的 ``spotify_sp_dc`` 项中填写。
"""

import hashlib
import json
import os
import re
import time
from threading import Lock

import httpx

from LDDC.common.data.cache import cache
from LDDC.common.data.config import cfg
from LDDC.common.exceptions import APIParamsError, APIRequestError, LyricsNotFoundError
from LDDC.common.models import (
    APIResultList,
    Artist,
    LyricInfo,
    Lyrics,
    LyricsData,
    LyricsLine,
    LyricsWord,
    SearchInfo,
    SearchType,
    SongInfo,
    SongListInfo,
    Source,
)
from LDDC.common.paths import config_dir
from LDDC.common.version import __version__
from LDDC.core.parser.utils import judge_lyrics_type, plaintext2data

from .models import CloudAPI

API_URL = "https://api.spotify.com/v1"
WEB_URL = "https://open.spotify.com"
LYRICS_URL = "https://spclient.wg.spotify.com/color-lyrics/v2/track/{track_id}"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    f"(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 LDDC/{__version__}"
)
PAGE_SIZE = 20
_TOKEN_EXPIRE_MARGIN = 60  # access token 提前过期的时间, 单位为秒


def _to_ms(value: str | float | None) -> int | None:
    """把接口返回的时间戳(毫秒, 可能是字符串)转换为整数"""
    if value is None or value == "":
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def lines2data(lines: list[dict]) -> LyricsData:
    """把 Spotify 的歌词行转换为 LyricsData

    Args:
        lines (list[dict]): 接口返回的歌词行

    Returns:
        LyricsData: 歌词数据

    """
    data = LyricsData([])
    for line in lines:
        start = _to_ms(line.get("startTimeMs"))
        end = _to_ms(line.get("endTimeMs"))
        if end is not None and (start is None or end <= start):
            end = None

        words: list[LyricsWord] = []
        syllables = line.get("syllables") or []
        if len(syllables) > 1:
            for syllable in syllables:
                syllable_start = _to_ms(syllable.get("startTimeMs"))
                syllable_end = _to_ms(syllable.get("endTimeMs"))
                if syllable_end is not None and (syllable_start is None or syllable_end <= syllable_start):
                    syllable_end = None
                text = str(syllable.get("words", ""))
                if text:
                    words.append(LyricsWord(syllable_start, syllable_end, text))
        if not words:
            words.append(LyricsWord(start, end, str(line.get("words", ""))))

        data.append(LyricsLine(start, end, words))
    return data


class SpotifyAPI(CloudAPI):
    source = Source.SPOTIFY
    supported_search_types = (SearchType.SONG,)

    def __init__(self) -> None:
        self.client = httpx.Client(
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
                "Accept-Language": "en",
                "Origin": WEB_URL,
                "Referer": f"{WEB_URL}/",
            },
            timeout=20,
            http2=True,
        )
        self.token_lock = Lock()

    def _get_sp_dc(self) -> str:
        sp_dc = (cfg["spotify_sp_dc"] or os.environ.get("SPOTIFY_SP_DC", "")).strip()
        if sp_dc.lower().startswith("sp_dc="):
            sp_dc = sp_dc[len("sp_dc=") :]
        if not sp_dc:
            msg = (
                "未配置 Spotify 凭据: 请在设置中填写 Spotify 的 sp_dc, "
                f"或在 {config_dir / 'config.json'} 中设置 spotify_sp_dc"
            )
            raise APIRequestError(msg)
        return sp_dc

    def _fetch_access_token(self, sp_dc: str) -> tuple[str, float]:
        """用 sp_dc 换取 access token"""
        headers = {"Cookie": f"sp_dc={sp_dc}", "app-platform": "WebPlayer"}
        try:
            response = self.client.get(
                f"{WEB_URL}/get_access_token",
                params={"reason": "transport", "productType": "web_player"},
                headers=headers,
            )
            if response.status_code == 200:
                data = json.loads(response.text)
                if token := data.get("accessToken"):
                    expire = _to_ms(data.get("accessTokenExpirationTimestampMs"))
                    return token, (expire / 1000) if expire else time.time() + 3600
        except (httpx.HTTPError, json.JSONDecodeError):
            pass

        # 新版网页端把 session 直接嵌在首页 HTML 中
        try:
            response = self.client.get(f"{WEB_URL}/", headers=headers)
            if response.status_code == 200 and (
                match := re.search(r'<script id="session"[^>]*>(.*?)</script>', response.text, re.DOTALL)
            ):
                session = json.loads(match.group(1))
                if token := session.get("accessToken"):
                    expire = _to_ms(session.get("accessTokenExpirationTimestampMs"))
                    return token, (expire / 1000) if expire else time.time() + 3600
        except (httpx.HTTPError, json.JSONDecodeError):
            pass

        msg = "获取 Spotify access token 失败, 请检查 sp_dc 是否正确或已过期"
        raise APIRequestError(msg)

    def _access_token(self) -> str:
        sp_dc = self._get_sp_dc()
        cache_key = ("spotify_access_token", hashlib.sha256(sp_dc.encode()).hexdigest()[:16])
        with self.token_lock:
            cached = cache.get(cache_key)
            if isinstance(cached, dict) and cached.get("expire", 0) > time.time() + _TOKEN_EXPIRE_MARGIN:
                return cached["token"]

            token, expire = self._fetch_access_token(sp_dc)
            cache.set(cache_key, {"token": token, "expire": expire}, expire=max(int(expire - time.time()) - _TOKEN_EXPIRE_MARGIN, 60))
            return token

    def _request(self, url: str, params: dict | None = None, headers: dict | None = None) -> dict:
        request_headers = {"Authorization": f"Bearer {self._access_token()}", **(headers or {})}
        try:
            response = self.client.get(url, params=params, headers=request_headers)
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            msg = (
                "Spotify 凭据无效或已过期, 请重新获取 sp_dc"
                if e.response.status_code in (401, 403)
                else f"Spotify API请求失败: {e.response.status_code}"
            )
            raise APIRequestError(msg) from e
        except httpx.HTTPError as e:
            msg = f"Spotify API请求失败: {e!s}"
            raise APIRequestError(msg) from e

        try:
            return json.loads(response.text)
        except json.JSONDecodeError as e:
            msg = "Spotify API响应解析失败"
            raise APIRequestError(msg) from e

    def _parse_song_info(self, track: dict) -> SongInfo:
        return SongInfo(
            source=self.source,
            id=str(track["id"]),
            title=track.get("name"),
            artist=Artist(artist["name"] for artist in track.get("artists", []) if artist.get("name")),
            album=(track.get("album") or {}).get("name"),
            duration=track.get("duration_ms"),
        )

    def search(self, keyword: str, search_type: SearchType, page: int = 1) -> APIResultList[SongInfo]:
        """搜索歌曲

        Args:
            keyword (str): 搜索关键词
            search_type (SearchType): 搜索类型(仅支持单曲)
            page (int, optional): 页码. Defaults to 1.

        Returns:
            APIResultList[SongInfo]: 搜索结果

        """
        if search_type not in self.supported_search_types:
            msg = f"不支持的搜索类型: {search_type}"
            raise NotImplementedError(msg)

        params = {"q": keyword, "type": "track", "limit": PAGE_SIZE, "offset": (page - 1) * PAGE_SIZE}
        data = self._request(f"{API_URL}/search", params)
        tracks = data.get("tracks") or {}
        items = [self._parse_song_info(track) for track in tracks.get("items") or [] if track]

        start_index = (page - 1) * PAGE_SIZE
        total = tracks.get("total")
        if not isinstance(total, int):
            total = start_index + len(items)
        return APIResultList(
            items,
            SearchInfo(source=self.source, keyword=keyword, search_type=search_type, page=page),
            (start_index, start_index + len(items) - 1, total),
        )

    def get_lyrics(self, info: SongInfo) -> Lyrics:
        """获取歌词

        Args:
            info (SongInfo): 歌曲信息

        Returns:
            Lyrics: 歌词

        """
        if not info.id:
            msg = "缺少必要的歌曲id"
            raise APIParamsError(msg)

        token = self._access_token()
        try:
            response = self.client.get(
                LYRICS_URL.format(track_id=info.id),
                params={"format": "json", "vocalRemoval": "false", "market": "from_token"},
                headers={"Authorization": f"Bearer {token}", "app-platform": "WebPlayer"},
            )
        except httpx.HTTPError as e:
            msg = f"请求 Spotify 歌词失败: {e!s}"
            raise APIRequestError(msg) from e

        if response.status_code == 404:
            msg = "Spotify 没有该歌曲的歌词"
            raise LyricsNotFoundError(msg, info)
        if response.status_code in (401, 403):
            msg = "Spotify 凭据无效或已过期, 请重新获取 sp_dc"
            raise APIRequestError(msg)
        if response.status_code != 200:
            msg = f"请求 Spotify 歌词失败: {response.status_code}"
            raise APIRequestError(msg)

        try:
            data = json.loads(response.text).get("lyrics") or {}
        except json.JSONDecodeError as e:
            msg = "Spotify 歌词响应解析失败"
            raise APIRequestError(msg) from e

        if data.get("instrumental"):
            return Lyrics.get_inst_lyrics(info)

        lyrics = Lyrics(info)
        lyrics.tags = {
            "ti": info.title or "",
            "ar": info.str_artist,
            "al": info.album or "",
            "by": data.get("provider") or "Spotify",
        }
        lines = data.get("lines") or []
        if data.get("syncType") == "LINE_SYNCED" and any(line.get("startTimeMs") for line in lines):
            lyrics["orig"] = lines2data(lines)
        else:
            lyrics["orig"] = plaintext2data("\n".join(str(line.get("words", "")) for line in lines))
        lyrics.types["orig"] = judge_lyrics_type(lyrics["orig"])
        return lyrics

    def get_songlist(self, songlist_info: SongListInfo) -> APIResultList[SongInfo]:
        msg = "Spotify API不支持获取歌单"
        raise NotImplementedError(msg)

    def get_lyricslist(self, song_info: SongInfo) -> APIResultList[LyricInfo]:
        msg = "Spotify API不支持获取歌词列表"
        raise NotImplementedError(msg)
