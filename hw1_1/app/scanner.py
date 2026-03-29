import hashlib
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    severity: str
    pattern: re.Pattern[str]
    description: str


def _rules() -> list[Rule]:
    return [
        Rule(
            id="aws_access_key",
            severity="high",
            pattern=re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
            description="AWS access key id (AKIA…)",
        ),
        Rule(
            id="aws_secret_key",
            severity="high",
            pattern=re.compile(r"(?i)aws[_-]?secret[_-]?(access)?[_-]?key['\"]?\s*[:=]\s*['\"]?([A-Za-z0-9/+=]{40})"),
            description="AWS secret key assignment",
        ),
        Rule(
            id="private_key_block",
            severity="critical",
            pattern=re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
            description="PEM private key block",
        ),
        Rule(
            id="github_token",
            severity="high",
            pattern=re.compile(r"gh[pousr]_[A-Za-z0-9_]{36,255}"),
            description="GitHub token-like string",
        ),
        Rule(
            id="slack_token",
            severity="medium",
            pattern=re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
            description="Slack token-like string",
        ),
        Rule(
            id="generic_api_key",
            severity="medium",
            pattern=re.compile(
                r"(?i)(api[_-]?key|apikey|secret[_-]?key|auth[_-]?token)\s*[:=]\s*['\"]?([A-Za-z0-9_\-]{16,})"
            ),
            description="Generic API key / secret assignment",
        ),
        Rule(
            id="jwt",
            severity="low",
            pattern=re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
            description="JWT-shaped string",
        ),
    ]


def _line_number_for_offset(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _redact_match(m: str, max_len: int = 80) -> str:
    s = m.strip()
    if len(s) > max_len:
        return s[: max_len - 3] + "..."
    return s


def scan_diff_text(diff: str) -> list[dict]:
    findings: list[dict] = []
    seen: set[tuple[str, int | None, str]] = set()

    for rule in _rules():
        for m in rule.pattern.finditer(diff):
            start = m.start()
            line_no = _line_number_for_offset(diff, start)
            if rule.id == "generic_api_key" and m.lastindex and m.lastindex >= 2:
                raw = m.group(2) or m.group(0)
            elif rule.id == "aws_secret_key" and m.lastindex and m.lastindex >= 2:
                raw = m.group(2) or m.group(0)
            else:
                raw = m.group(0)
            redacted = _redact_match(raw)
            key = (rule.id, line_no, redacted[:200])
            if key in seen:
                continue
            seen.add(key)
            ctx_start = max(0, start - 60)
            ctx_end = min(len(diff), start + len(raw) + 60)
            context = diff[ctx_start:ctx_end].replace("\n", "\\n")
            findings.append(
                {
                    "rule_id": rule.id,
                    "severity": rule.severity,
                    "line_number": line_no,
                    "matched_text": redacted,
                    "context": context[:2000],
                }
            )

    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    findings.sort(key=lambda f: (severity_order.get(f["severity"], 9), f["line_number"] or 0))
    return findings


def diff_hash(diff: str) -> str:
    return hashlib.sha256(diff.encode("utf-8", errors="replace")).hexdigest()
