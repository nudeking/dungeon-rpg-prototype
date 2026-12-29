"""UI strings for Japanese / English.

Layout rule: every label is wrapped to its box width (core.ui_text),
so longer English text wraps instead of overflowing. New UI text
should be added here in both languages, not hard-coded in main.py.
"""
from __future__ import annotations

STRINGS = {
    "ja": {
        "town": "街", "expedition": "潜行中", "result": "潜行結果",
        "start": "潜行開始", "mercenary": "傭兵を入れ替える",
        "job_change": "ジョブ変更（無料）", "back": "戻る",
        "touch_target": "タッチで対象", "next_place": "次に進める",
        "passed": "通過済", "danger": "危険度",
        "choose_action": "[1] 行動を選ぶ", "choose_target": "[2] 敵をタッチ",
    },
    "en": {
        "town": "Town", "expedition": "Expedition", "result": "Result",
        "start": "Begin expedition", "mercenary": "Swap mercenary",
        "job_change": "Change job (free)", "back": "Back",
        "touch_target": "Tap to target", "next_place": "Can advance",
        "passed": "Passed", "danger": "Danger",
        "choose_action": "[1] Choose action", "choose_target": "[2] Tap an enemy",
    },
}


def t(key: str, lang: str = "ja") -> str:
    return STRINGS.get(lang, STRINGS["ja"]).get(key, STRINGS["ja"].get(key, key))
