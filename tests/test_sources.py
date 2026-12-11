# SPDX-FileCopyrightText: Copyright (C) 2024-2025 沉默の金 <cmzj@cmzj.org>
# SPDX-License-Identifier: GPL-3.0-only
"""新增歌词源与格式转换的离线测试(不访问网络)"""

from LDDC.common.models import Lyrics, LyricsFormat, SongInfo, Source, TranslateTargetLanguage
from LDDC.core.api.lyrics.spotify import lines2data
from LDDC.core.parser.lrc import lrc2data
from LDDC.core.parser.ttml import ttml2data
from LDDC.core.parser.utils import judge_lyrics_type

APPLE_TTML = """<?xml version="1.0" encoding="UTF-8"?>
<tt xmlns="http://www.w3.org/ns/ttml" xmlns:ttm="http://www.w3.org/ns/ttml#metadata">
<body>
<div begin="1.000" end="20.000">
<p begin="1.500" end="4.000"><span begin="1.500" end="2.000">Hello</span><span begin="2.000" end="2.600"> world</span></p>
<p end="9.000"><span begin="4.500" end="5.000">inherit</span><span begin="5.000" end="5.400"> begin</span></p>
</div>
</body>
</tt>
"""


def test_ttml2data() -> None:
    """Apple Music 的 TTML 应解析出逐行与逐字时间戳"""
    data = ttml2data(APPLE_TTML)

    assert len(data) == 2
    assert data[0].start == 1500
    assert data[0].end == 4000
    assert [word.text for word in data[0].words] == ["Hello", " world"]
    assert data[0].words[1].start == 2000

    # 第二行没有 begin, 应继承 div 的 begin, end 使用自身的时间
    assert data[1].start == 1000
    assert data[1].end == 9000


def test_ttml2data_invalid() -> None:
    """非法 TTML 不应抛出异常"""
    assert len(ttml2data("not a ttml")) == 0
    assert len(ttml2data("")) == 0


def test_spotify_lines2data() -> None:
    """Spotify 的逐字歌词应转换为逐字时间戳"""
    data = lines2data(
        [
            {
                "startTimeMs": "1000",
                "endTimeMs": "2600",
                "words": "Hello world",
                "syllables": [
                    {"startTimeMs": "1000", "endTimeMs": "2000", "words": "Hello"},
                    {"startTimeMs": "2000", "endTimeMs": "2600", "words": " world"},
                ],
            },
            {"startTimeMs": "3000", "endTimeMs": "0", "words": "no end", "syllables": []},
        ],
    )

    assert len(data) == 2
    assert data[0].start == 1000
    assert data[0].end == 2600
    assert [word.text for word in data[0].words] == ["Hello", " world"]
    # 结束时间为 0 时按未知处理
    assert data[1].end is None


def test_srt_keeps_last_line() -> None:
    """只有逐行时间戳的 LRC 转换为 SRT 时不应丢失最后一行(#89)"""
    _, lines = lrc2data("[00:01.00]first line\n[00:05.00]last line")
    lyrics = Lyrics(SongInfo(source=Source.Local, title="test"))
    lyrics["orig"] = lines
    lyrics.types["orig"] = judge_lyrics_type(lines)

    srt = lyrics.to(LyricsFormat.SRT, ["orig"])

    assert "first line" in srt
    assert "last line" in srt
    assert srt.strip().endswith("last line")


def test_translate_target_language_from_setting() -> None:
    """翻译目标语言应兼容旧版本保存的本地化名称(#92)"""
    assert TranslateTargetLanguage.from_setting("繁體中文") is TranslateTargetLanguage.TRADITIONAL_CHINESE
    assert TranslateTargetLanguage.from_setting("简体中文") is TranslateTargetLanguage.SIMPLIFIED_CHINESE
    assert TranslateTargetLanguage.from_setting("TRADITIONAL_CHINESE") is TranslateTargetLanguage.TRADITIONAL_CHINESE
    assert TranslateTargetLanguage.from_setting("unknown") is TranslateTargetLanguage.SIMPLIFIED_CHINESE
