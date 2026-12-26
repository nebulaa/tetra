"""Decides whether one IAM policy document lets a request through.

It covers a subset of the policy language, following the AWS IAM User Guide:

- Kinds: `identity` (no Principal), `resource` (Principal and Resource) and `trust` (Principal, no Resource).
- Effect, Principal, Action, NotAction, Resource, NotResource and Condition, with * and ? wildcards.
- Principals: everyone, an account, a role or user ARN, an AWS service, or an identity provider.
- Condition operators: the String, Arn, Bool, Numeric and IpAddress families, their IfExists forms, and Null.

Anything else raises PolicyError, because a wrong verdict teaches something false.
Not covered: NotPrincipal, policy variables, Date and Binary operators, and
ForAnyValue and ForAllValues.

Only the one document is judged. Another policy, such as an SCP or the other
account's side, could still block a request that `allows` accepts.
"""

from __future__ import annotations

import ipaddress
import json
import re

KINDS = ("identity", "resource", "trust")
MAX_LENGTH = 10_000

_ACTION = re.compile(r"[a-z0-9-]+:[a-z0-9*?]+", re.IGNORECASE)
_ACCOUNT = re.compile(r"\d{12}")
_ACCOUNT_ROOT = re.compile(r"arn:aws:iam::(\d{12}):root")
_IDENTITY_ARN = re.compile(r"arn:aws:iam::(\d{12}):(role|user)/[\w+=,.@/-]+")


class PolicyError(ValueError):
    """The policy is not valid, or uses something this evaluator does not cover. The message is written for the learner."""


def _fail(message: str) -> None:
    raise PolicyError(message)


# ── Reading a policy ──────────────────────────────────────────────────────────

def parse(text: str, kind: str) -> list[dict]:
    """The policy's statements, checked. Raises PolicyError for anything `allows` could not judge correctly."""
    if len(text) > MAX_LENGTH:
        _fail(f"The policy is longer than {MAX_LENGTH} characters.")
    try:
        document = json.loads(text, object_pairs_hook=_no_repeats)
    except json.JSONDecodeError as exc:
        raise PolicyError(f"This is not valid JSON. Line {exc.lineno}: {exc.msg}.") from exc
    except RecursionError as exc:
        raise PolicyError("The policy is nested too deeply.") from exc
    if not isinstance(document, dict):
        _fail("A policy is a JSON object with Version and Statement.")
    if document.get("Version") != "2012-10-17":
        _fail('Version must be "2012-10-17".')
    extra = set(document) - {"Version", "Id", "Statement"}
    if extra:
        _fail(f"A policy has no element called {sorted(extra)[0]}.")
    statements = document.get("Statement")
    statements = [statements] if isinstance(statements, dict) else statements
    if not isinstance(statements, list) or not statements:
        _fail("The policy needs at least one statement.")
    return [_statement(s, kind, n) for n, s in enumerate(statements, start=1)]


def _no_repeats(pairs: list[tuple]) -> dict:
    keys = [key for key, _ in pairs]
    for key in keys:
        if keys.count(key) > 1:
            _fail(f"{key} appears twice in the same block.")
    return dict(pairs)


def _strings(value, what: str) -> list[str]:
    values = value if isinstance(value, list) else [value]
    if not values or not all(isinstance(v, str) and v for v in values):
        _fail(f"{what} must be text, or a list of text.")
    if any("${" in v for v in values):
        _fail(f"{what} uses a policy variable, which this exercise cannot judge.")
    return values


def _statement(raw, kind: str, number: int) -> dict:
    where = f"Statement {number}"
    if not isinstance(raw, dict):
        _fail(f"{where} must be a JSON object.")
    allowed = {"Sid", "Effect", "Action", "NotAction", "Condition"}
    if kind != "identity":
        allowed.add("Principal")
    if kind != "trust":
        allowed |= {"Resource", "NotResource"}
    for key in raw:
        if key == "NotPrincipal":
            _fail(f"{where} uses NotPrincipal, which this exercise cannot judge.")
        if key == "Principal":
            if kind == "identity":
                _fail(f"{where} has a Principal. An identity policy applies to whatever it is attached to, so it has none.")
        elif key in ("Resource", "NotResource") and kind == "trust":
            _fail(f"{where} has a {key}. A trust policy applies to its own role, so it has none.")
        elif key not in allowed:
            _fail(f"{where} has no element called {key}.")
    if raw.get("Effect") not in ("Allow", "Deny"):
        _fail(f'{where} needs an Effect of "Allow" or "Deny".')

    out = {"effect": raw["Effect"], "conditions": _conditions(raw.get("Condition", {}), where)}
    out["action"] = _one_of(raw, "Action", where)
    for action in out["action"]["values"]:
        if action != "*" and not _ACTION.fullmatch(action):
            _fail(f"{where}: {action!r} is not an action. Actions look like s3:GetObject.")
        if kind == "trust" and not action.lower().startswith("sts:"):
            _fail(f"{where}: a trust policy only holds sts actions, not {action!r}.")
    if kind != "trust":
        out["resource"] = _one_of(raw, "Resource", where)
        for resource in out["resource"]["values"]:
            if resource != "*" and (not resource.startswith("arn:") or resource.count(":") < 5):
                _fail(f"{where}: {resource!r} is not a full ARN.")
    if kind != "identity":
        if "Principal" not in raw:
            _fail(f"{where} needs a Principal.")
        out["principal"] = _principals(raw["Principal"], where)
    return out


def _one_of(raw: dict, name: str, where: str) -> dict:
    """Action or NotAction, Resource or NotResource."""
    if (name in raw) == (f"Not{name}" in raw):
        _fail(f"{where} needs either {name} or Not{name}.")
    key = name if name in raw else f"Not{name}"
    return {"values": _strings(raw[key], f"{where}: {key}"), "negated": key != name}


def _principals(raw, where: str) -> list[tuple[str, str]]:
    if raw == "*":
        return [("AWS", "*")]
    if not isinstance(raw, dict) or not raw:
        _fail(f'{where}: Principal must be "*" or an object such as {{"AWS": "arn:..."}}.')
    out = []
    for kind, values in raw.items():
        if kind not in ("AWS", "Service", "Federated"):
            _fail(f"{where}: {kind} principals are not part of this exercise.")
        for value in _strings(values, f"{where}: Principal"):
            if value != "*" and re.search(r"[*?]", value):
                _fail(f"{where}: a Principal cannot contain a wildcard as part of a name. Name it in full.")
            if kind != "AWS" and value == "*":
                _fail(f"{where}: name the {kind} principal.")
            if kind == "AWS" and value != "*" and not (_ACCOUNT.fullmatch(value) or _ACCOUNT_ROOT.fullmatch(value) or _IDENTITY_ARN.fullmatch(value)):
                _fail(f"{where}: {value!r} is not an account, role or user.")
            out.append((kind, value))
    return out


# ── Conditions ────────────────────────────────────────────────────────────────

def _glob(pattern: str, value: str, arn: bool = False) -> bool:
    """* and ? matching. In an ARN they stay inside one segment, except that a * ending a segment runs on past it."""
    pattern = re.sub(r"\*+", "*", pattern)
    at = {0}  # positions in `value` reached so far; no regex, so no pattern can make this slow
    for i, char in enumerate(pattern):
        if char == "*":
            crosses = not arn or pattern[i + 1 : i + 2] in ("", ":")
            reached = set()
            for start in sorted(at):
                end = start
                while end not in reached:
                    reached.add(end)
                    if end < len(value) and (crosses or value[end] != ":"):
                        end += 1
            at = reached
        else:
            at = {p + 1 for p in at if p < len(value) and (value[p] == char or (char == "?" and not (arn and value[p] == ":")))}
        if not at:
            return False
    return len(value) in at


def _arn_like(pattern: str, value: str) -> bool:
    """Condition operators compare the six parts of an ARN one by one."""
    wanted, given = pattern.split(":", 5), value.split(":", 5)
    return len(wanted) == len(given) and all(_glob(w, g) for w, g in zip(wanted, given))


def _in_network(network: str, address: str) -> bool:
    return ipaddress.ip_address(address) in ipaddress.ip_network(network, strict=False)


def _number(compare):
    return lambda wanted, given: compare(float(given), float(wanted))


_BASE = {
    "StringEquals": lambda w, g: w == g,
    "StringEqualsIgnoreCase": lambda w, g: w.lower() == g.lower(),
    "StringLike": _glob,
    "ArnEquals": _arn_like,
    "ArnLike": _arn_like,
    "Bool": lambda w, g: w.lower() == g.lower(),
    "IpAddress": _in_network,
    "NumericEquals": _number(lambda g, w: g == w),
    "NumericLessThan": _number(lambda g, w: g < w),
    "NumericLessThanEquals": _number(lambda g, w: g <= w),
    "NumericGreaterThan": _number(lambda g, w: g > w),
    "NumericGreaterThanEquals": _number(lambda g, w: g >= w),
}
_NEGATED = {
    "StringNotEquals": "StringEquals",
    "StringNotEqualsIgnoreCase": "StringEqualsIgnoreCase",
    "StringNotLike": "StringLike",
    "ArnNotEquals": "ArnEquals",
    "ArnNotLike": "ArnLike",
    "NotIpAddress": "IpAddress",
    "NumericNotEquals": "NumericEquals",
}


def _conditions(raw, where: str) -> list[dict]:
    if not isinstance(raw, dict):
        _fail(f"{where}: Condition must be an object.")
    out = []
    for name, tests in raw.items():
        operator = name.removesuffix("IfExists")
        if operator != "Null" and operator not in _BASE and operator not in _NEGATED or name == "NullIfExists":
            _fail(f"{where}: this exercise cannot judge the condition operator {name}.")
        if not isinstance(tests, dict) or not tests:
            _fail(f"{where}: {name} needs a condition key and a value.")
        for key, value in tests.items():
            if ":" not in key:
                _fail(f"{where}: {key} is not a condition key. Keys look like aws:SourceIp.")
            values = value if isinstance(value, list) else [value]
            values = [str(v).lower() if isinstance(v, bool) else str(v) if isinstance(v, (int, float)) else v for v in values]
            values = _strings(values, f"{where}: {key}")
            base = _NEGATED.get(operator, operator)
            _check_values(base, values, where)
            out.append(
                {"operator": base, "negated": operator in _NEGATED, "if_exists": name != operator, "key": key.lower(), "values": values}
            )
    return out


def _check_values(operator: str, values: list[str], where: str) -> None:
    for value in values:
        try:
            if operator == "IpAddress":
                ipaddress.ip_network(value, strict=False)
            elif operator.startswith("Numeric"):
                float(value)
        except ValueError as exc:
            raise PolicyError(f"{where}: {value!r} does not work with {operator}.") from exc
        if operator in ("Bool", "Null") and value.lower() not in ("true", "false"):
            _fail(f"{where}: {operator} takes true or false.")
        if operator.startswith("Arn") and value.count(":") < 5:
            _fail(f"{where}: {value!r} is not a full ARN.")


def _holds(condition: dict, context: dict[str, str]) -> bool:
    given = context.get(condition["key"])
    if condition["operator"] == "Null":
        return any((v.lower() == "true") == (given is None) for v in condition["values"])
    if given is None:
        # A missing key fails a positive test and passes a negated one.
        return condition["negated"] or condition["if_exists"]
    matched = any(_BASE[condition["operator"]](wanted, given) for wanted in condition["values"])
    return matched != condition["negated"]


# ── Judging a request ─────────────────────────────────────────────────────────

def request(raw: dict, kind: str) -> dict:
    """A request from the content tree, checked. `principal` is an ARN, a service name or an identity provider's ARN."""
    if not isinstance(raw, dict) or not _ACTION.fullmatch(str(raw.get("action", ""))) or re.search(r"[*?]", raw["action"]):
        _fail("a request needs one `action`, such as s3:GetObject")
    if kind != "trust" and not str(raw.get("resource", "")).startswith(("arn:", "*")):
        _fail("a request needs a `resource` ARN, or * for actions that have none")
    if kind != "identity" and not raw.get("principal"):
        _fail("a request needs a `principal`")
    context = {
        str(key).lower(): str(value).lower() if isinstance(value, bool) else str(value) for key, value in (raw.get("context") or {}).items()
    }
    principal = str(raw.get("principal") or "")
    found = _IDENTITY_ARN.fullmatch(principal)
    if found:
        context = {"aws:principalarn": principal, "aws:principalaccount": found[1], **context}
    return {"principal": principal, "action": raw["action"], "resource": str(raw.get("resource", "")), "context": context}


def keys_used(statements: list[dict]) -> set[str]:
    return {c["key"] for s in statements for c in s["conditions"]}


def allows(statements: list[dict], asked: dict) -> bool:
    """An Allow matches and no Deny does."""
    effects = {s["effect"] for s in statements if _applies(s, asked)}
    return effects == {"Allow"}


def _applies(statement: dict, asked: dict) -> bool:
    if "principal" in statement and not any(_is(kind, name, asked["principal"]) for kind, name in statement["principal"]):
        return False
    action = statement["action"]
    if any(_glob(a.lower(), asked["action"].lower()) for a in action["values"]) == action["negated"]:
        return False
    if "resource" in statement:
        resource = statement["resource"]
        if any(r == "*" or _glob(r, asked["resource"], arn=True) for r in resource["values"]) == resource["negated"]:
            return False
    return all(_holds(c, asked["context"]) for c in statement["conditions"])


def _is(kind: str, name: str, principal: str) -> bool:
    if kind != "AWS":
        return name == principal
    if name == "*":
        return True
    account = _ACCOUNT_ROOT.fullmatch(name)
    if account or _ACCOUNT.fullmatch(name):
        # Naming an account trusts everyone its administrators choose to let in.
        found = _IDENTITY_ARN.fullmatch(principal)
        return bool(found) and found[1] == (account[1] if account else name)
    return name == principal
