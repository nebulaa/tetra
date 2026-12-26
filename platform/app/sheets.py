"""Vendored OWASP Cheat Sheet Series as tutor source of truth.

Sheets are unmodified CC BY-SA 4.0 files under sources/owasp-cheatsheets/.
The tutor receives a short excerpt, not the whole series, so a small local
model can stay on the sheet without overflowing its context.
"""

import re
from pathlib import Path

SHEETS_DIR = Path(__file__).parent / "sources" / "owasp-cheatsheets" / "cheatsheets"

# Payload catalog. Kept on disk with the series; not retrieved into prompts.
NOT_RETRIEVED = frozenset({"XSS_Filter_Evasion_Cheat_Sheet.md"})

ALIASES = {
    "Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.md": "idor object level access",
    "Session_Management_Cheat_Sheet.md": "httponly secure cookie session",
    "JSON_Web_Token_Cheat_Sheet.md": "jwt bearer token",
    "Content_Security_Policy_Cheat_Sheet.md": "csp content security policy",
    "HTTP_Strict_Transport_Security_Cheat_Sheet.md": "hsts strict transport",
    "Cross_Site_Scripting_Prevention_Cheat_Sheet.md": "xss cross site scripting",
    "SQL_Injection_Prevention_Cheat_Sheet.md": "sqli sql injection",
    "Server_Side_Request_Forgery_Prevention_Cheat_Sheet.md": "ssrf",
    "Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.md": "csrf cross site request forgery",
    "OS_Command_Injection_Defense_Cheat_Sheet.md": "command injection shell",
    "Multifactor_Authentication_Cheat_Sheet.md": "mfa 2fa otp totp",
    "Dependency_Graph_SBOM_Cheat_Sheet.md": "sbom bill of materials",
    "Infrastructure_as_Code_Security_Cheat_Sheet.md": "terraform iac guardrail",
    "Transport_Layer_Security_Cheat_Sheet.md": "tls https",
}

_STOP = frozenset(
    """
    the and for with this that what how why can you your from into are was not
    but have has its their they them will would about when where which while
    been being than then also only just more most some such over under after
    before does did done per via using used use one two all any our out
    cheat sheet cheatsheet owasp
    """.split()
)

_REMOTE = re.compile(
    r"https?://cheatsheetseries\.owasp\.org/cheatsheets/([A-Za-z0-9_.-]+)\.html"
)

EXCERPT_BUDGET = 7000
MAX_SHEETS = 2
MODULE_BONUS = 6


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]{3,}", text.lower()) if t not in _STOP}


def _title_of(path: Path, text: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return path.stem.replace("_", " ")


def _load_sheets() -> list[dict]:
    sheets = []
    for path in sorted(SHEETS_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = _title_of(path, text)
        headings = " ".join(
            line.lstrip("#").strip() for line in text.splitlines() if line.startswith("#")
        )
        alias = ALIASES.get(path.name, "")
        sheets.append(
            {
                "name": path.name,
                "title": title,
                "text": text,
                "match": _tokens(f"{title} {headings} {alias}"),
            }
        )
    return sheets


SHEETS = _load_sheets()
BY_NAME = {sheet["name"]: sheet for sheet in SHEETS}

def local_url(name: str) -> str:
    return f"/sources/owasp/{name}"


def rewrite_url(url: str) -> str | None:
    """Local URL for a link to a cheat sheet that is shipped in this repo, else None."""
    match = _REMOTE.search(url or "")
    if not match:
        return None
    name = match.group(1) + ".md"
    if name not in BY_NAME:
        return None
    return local_url(name)


def _score(query: set[str], sheet: dict, module_names: list[str]) -> int:
    overlap = len(query & sheet["match"])
    bonus = MODULE_BONUS if sheet["name"] in module_names else 0
    return overlap * 4 + bonus


def matching(question: str) -> list[str]:
    """File names of the sheets a question matches well enough to use."""
    return [sheet["name"] for sheet in _pick([], question)]


def _pick(module_names: list[str], question: str) -> list[dict]:
    order = {name: index for index, name in enumerate(module_names)}
    query = _tokens(question)
    ranked = sorted(
        (
            sheet
            for sheet in SHEETS
            if sheet["name"] not in NOT_RETRIEVED and not sheet["title"].startswith("DEPRECATED")
        ),
        key=lambda sheet: (
            -_score(query, sheet, module_names),
            -len(query & _tokens(f"{sheet['title']} {ALIASES.get(sheet['name'], '')}")),
            order.get(sheet["name"], 1000),
            sheet["name"],
        ),
    )
    picked = []
    for sheet in ranked:
        score = _score(query, sheet, module_names)
        if sheet["name"] not in module_names and score < 4:
            continue
        if sheet["name"] not in module_names and score <= MODULE_BONUS:
            continue
        picked.append(sheet)
        if len(picked) >= MAX_SHEETS:
            break
    if not picked and module_names:
        picked = [BY_NAME[module_names[0]]]
    return picked


def sheet_context(names: list[str], question: str) -> str:
    """Excerpt for the tutor: the topic's pinned sheets first, then sheets the question matches."""
    module_names = [name for name in names if name in BY_NAME and name not in NOT_RETRIEVED]
    if not module_names and not question.strip():
        return ""
    picked = _pick(module_names, question)
    parts = [
        "OWASP Cheat Sheet Series (CC BY-SA 4.0, vendored unmodified).",
        "Use a sheet to explain the risk and the defensive control, and cite its title.",
        "Do not reproduce exploit payloads or filter-evasion strings.",
    ]
    remaining = EXCERPT_BUDGET
    used = set()
    for sheet in picked:
        if remaining < 400:
            break
        body = sheet["text"]
        if len(body) > remaining:
            cut = body.rfind("\n", 0, remaining)
            body = body[: cut if cut > 0 else remaining].rstrip()
            body += "\n\n[Excerpt truncated. The full sheet is shipped in this repo.]"
        parts.append(f"## {sheet['title']}\nFile: {sheet['name']}\n\n{body}")
        remaining -= len(body)
        used.add(sheet["name"])
    others = [BY_NAME[name]["title"] for name in module_names if name not in used]
    if others:
        parts.append("Also shipped for this topic: " + "; ".join(others) + ".")
    return "\n\n".join(parts)
