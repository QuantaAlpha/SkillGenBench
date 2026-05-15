#!/usr/bin/env python3
"""Minimal FunASR rich transcription postprocess compatibility layer."""

from __future__ import annotations


EMO_DICT = {
    "<|HAPPY|>": "😊",
    "<|SAD|>": "😔",
    "<|ANGRY|>": "😡",
    "<|NEUTRAL|>": "",
    "<|FEARFUL|>": "😰",
    "<|DISGUSTED|>": "🤢",
    "<|SURPRISED|>": "😮",
}

EVENT_DICT = {
    "<|BGM|>": "🎼",
    "<|Speech|>": "",
    "<|Applause|>": "👏",
    "<|Laughter|>": "😀",
    "<|Cry|>": "😭",
    "<|Sneeze|>": "🤧",
    "<|Breath|>": "",
    "<|Cough|>": "🤧",
}

LANG_DICT = {
    "<|zh|>": "<|lang|>",
    "<|en|>": "<|lang|>",
    "<|yue|>": "<|lang|>",
    "<|ja|>": "<|lang|>",
    "<|ko|>": "<|lang|>",
    "<|nospeech|>": "<|lang|>",
}

EMOJI_DICT = {
    "<|nospeech|><|Event_UNK|>": "❓",
    "<|zh|>": "",
    "<|en|>": "",
    "<|yue|>": "",
    "<|ja|>": "",
    "<|ko|>": "",
    "<|nospeech|>": "",
    "<|HAPPY|>": "😊",
    "<|SAD|>": "😔",
    "<|ANGRY|>": "😡",
    "<|NEUTRAL|>": "",
    "<|BGM|>": "🎼",
    "<|Speech|>": "",
    "<|Applause|>": "👏",
    "<|Laughter|>": "😀",
    "<|FEARFUL|>": "😰",
    "<|DISGUSTED|>": "🤢",
    "<|SURPRISED|>": "😮",
    "<|Cry|>": "😭",
    "<|EMO_UNKNOWN|>": "",
    "<|Sneeze|>": "🤧",
    "<|Breath|>": "",
    "<|Cough|>": "😷",
    "<|Sing|>": "",
    "<|Speech_Noise|>": "",
    "<|withitn|>": "",
    "<|woitn|>": "",
    "<|GBG|>": "",
    "<|Event_UNK|>": "",
}

EMO_SET = {"😊", "😔", "😡", "😰", "🤢", "😮"}
EVENT_SET = {"🎼", "👏", "😀", "😭", "🤧", "😷"}


def format_str_v2(text: str) -> str:
    sptk_dict: dict[str, int] = {}
    for token in EMOJI_DICT:
        sptk_dict[token] = text.count(token)
        text = text.replace(token, "")

    emo = "<|NEUTRAL|>"
    for token in EMO_DICT:
        if sptk_dict[token] > sptk_dict[emo]:
            emo = token

    for token in EVENT_DICT:
        if sptk_dict[token] > 0:
            text = EVENT_DICT[token] + text
    text = text + EMO_DICT[emo]

    for emoji in EMO_SET.union(EVENT_SET):
        text = text.replace(" " + emoji, emoji)
        text = text.replace(emoji + " ", emoji)
    return text.strip()


def rich_transcription_postprocess(text: str) -> str:
    def get_emo(value: str) -> str | None:
        return value[-1] if value and value[-1] in EMO_SET else None

    def get_event(value: str) -> str | None:
        return value[0] if value and value[0] in EVENT_SET else None

    text = text.replace("<|nospeech|><|Event_UNK|>", "❓")
    for lang in LANG_DICT:
        text = text.replace(lang, "<|lang|>")

    segments = [format_str_v2(segment).strip(" ") for segment in text.split("<|lang|>")]
    new_text = " " + segments[0]
    current_event = get_event(new_text)

    for segment in segments[1:]:
        if len(segment) == 0:
            continue
        if get_event(segment) == current_event and get_event(segment) is not None:
            segment = segment[1:]
        if len(segment) == 0:
            continue
        current_event = get_event(segment)
        if get_emo(segment) is not None and get_emo(segment) == get_emo(new_text):
            new_text = new_text[:-1]
        new_text += segment.strip().lstrip()

    new_text = new_text.replace("The.", " ")
    return new_text.strip()
