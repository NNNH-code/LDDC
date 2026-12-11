# SPDX-FileCopyrightText: Copyright (C) 2024-2025 沉默の金 <cmzj@cmzj.org>
# SPDX-License-Identifier: GPL-3.0-only
import statistics

from LDDC.common.models import LyricsData, LyricsLine, MultiLyricsData
from LDDC.common.utils import has_content

DEFAULT_LINE_DURATION_MS = 5000  # 无法推算行时长时使用的默认值
MIN_LINE_DURATION_MS = 1000
MAX_LINE_DURATION_MS = 15000


def get_lyrics_lines(lyrics_dict: MultiLyricsData,
                     langs_order: list[str],
                     orig_i: int,
                     orig_line: LyricsLine,
                     langs_mapping: dict[str, dict[int, int]],
                     last_ref_line_time_sty: int = 0) -> list[tuple[LyricsLine, bool]]:
    """获取歌词同一句歌词所有语言类型的行列表"""
    lyrics_lines = []
    for i, lang in enumerate(langs_order):
        if lang == "orig":
            lyrics_line = orig_line
        else:
            index = langs_mapping[lang].get(orig_i)
            if index is None:
                continue
            lyrics_line = lyrics_dict[lang][index]

        if has_content("".join([word.text for word in lyrics_line.words if word.text != ""])):
            lyrics_lines.append((lyrics_line, bool(last_ref_line_time_sty == 1 and i == len(langs_order) - 1 and len(lyrics_line.words) == 1)))
    return lyrics_lines


def fill_missing_end_times(lines: LyricsData, duration_ms: int | None = None) -> LyricsData:
    """补全缺少结束时间的歌词行

    只有逐行时间戳的 LRC 在转换时最后一行通常没有结束时间, 直接跳过会导致
    转换后的 SRT/ASS 丢失最后一句歌词, 这里按其它行的平均时长估算。

    Args:
        lines (LyricsData): 歌词行
        duration_ms (int | None): 歌曲时长(毫秒), 已知时用于最后一行

    Returns:
        LyricsData: 补全后的歌词行

    """
    known_durations = [line.end - line.start for line in lines if line.start is not None and line.end is not None and line.end > line.start]
    reference = round(statistics.median(known_durations)) if known_durations else DEFAULT_LINE_DURATION_MS
    reference = min(max(reference, MIN_LINE_DURATION_MS), MAX_LINE_DURATION_MS)

    result = LyricsData([])
    for i, (line_start, line_end, words) in enumerate(lines):
        end = line_end
        if line_start is not None and end is None:
            end = line_start + reference
            if i + 1 < len(lines) and (next_start := lines[i + 1].start) is not None and next_start > line_start:
                end = min(end, next_start)
            elif i + 1 == len(lines) and duration_ms is not None and duration_ms > line_start:
                end = duration_ms
        result.append(LyricsLine(line_start, end, words))
    return result

