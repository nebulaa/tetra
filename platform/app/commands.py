"""Comparing a typed shell command with the ones an exercise accepts.

Nothing here runs anything. A line is split the way a shell would split it, then
compared by meaning: `ls -la`, `ls -al` and `ls -l -a` are the same command.
"""

from __future__ import annotations

import shlex
from collections import Counter

# Programs whose options are whole words after one dash, so `-name` is not `-n -a -m -e`.
_WORD_OPTIONS = frozenset({"find", "openssl", "terraform"})
_OPERATORS = "|<>&;"
MAX_LINE = 300


class CommandError(ValueError):
    """The line cannot be read as a command. The message is safe to show the learner."""


def parse(line: str) -> list[dict]:
    """The commands and operators in a line, in order. Options are counted, because their order rarely matters."""
    if len(line) > MAX_LINE:
        raise CommandError("That line is too long.")
    lexer = shlex.shlex(line, posix=True, punctuation_chars=_OPERATORS)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError as exc:
        raise CommandError("A quote is not closed.") from exc
    out: list[dict] = []
    fresh = True
    for word in words:
        if word and set(word) <= set(_OPERATORS):
            out.append({"program": word, "options": Counter(), "args": []})
            fresh = True
        elif fresh:
            out.append({"program": word, "options": Counter(), "args": []})
            fresh = False
        else:
            _add(out[-1], word)
    return out


def _add(command: dict, word: str) -> None:
    if len(word) < 2 or not word.startswith("-"):
        # A trailing slash on a folder or an address changes nothing here.
        command["args"].append(word.rstrip("/") or word)
    elif word.startswith("--") or command["program"] in _WORD_OPTIONS:
        command["options"][word] += 1
    else:
        command["options"].update(f"-{letter}" for letter in word[1:])


def compare(line: str, accepted: list[str], extra: list[str]) -> str:
    """"" when the line does the job. Otherwise what is off, without giving the command away.

    `extra` are options that may be added and change nothing that matters.
    """
    typed = parse(line)
    if not typed:
        return "Type a command."
    closest = min((_differences(typed, parse(option), set(extra)) for option in accepted), key=lambda found: found[0])
    return closest[1]


def _differences(typed: list[dict], wanted: list[dict], extra: set[str]) -> tuple[int, str]:
    """How far off, and in words. A smaller number is closer."""
    if typed[0]["program"] != wanted[0]["program"]:
        return 100, f"{typed[0]['program']} is not the command for this."
    if [c["program"] for c in typed] != [c["program"] for c in wanted]:
        return 50, f"{typed[0]['program']} is right. What comes after it is not."
    missing, surplus, args = 0, [], False
    for mine, theirs in zip(typed, wanted):
        missing += sum((theirs["options"] - mine["options"]).values())
        surplus += [option for option in mine["options"] - theirs["options"] if option not in extra]
        args = args or mine["args"] != theirs["args"]
    size = missing + len(surplus) + 2 * args
    if surplus:
        return size, f"Right command, but {surplus[0]} is not what you need."
    if missing:
        return size, f"Right command. {'An option is' if missing == 1 else f'{missing} options are'} missing."
    if args:
        return size, "Right command and options. Check what you point it at."
    return 0, ""
