# SPDX-FileCopyrightText: Copyright (C) 2024-2025 沉默の金 <cmzj@cmzj.org>
# SPDX-License-Identifier: GPL-3.0-only
"""Apple Music 歌词源

Apple Music(amp-api) 的搜索接口只需要网页端的开发者令牌, 该令牌会自动从
music.apple.com 的前端 JS 中提取并缓存; 但歌词接口还需要登录后的
``media-user-token``, 因此需要先配置 ``apple_music_media_user_token``。

配置方式: 浏览器登录 https://music.apple.com , 打开开发者工具 -> Application
-> Cookies -> https://music.apple.com , 复制 ``media-user-token`` 的值, 填入
设置中的 "Apple Music media-user-token" 或配置文件的
``apple_music_media_user_token`` 项。
"""

import base64
import json
import os
import re
import time
from datetime import datetime, timezone
from threading import Lock
from urllib.parse import urljoin

import httpx

from LDDC.common.data.cache import cache
from LDDC.common.data.config import cfg
from LDDC.common.exceptions import APIParamsError, APIRequestError, LyricsNotFoundError
from LDDC.common.models import (
    APIResultList,
    Artist,
    Language,
    LyricInfo,
    Lyrics,
    LyricsData,
    SearchInfo,
    SearchType,
    SongInfo,
    SongListInfo,
    SongListType,
    Source,
)
from LDDC.common.paths import config_dir
from LDDC.common.version import __version__
from LDDC.core.parser.ttml import ttml2data
from LDDC.core.parser.utils import judge_lyrics_type

from .models import CloudAPI

WEB_URL = "https://music.apple.com"
AMP_API_URL = "https://amp-api.music.apple.com/v1"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    f"(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 LDDC/{__version__}"
)
PAGE_SIZE = 20
_TOKEN_EXPIRE_MARGIN = 300  # 开发者令牌提前过期的时间, 单位为秒
_JWT_PATTERN = re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}")
_JS_PATTERN = re.compile(r'src="([^"]*assets/[^"]+\.js)"')

LANGUAGE_MAPPING = {
    "zh": Language.CHINESE,
    "ja": Language.JAPANESE,
    "ko": Language.KOREAN,
    "en": Language.ENGLISH,
}


def _decode_jwt_payload(token: str) -> dict:
    """解析 JWT 的载荷"""
    part = token.split(".")[1]
    part += "=" * (-len(part) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(part))
    except (ValueError, json.JSONDecodeError):
        return {}


def _format_artwork(url: str | None, size: int = 1000) -> str:
    if not url:
        return ""
    return url.replace("{w}x{h}", f"{size}x{size}")


def _release_time(value: str | None) -> int | None:
    if not value:
        return None
    try:
        return int(datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
    except ValueError:
        return None


class AppleMusicAPI(CloudAPI):
    source = Source.APPLE
    supported_search_types = (SearchType.SONG, SearchType.ALBUM)

    def __init__(self) -> None:
        self.client = httpx.Client(
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            },
            timeout=20,
            http2=True,
            follow_redirects=True,
        )
        self.token_lock = Lock()

    @property
    def storefront(self) -> str:
        storefront = str(cfg["apple_music_storefront"] or "cn").strip().lower()
        return storefront if re.fullmatch(r"[a-z]{2}", storefront) else "cn"

    def _get_media_user_token(self) -> str | None:
        token = (cfg["apple_music_media_user_token"] or os.environ.get("APPLE_MUSIC_MEDIA_USER_TOKEN", "")).strip()
        return token or None

    def _fetch_developer_token(self) -> tuple[str, float]:
        """从网页前端 JS 中提取开发者令牌"""
        headers = {"Accept": "text/html,application/xhtml+xml"}
        response = self.client.get(f"{WEB_URL}/{self.storefront}/", headers=headers)
        response.raise_for_status()
        if not (match := _JS_PATTERN.search(response.text)):
            msg = "获取 Apple Music 开发者令牌失败: 未能定位前端脚本"
            raise APIRequestError(msg)

        js_url = urljoin(f"{WEB_URL}/", match.group(1))
        response = self.client.get(js_url, headers={"Accept": "application/javascript"})
        response.raise_for_status()

        now = time.time()
        for token_match in _JWT_PATTERN.finditer(response.text):
            token = token_match.group(0)
            payload = _decode_jwt_payload(token)
            expire = payload.get("exp")
            if payload.get("iss") == "AMPWebPlay" and isinstance(expire, int) and expire > now:
                return token, float(expire)

        msg = "获取 Apple Music 开发者令牌失败: 前端脚本中没有可用的令牌"
        raise APIRequestError(msg)

    def _developer_token(self) -> str:
        cache_key = ("apple_music_developer_token", self.storefront)
        with self.token_lock:
            cached = cache.get(cache_key)
            if isinstance(cached, dict) and cached.get("expire", 0) > time.time() + _TOKEN_EXPIRE_MARGIN:
                return cached["token"]

            try:
                token, expire = self._fetch_developer_token()
            except httpx.HTTPError as e:
                msg = f"获取 Apple Music 开发者令牌失败: {e!s}"
                raise APIRequestError(msg) from e

            cache.set(cache_key, {"token": token, "expire": expire}, expire=max(int(expire - time.time()) - _TOKEN_EXPIRE_MARGIN, 60))
            return token

    def _headers(self, with_media_token: bool = False) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self._developer_token()}",
            "Origin": WEB_URL,
            "Referer": f"{WEB_URL}/{self.storefront}/",
        }
        if with_media_token and (media_token := self._get_media_user_token()):
            headers["media-user-token"] = media_token
        return headers

    def _request(self, path: str, params: dict | None = None, with_media_token: bool = False, allow_404: bool = False) -> dict:
        """请求 amp-api

        Args:
            path (str): 接口路径
            params (dict | None): 请求参数
            with_media_token (bool): 是否携带 media-user-token
            allow_404 (bool): 404 时返回空字典而不是抛出异常

        Returns:
            dict: 响应数据

        """
        url = f"{AMP_API_URL}/catalog/{self.storefront}{path}"
        try:
            response = self.client.get(url, params=params, headers=self._headers(with_media_token))
            if allow_404 and response.status_code == 404:
                return {}
            if response.status_code in (401, 403):
                msg = "Apple Music 凭据无效或已过期, 请检查 media-user-token 与商店地区"
                raise APIRequestError(msg)
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            msg = f"Apple Music API请求失败: {e.response.status_code}"
            raise APIRequestError(msg) from e
        except httpx.HTTPError as e:
            msg = f"Apple Music API请求失败: {e!s}"
            raise APIRequestError(msg) from e

        try:
            return json.loads(response.text)
        except json.JSONDecodeError as e:
            msg = "Apple Music API响应解析失败"
            raise APIRequestError(msg) from e

    def _parse_song_info(self, song: dict) -> SongInfo:
        attributes = song.get("attributes") or {}
        locale = str(attributes.get("audioLocale") or "").split("-")[0]
        return SongInfo(
            source=self.source,
            id=str(song["id"]),
            title=attributes.get("name"),
            artist=Artist([attributes["artistName"]]) if attributes.get("artistName") else None,
            album=attributes.get("albumName"),
            duration=attributes.get("durationInMillis"),
            language=LANGUAGE_MAPPING.get(locale, Language.OTHER),
        )

    def _parse_album_info(self, album: dict) -> SongListInfo:
        attributes = album.get("attributes") or {}
        return SongListInfo(
            source=self.source,
            type=SongListType.ALBUM,
            id=str(album["id"]),
            title=attributes.get("name", ""),
            imgurl=_format_artwork((attributes.get("artwork") or {}).get("url")),
            songcount=attributes.get("trackCount"),
            publishtime=_release_time(attributes.get("releaseDate")),
            author=attributes.get("artistName", ""),
        )

    def search(self, keyword: str, search_type: SearchType, page: int = 1) -> APIResultList[SongInfo] | APIResultList[SongListInfo]:
        """搜索歌曲/专辑

        Args:
            keyword (str): 搜索关键词
            search_type (SearchType): 搜索类型
            page (int, optional): 页码. Defaults to 1.

        Returns:
            APIResultList[SongInfo] | APIResultList[SongListInfo]: 搜索结果

        """
        if search_type not in self.supported_search_types:
            msg = f"不支持的搜索类型: {search_type}"
            raise NotImplementedError(msg)

        result_type = "songs" if search_type == SearchType.SONG else "albums"
        params = {
            "term": keyword,
            "types": result_type,
            "limit": PAGE_SIZE,
            "offset": (page - 1) * PAGE_SIZE,
        }
        data = self._request("/search", params)
        result = (data.get("results") or {}).get(result_type) or {}
        raw_items: list[dict] = result.get("data") or []

        start_index = (page - 1) * PAGE_SIZE
        if search_type == SearchType.SONG:
            items = [self._parse_song_info(song) for song in raw_items]
        else:
            items = [self._parse_album_info(album) for album in raw_items]

        # 接口没有返回总数, 有下一页时按页大小估算, 让"加载更多"可以继续工作
        total = start_index + len(items) + (PAGE_SIZE if result.get("next") else 0)
        info = SearchInfo(source=self.source, keyword=keyword, search_type=search_type, page=page)
        return APIResultList(items, info, (start_index, start_index + len(items) - 1, total))

    def get_songlist(self, songlist_info: SongListInfo) -> APIResultList[SongInfo]:
        """获取专辑内容

        Args:
            songlist_info (SongListInfo): 专辑信息

        Returns:
            APIResultList[SongInfo]: 专辑中的歌曲

        """
        data = self._request(f"/albums/{songlist_info.id}/tracks", {"limit": 100})
        songs = [self._parse_song_info(song) for song in data.get("data") or []]
        return APIResultList(songs, songlist_info, (0, len(songs) - 1, len(songs)))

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

        media_user_token = self._get_media_user_token()
        if not media_user_token:
            msg = (
                "未配置 Apple Music 凭据: 请在设置中填写 Apple Music 的 media-user-token, "
                f"或在 {config_dir / 'config.json'} 中设置 apple_music_media_user_token"
            )
            raise APIRequestError(msg)

        try:
            data = self._request(
                f"/songs/{info.id}/lyrics",
                {"l[lyrics]": "1", "extend": "ttmlLocalizations"},
                with_media_token=True,
                allow_404=True,
            )
        except APIRequestError as e:
            if "404" in str(e):
                msg = "Apple Music 没有该歌曲的歌词"
                raise LyricsNotFoundError(msg, info) from e
            raise

        items = data.get("data") or []
        if not items:
            msg = "Apple Music 没有该歌曲的歌词"
            raise LyricsNotFoundError(msg, info)

        attributes = items[0].get("attributes") or {}
        lyrics = Lyrics(info)
        lyrics.tags = {
            "ti": info.title or "",
            "ar": info.str_artist,
            "al": info.album or "",
            "by": "Apple Music",
        }

        data_orig = ttml2data(attributes.get("ttml") or "")
        if not data_orig:
            msg = "Apple Music 没有返回可解析的歌词"
            raise LyricsNotFoundError(msg, info)
        lyrics["orig"] = data_orig
        lyrics.types["orig"] = judge_lyrics_type(data_orig)

        if translation := self._parse_translation(attributes):
            lyrics["ts"] = translation
            lyrics.types["ts"] = judge_lyrics_type(translation)

        return lyrics

    @staticmethod
    def _parse_translation(attributes: dict) -> LyricsData | None:
        """解析歌词翻译(ttmlLocalizations)"""
        localizations = attributes.get("ttmlLocalizations") or {}
        if not isinstance(localizations, dict):
            return None
        candidates = [key for key in localizations if isinstance(key, str) and key.lower().startswith(("zh", "en"))]
        if not candidates:
            return None
        candidates.sort(key=lambda key: (not key.lower().startswith("zh"), key))
        data = ttml2data(str(localizations[candidates[0]]))
        return data or None

    def get_lyricslist(self, song_info: SongInfo) -> APIResultList[LyricInfo]:
        msg = "Apple Music API不支持获取歌词列表"
        raise NotImplementedError(msg)
