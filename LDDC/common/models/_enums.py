# SPDX-FileCopyrightText: Copyright (C) 2024-2025 沉默の金 <cmzj@cmzj.org>
# SPDX-License-Identifier: GPL-3.0-only

from enum import Enum
from typing import Any, TypeVar

try:
    from PySide6.QtCore import QCoreApplication
except ImportError:
    QCoreApplication = None
__all__ = ["Direction", "FileNameMode", "LyricsFormat", "LyricsType", "QrcType", "SaveMode", "SearchType", "SongListType"]


class Direction(Enum):
    LEFT = 1
    RIGHT = 2
    TOP = 3
    BOTTOM = 4
    TOP_LEFT = 5
    TOP_RIGHT = 6
    BOTTOM_LEFT = 7
    BOTTOM_RIGHT = 8


class SearchType(Enum):
    SONG = 0
    ALBUM = 1
    SONGLIST = 2
    ARTIST = 3
    LYRICS = 7


class LyricsFormat(Enum):
    VERBATIMLRC = 0
    LINEBYLINELRC = 1
    ENHANCEDLRC = 2
    SRT = 3
    ASS = 4
    QRC = 5
    KRC = 6
    YRC = 7
    JSON = 8

    @property
    def ext(self) -> str:
        match self:
            case LyricsFormat.VERBATIMLRC | LyricsFormat.LINEBYLINELRC | LyricsFormat.ENHANCEDLRC:
                return ".lrc"
            case LyricsFormat.SRT:
                return ".srt"
            case LyricsFormat.ASS:
                return ".ass"
            case LyricsFormat.QRC:
                return ".qrc"
            case LyricsFormat.KRC:
                return ".krc"
            case LyricsFormat.YRC:
                return ".yrc"
            case LyricsFormat.JSON:
                return ".json"
            case _:
                msg = f"Unknown lyrics format: {self}"
                raise ValueError(msg)


class LyricsType(Enum):
    PlainText = 0
    VERBATIM = 1
    LINEBYLINE = 2


class QrcType(Enum):
    LOCAL = 0
    CLOUD = 1


class Source(Enum):
    MULTI = 0
    QM = 1
    KG = 2
    NE = 3
    LRCLIB = 4
    SPOTIFY = 5
    APPLE = 6
    Local = 100

    def __str__(self) -> str:
        if not QCoreApplication:
            return self.name
        match self:
            case Source.MULTI:
                return QCoreApplication.translate("Source", "聚合")
            case Source.QM:
                return QCoreApplication.translate("Source", "QQ音乐")
            case Source.KG:
                return QCoreApplication.translate("Source", "酷狗音乐")
            case Source.NE:
                return QCoreApplication.translate("Source", "网易云音乐")
            case Source.LRCLIB:
                return QCoreApplication.translate("Source", "Lrclib")
            case Source.SPOTIFY:
                return QCoreApplication.translate("Source", "Spotify")
            case Source.APPLE:
                return QCoreApplication.translate("Source", "Apple Music")
            case Source.Local:
                return QCoreApplication.translate("Source", "本地")
            case _:
                return str(self.name)

    @property
    def supported_search_types(self) -> tuple[SearchType, ...]:
        match self:
            case Source.MULTI:
                return (SearchType.SONG, SearchType.ALBUM, SearchType.SONGLIST)
            case Source.QM:
                return (SearchType.SONG, SearchType.ALBUM, SearchType.SONGLIST)
            case Source.KG:
                return (SearchType.SONG, SearchType.ALBUM, SearchType.SONGLIST)
            case Source.NE:
                return (SearchType.SONG, SearchType.ALBUM, SearchType.SONGLIST)
            case Source.LRCLIB | Source.SPOTIFY:
                return (SearchType.SONG,)
            case Source.APPLE:
                return (SearchType.SONG, SearchType.ALBUM)
            case _:
                return ()


class TranslateSource(Enum):
    BING = 0
    GOOGLE = 1
    OPENAI = 2


class TranslateTargetLanguage(Enum):
    SIMPLIFIED_CHINESE = 0
    TRADITIONAL_CHINESE = 1
    ENGLISH = 2
    JAPANESE = 3
    KOREAN = 4
    SPANISH = 5
    FRENCH = 6
    PORTUGUESE = 7
    GERMAN = 8
    RUSSIAN = 9

    @classmethod
    def from_setting(cls, value: str) -> "TranslateTargetLanguage":
        """从配置值解析翻译目标语言

        兼容两种配置值:
        1. 枚举名称(如 ``TRADITIONAL_CHINESE``),新版本使用
        2. 界面上显示的本地化名称(如 ``繁體中文``),旧版本使用

        Args:
            value (str): 配置中的值

        Returns:
            TranslateTargetLanguage: 目标语言

        """
        if value in cls.__members__:
            return cls[value]
        return _TRANSLATE_TARGET_LANGUAGE_ALIASES.get(value, cls.SIMPLIFIED_CHINESE)


# 旧版本配置中保存的本地化名称到枚举的映射
_TRANSLATE_TARGET_LANGUAGE_ALIASES = {
    "简体中文": TranslateTargetLanguage.SIMPLIFIED_CHINESE,
    "簡體中文": TranslateTargetLanguage.SIMPLIFIED_CHINESE,
    "繁体中文": TranslateTargetLanguage.TRADITIONAL_CHINESE,
    "繁體中文": TranslateTargetLanguage.TRADITIONAL_CHINESE,
    "英语": TranslateTargetLanguage.ENGLISH,
    "英語": TranslateTargetLanguage.ENGLISH,
    "English": TranslateTargetLanguage.ENGLISH,
    "日语": TranslateTargetLanguage.JAPANESE,
    "日語": TranslateTargetLanguage.JAPANESE,
    "日本語": TranslateTargetLanguage.JAPANESE,
    "韩语": TranslateTargetLanguage.KOREAN,
    "韓語": TranslateTargetLanguage.KOREAN,
    "한국어": TranslateTargetLanguage.KOREAN,
    "西班牙语": TranslateTargetLanguage.SPANISH,
    "西班牙語": TranslateTargetLanguage.SPANISH,
    "Español": TranslateTargetLanguage.SPANISH,
    "法语": TranslateTargetLanguage.FRENCH,
    "法語": TranslateTargetLanguage.FRENCH,
    "Français": TranslateTargetLanguage.FRENCH,
    "葡萄牙语": TranslateTargetLanguage.PORTUGUESE,
    "葡萄牙語": TranslateTargetLanguage.PORTUGUESE,
    "Português": TranslateTargetLanguage.PORTUGUESE,
    "德语": TranslateTargetLanguage.GERMAN,
    "德語": TranslateTargetLanguage.GERMAN,
    "Deutsch": TranslateTargetLanguage.GERMAN,
    "俄语": TranslateTargetLanguage.RUSSIAN,
    "俄語": TranslateTargetLanguage.RUSSIAN,
    "Русский": TranslateTargetLanguage.RUSSIAN,
}


class Language(Enum):
    INSTRUMENTAL = 0
    OTHER = 1

    CHINESE = 2
    ENGLISH = 3
    JAPANESE = 4
    KOREAN = 5


class SongListType(Enum):
    ALBUM = 0
    SONGLIST = 1


T = TypeVar("T", bound=Enum)


def get_enum(enum_type: type[T], value: Any) -> T:
    if isinstance(value, enum_type):
        return value
    if isinstance(value, str) and value in enum_type.__members__:
        return enum_type[value]
    return enum_type(value)


class FileNameMode(Enum):
    # 歌曲/格式
    FORMAT_BY_LYRICS = 0
    FORMAT_BY_SONG = 1
    SONG = 2


class SaveMode(Enum):
    # 镜像/歌曲/指定
    MIRROR = 0
    SONG = 1
    SPECIFY = 2
