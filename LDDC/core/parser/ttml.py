# SPDX-FileCopyrightText: Copyright (C) 2024-2025 沉默の金 <cmzj@cmzj.org>
# SPDX-License-Identifier: GPL-3.0-only
"""Apple Music TTML 歌词解析

Apple Music 的歌词以 TTML(Timed Text Markup Language) 格式返回, 逐行时间戳在
``<p>`` 标签上, 逐字时间戳在 ``<span>`` 标签上。
"""

import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator

from LDDC.common.models import LyricsData, LyricsLine, LyricsWord

_TIME_PATTERN = re.compile(r"^(?:(?P<h>\d+):)?(?:(?P<m>\d+):)?(?P<s>\d+(?:\.\d+)?)$")
# 背景和声等角色标记
_ROLE_ATTRS = ("{http://www.w3.org/ns/ttml#metadata}role", "role")


def _localname(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def ttml_time2ms(value: str | None) -> int | None:
    """把 TTML 的时间转换为毫秒

    支持 ``12.345``、``0:12.345``、``00:00:12.345`` 三种写法。

    Args:
        value (str | None): TTML 的时间

    Returns:
        int | None: 毫秒, 无法解析时为 None

    """
    if not value:
        return None
    match = _TIME_PATTERN.match(value.strip())
    if not match:
        return None
    hours = int(match.group("h") or 0)
    minutes = int(match.group("m") or 0)
    seconds = float(match.group("s"))
    return round((hours * 3600 + minutes * 60 + seconds) * 1000)


def _parse_time(element: ET.Element) -> int | None:
    return ttml_time2ms(element.get("begin"))


def _parse_end(element: ET.Element) -> int | None:
    return ttml_time2ms(element.get("end"))


def _role(element: ET.Element) -> str | None:
    for attr in _ROLE_ATTRS:
        if (value := element.get(attr)) is not None:
            return value
    return None


def _words_of(paragraph: ET.Element, start: int | None, end: int | None) -> list[LyricsWord]:
    """获取一个歌词行的逐字信息"""
    words: list[LyricsWord] = []
    for span in paragraph:
        if _localname(span.tag) != "span":
            continue
        word_start = _parse_time(span)
        word_end = _parse_end(span)
        text = "".join(span.itertext())
        if text == "":
            continue
        words.append(
            LyricsWord(
                start if word_start is None else word_start,
                end if word_end is None else word_end,
                text,
            ),
        )
    if not words:
        text = "".join(paragraph.itertext())
        if text != "":
            words.append(LyricsWord(start, end, text))
    return words


def _iter_paragraphs(
    element: ET.Element,
    inherited_start: int | None = None,
    inherited_end: int | None = None,
) -> Iterator[LyricsLine]:
    """遍历 TTML 中的歌词行, 继承 div 上的时间信息"""
    for child in element:
        name = _localname(child.tag)
        if name == "div":
            div_start = _parse_time(child)
            div_end = _parse_end(child)
            yield from _iter_paragraphs(
                child,
                div_start if div_start is not None else inherited_start,
                div_end if div_end is not None else inherited_end,
            )
        elif name == "p":
            start = _parse_time(child)
            end = _parse_end(child)
            start = inherited_start if start is None else start
            end = inherited_end if end is None else end
            if end is not None and (start is None or end <= start):
                end = None
            words = _words_of(child, start, end)
            if not words or not "".join(word.text for word in words).strip():
                continue
            yield LyricsLine(start, end, words)


def ttml2data(ttml: str) -> LyricsData:
    """把 Apple Music 的 TTML 歌词转换为 LyricsData

    Args:
        ttml (str): TTML 文本

    Returns:
        LyricsData: 歌词数据

    """
    data = LyricsData([])
    if not ttml.strip():
        return data
    try:
        root = ET.fromstring(ttml)  # noqa: S314  # 歌词数据来自 Apple Music 接口
    except ET.ParseError:
        return data

    body = root
    for element in root.iter():
        if _localname(element.tag) == "body":
            body = element
            break

    data.extend(_iter_paragraphs(body))
    return data
