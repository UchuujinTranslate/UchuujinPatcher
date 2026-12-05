# Typography fixes applied to translated text before it is encoded.
#
# The translations keep some Japanese conventions that look wrong in the
# English font: "……" (two ellipsis glyphs, six dots), "......" and "…." for a
# pause, "! ?" for "！？", and "--" or "——" for a long dash. The translation
# files are left as they are; this only changes what is written to the game.
import re

NEWLINE = r"(?:\\n|\n)"

RULES = [
    # Japanese punctuation has no space after it ("Sir！#94")
    (re.compile(r"([！？。、，])(?=[A-Za-z0-9#\"(])"), r"\1 "),
    # spaces at the start or end of a row only make the row wider
    (re.compile(r" +(" + NEWLINE + ")"), r"\1"),
    (re.compile("(" + NEWLINE + r") +"), r"\1"),
    (re.compile(r" {2,}"), " "),
    # any run of periods and ellipses is one ellipsis
    (re.compile(r"[.…]*…[.…]*|\.{2,}"), "…"),
    # "! ?" and "… !" are a single mark in Japanese
    (re.compile(r"(?<=[!?…！？]) +(?=[!?！？])"), ""),
    # long dashes, also the Japanese long vowel mark used as one ("yeーー")
    (re.compile(r"-{2,}|—{2,}|―{2,}|ー+"), "—"),
]


def clean(text):
    for pattern, replacement in RULES:
        text = pattern.sub(replacement, text)
    return text
