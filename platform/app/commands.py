"""Comparing a typed shell command with the ones an exercise accepts.

Nothing here runs anything. A line is split the way a shell would split it, then
reduced to what it means: `ls -la`, `ls --all -l` and `sudo /bin/ls -a -l` are the
same command here. It knows the programs the exercises use, and only their common
options. A program it does not know is compared word by word.
"""

from __future__ import annotations

import re
import shlex

_OPERATORS = "|<>&;"
MAX_LINE = 300

# Options whose value is attached or comes next, as in `-n 20`, `-n20` and `-H "a: b"`. See also _valued.
_VALUED = {
    "base64": "w", "checkov": "dfc", "conftest": "po", "curl": "HXoduAmb", "cut": "dfc", "dig": "tp", "gh": "Rqfb", "gitleaks": "sr",
    "grep": "emABC", "grype": "of", "head": "nc", "kubectl": "nolfc", "kyverno": "r", "modelscan": "p", "opa": "di", "pip": "ri",
    "pip-audit": "r", "semgrep": "c", "shasum": "a", "sort": "kt", "syft": "o", "tail": "nc", "trivy": "sfo",
}
_LONG = {
    "base64": {"decode": "d", "wrap": "w"},
    "checkov": {"directory": "d", "file": "f", "check": "c"},
    "conftest": {"policy": "p", "output": "o"},
    "curl": {
        "include": "i", "show-headers": "i", "header": "H", "verbose": "v", "silent": "s", "show-error": "S", "request": "X",
        "output": "o", "location": "L", "head": "I", "data": "d", "user": "u", "max-time": "m", "insecure": "k", "cookie": "b",
    },
    "cut": {"delimiter": "d", "fields": "f"},
    "docker": {
        "user": "u", "volume": "v", "env": "e", "memory": "m", "publish": "p", "workdir": "w", "interactive": "i", "tty": "t",
        "detach": "d", "tag": "t", "file": "f", "format": "f", "quiet": "q", "all": "a",
    },
    "gh": {"repo": "R", "jq": "q", "raw-field": "f", "body": "b"},
    "git": {"patch": "p", "message": "m", "gpg-sign": "S", "max-count": "n", "verbose": "v"},
    "gitleaks": {"source": "s", "report-path": "r", "verbose": "v"},
    "grep": {
        "recursive": "r", "line-number": "n", "ignore-case": "i", "count": "c", "fixed-strings": "F", "extended-regexp": "E",
        "word-regexp": "w", "with-filename": "H", "regexp": "e", "files-with-matches": "l", "invert-match": "v", "only-matching": "o",
    },
    "grype": {"output": "o", "fail-on": "f"},
    "head": {"lines": "n", "bytes": "c"},
    "jq": {"raw-output": "r", "compact-output": "c", "exit-status": "e", "slurp": "s"},
    "kubectl": {
        "namespace": "n", "output": "o", "selector": "l", "filename": "f", "container": "c", "all-namespaces": "A",
        "stdin": "i", "tty": "t",
    },
    "kyverno": {"resource": "r"},
    "ls": {"all": "a", "human-readable": "h"},
    "modelscan": {"path": "p"},
    "netstat": {"tcp": "t", "listening": "l", "numeric": "n", "programs": "p"},
    "opa": {"data": "d", "input": "i", "verbose": "v"},
    "pip": {"requirement": "r", "index-url": "i"},
    "pip-audit": {"requirement": "r"},
    "semgrep": {"config": "c"},
    "shasum": {"algorithm": "a"},
    "sort": {"reverse": "r", "numeric-sort": "n", "unique": "u", "key": "k"},
    "ss": {"tcp": "t", "listening": "l", "numeric": "n", "processes": "p"},
    "syft": {"output": "o"},
    "tail": {"follow": "f", "lines": "n"},
    "trivy": {"severity": "s", "format": "f", "output": "o"},
    "uniq": {"count": "c"},
    "wc": {"lines": "l"},
}
# Long options that take a value and have no short form.
_TAKES = {
    "checkov": {"framework", "skip-check"},
    "cosign": {"key", "certificate-identity", "certificate-identity-regexp", "certificate-oidc-issuer", "type", "predicate", "bundle", "signature", "certificate"},
    "docker": {"cap-drop", "cap-add", "security-opt", "network", "name", "pids-limit", "cpus", "platform", "entrypoint", "tmpfs", "secret", "runtime", "since", "tail", "filter"},
    "garak": {"spec", "target_type", "target_name", "model_type", "model_name", "probes"},
    "gh": {"json", "method"},
    "git": {"since", "until", "author", "format", "pretty", "diff-filter"},
    "hf": {"revision", "include", "exclude", "local-dir"},
    "kubectl": {"as", "from-literal", "from-file", "verb", "resource", "image", "sort-by", "field-selector", "since", "tail", "to-revision", "dry-run", "serviceaccount", "role", "clusterrole"},
    "npm": {"omit", "audit-level", "registry"},
    "pip": {"only-binary", "no-binary", "extra-index-url"},
    "slsa-verifier": {"source-uri", "provenance-path", "source-tag", "source-branch", "builder-id"},
    "trivy": {"exit-code", "scanners", "ignorefile", "vuln-type", "pkg-types"},
    "trufflehog": {"results", "since-commit", "branch"},
}
# Options of `aws` without a value. Every other one takes the words up to the next option.
_AWS_ALONE = {
    "recursive", "no-sign-request", "no-cli-pager", "dryrun", "dry-run", "no-dry-run", "with-decryption", "no-paginate", "debug",
    "is-multi-region-trail", "enable-log-file-validation", "force-delete-without-recovery", "enable-key-rotation",
}
# Options that say where or how to print, and never change what is asked.
_HARMLESS = {"aws": {"--region", "--profile", "--output", "--no-cli-pager"}, "kubectl": {"--context"}, "git": {"--no-pager"}}
# Programs where every word is read in order, options too.
_IN_ORDER = ("find", "python", "python3")
_KUBERNETES = {
    "po": "pods", "pod": "pods", "svc": "services", "service": "services", "ns": "namespaces", "namespace": "namespaces",
    "sa": "serviceaccounts", "serviceaccount": "serviceaccounts", "netpol": "networkpolicies", "networkpolicy": "networkpolicies",
    "deploy": "deployments", "deployment": "deployments", "secret": "secrets", "no": "nodes", "node": "nodes", "role": "roles",
    "rolebinding": "rolebindings", "clusterrole": "clusterroles", "clusterrolebinding": "clusterrolebindings",
    "ds": "daemonsets", "daemonset": "daemonsets", "cm": "configmaps", "configmap": "configmaps",
}
# Programs that take a folder, where a trailing slash changes nothing.
_FOLDERS = ("ls", "grep")


class CommandError(ValueError):
    """The line cannot be read as a command. The message is safe to show the learner."""


def parse(line: str) -> list[dict]:
    """The commands and operators in a line, in order."""
    if len(line) > MAX_LINE:
        raise CommandError("That line is too long.")
    lexer = shlex.shlex(line, posix=True, punctuation_chars=_OPERATORS)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError as exc:
        raise CommandError("The line ends in a backslash." if "escape" in str(exc) else "A quote is not closed.") from exc
    parts: list[list[str]] = [[]]
    for word in words:
        if word and set(word) <= set(_OPERATORS):
            parts += [[word], []]
        else:
            parts[-1].append(word)
    return _joined([_command(part) for part in parts if part])


def _joined(commands: list[dict]) -> list[dict]:
    """`grep x < file` and `cat file | grep x` both read the file, like `grep x file`."""
    if len(commands) >= 3 and commands[1]["program"] == "<" and not commands[2]["options"] and not commands[2]["args"]:
        commands[0]["args"].append(commands[2]["program"].removeprefix("./"))
        return commands[:1] + commands[3:]
    if len(commands) >= 3 and commands[1]["program"] == "|" and commands[0]["program"] == "cat":
        cat, reader = commands[0], commands[2]
        if len(cat["args"]) == 1 and not cat["options"] and reader["program"] in ("grep", "base64", "tail", "head", "jq", "cut", "sort", "wc"):
            reader["args"].append(cat["args"][0])
            return commands[2:]
    return commands


def _valued(program: str, words: list[str]) -> str:
    """The letters that take a value. For git and docker that depends on the subcommand."""
    subcommand = next((word for word in words if not word.startswith("-")), "")
    if program == "git":
        return "SGn" if subcommand == "log" else "m"
    if program == "docker":
        return {"run": "uvempw", "exec": "uew", "build": "tf", "network": ""}.get(subcommand, "fn")
    return _VALUED.get(program, "")


def _command(words: list[str]) -> dict:
    if words[0] == "sudo" and len(words) > 1:
        words = words[1:]
    program, rest = words[0].rsplit("/", 1)[-1] or words[0], words[1:]
    options: set[str] = set()
    args: list[str] = []
    if program in _IN_ORDER:
        return {"program": "python3" if program == "python" else program, "options": options, "args": _args(program, rest)}
    valued, long, takes = _valued(program, rest), _LONG.get(program, {}), _TAKES.get(program, set())

    def option(letter: str, value: str | None = None) -> None:
        if program == "grep" and letter == "e" and value is not None:
            args.insert(0, value)
        elif program == "dig" and letter == "t" and value is not None:
            args.append(value)
        else:
            options.add(f"-{letter}" if value is None else f"-{letter} {_value(program, letter, value)}")

    while rest:
        word = rest.pop(0)
        if word == "--":
            args += rest
            break
        if program == "docker" and len(args) > 1 and args[0] in ("run", "exec"):
            args += [word, *rest]  # what comes after the image belongs to the program inside it
            break
        if len(word) < 2 or not word.startswith("-") or (program == "echo" and args):
            args.append(word)
        elif program == "aws" and word.startswith("--"):
            name, given, value = word.partition("=")
            values = [value] if given else []
            while not given and name[2:] not in _AWS_ALONE and rest and not rest[0].startswith("--") and not (values and name in _HARMLESS["aws"]):
                values.append(rest.pop(0))
            options.add(" ".join([name, *values]))
        elif program == "openssl":
            # Its options are words, and they come after the name of what it should do.
            (options.add if args else args.append)(word)
        elif word.startswith("--"):
            name, given, value = word[2:].partition("=")
            letter = long.get(name)
            if name == "color" and program in ("ls", "grep"):
                continue
            if letter is None:
                if name in takes and not given:
                    value = rest.pop(0) if rest else ""
                options.add(f"--{name} {_value(program, name, value)}" if given or name in takes else word)
            elif letter in valued:
                option(letter, value if given else rest.pop(0) if rest else "")
            else:
                option(letter)
        elif program not in _LONG and program not in _VALUED:
            options.add(word)
        else:
            for at, letter in enumerate(word[1:], start=2):
                if letter in valued:
                    option(letter, word[at:].removeprefix("=" if program == "kubectl" else "") or (rest.pop(0) if rest else ""))
                    break
                option(letter)
    return {"program": program, "options": options, "args": _args(program, args)}


def _value(program: str, letter: str, value: str) -> str:
    if program == "curl" and letter == "H":
        name, _, content = value.partition(":")
        return f"{name.strip().lower()}: {content.strip()}"
    if value.startswith("./"):
        value = value[2:] or "."
    # HIGH,CRITICAL asks for the same as CRITICAL,HIGH.
    return ",".join(sorted(value.split(","))) if program == "trivy" else value


def _args(program: str, args: list[str]) -> list[str]:
    if program == "dig":
        # How much it prints and which server it asks do not change what is looked up.
        kept = [a.rstrip(".") for a in args if a[0] not in "+@"] if all(args) else args
        return sorted("A" if a.upper() == "A" else a for a in kept)
    out = []
    for arg in args:
        arg = arg.removeprefix("./") or "."
        if program == "kubectl":
            kind, slash, name = arg.partition("/")
            arg = _KUBERNETES.get(kind, kind) + slash + name
        if program in _FOLDERS or re.fullmatch(r"https?://[^/]+/", arg):
            arg = arg.rstrip("/") or arg
        out.append(arg)
    return out


def compare(line: str, accepted: list[str], extra: list[str]) -> str:
    """"" when the line does the job. Otherwise what is off, without giving the command away.

    `extra` are options that may be added and change nothing that matters. One written
    without its value, such as `-n`, may have any.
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
        missing += len(theirs["options"] - mine["options"])
        surplus += sorted(o for o in mine["options"] - theirs["options"] if not {o, o.split(" ")[0]} & (extra | _HARMLESS.get(mine["program"], set())))
        args = args or mine["args"] != theirs["args"]
    size = missing + len(surplus) + 2 * args
    if surplus:
        return size, f"Right command, but this exercise does not expect {surplus[0]}."
    if missing:
        return size, f"Right command. {'An option is' if missing == 1 else f'{missing} options are'} missing."
    if args:
        return size, "Right command and options. Check what you give it to work on."
    return 0, ""
