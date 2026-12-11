# SPDX-FileCopyrightText: Copyright (C) 2024-2025 沉默の金 <cmzj@cmzj.org>
# SPDX-License-Identifier: GPL-3.0-only

from LDDC.common.models import MultiLyricsData, get_full_timestamps_lyrics_data
from LDDC.common.time import get_divmod_time

from .share import fill_missing_end_times, get_lyrics_lines


def ms2srt_timestamp(ms: int) -> str:
    h, m, s, ms = get_divmod_time(ms)

    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(ms):03d}"


def srt_converter(lyrics_dict: MultiLyricsData,
                  langs_mapping: dict[str, dict[int, int]],
                  langs_order: list[str],
                  duration: int | None) -> str:

    srt_text = ""
    duration_ms = duration * 1000 if duration is not None else None
    lyrics_orig = get_full_timestamps_lyrics_data(lyrics_dict["orig"], duration=duration_ms, only_line=True)
    # 最后一行可能没有结束时间, 需要补全, 否则会丢失最后一句歌词
    lyrics_orig = fill_missing_end_times(lyrics_orig, duration_ms)

    index = 0
    for orig_i, orig_line in enumerate(lyrics_orig):
        orig_start, orig_end = orig_line[0], orig_line[1]
        if orig_start is None or orig_end is None:
            continue
        index += 1
        srt_text += f"{index}\n{ms2srt_timestamp(orig_start)} --> {ms2srt_timestamp(orig_end)}\n"

        for lyrics_line, _ in get_lyrics_lines(lyrics_dict, langs_order, orig_i, orig_line, langs_mapping):
            srt_text += "".join([word.text for word in lyrics_line.words if word.text != ""]) + "\n"

        srt_text += "\n"

    return srt_text
