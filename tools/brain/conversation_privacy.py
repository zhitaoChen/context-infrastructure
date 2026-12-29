"""Local placeholder redaction and shared output boundary validation."""

import re

try:
    from . import history, memory
except ImportError:
    import history
    import memory

AUTOMATED = (
    "[Scheduled prompt", "<system_notification>", "<skill-context",
    "<system-reminder", "<environment_context>", "<user_instructions>",
    "# Daily workflow-memory classifier", "# Weekly workflow-memory reviewer",
    "# Scheduled workflow-memory observer", "Return exactly {",
)
PRIVATE = re.compile(
    r"confidential|proprietary|classified|internal.only|"
    r"机密|保密|内部数据|内部代码|客户资料|密码|密钥|令牌|简历|身份证|护照|签证|"
    r"病历|诊断|宗教|婚姻|工资|薪水|银行账号|银行卡|账户余额|"
    r"我的持仓|我的资产|个人资产|总投入|净利润|盈利|采购|公司注册|"
    r"手机号|电话号码|出生|住址|姓名|我叫|我的名字|税号|移民|"
    r"收入|存款|婚姻|性取向|政治立场|social.security|medical.record|"
    r"bank.account|salary|resume|portfolio|"
    r"\b(?:password|credential|secret|api[_ -]?key|token)\b",
    re.IGNORECASE,
)
CODE_OR_LINK = re.compile(
    r"```|https?://|vc://|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|"
    r"\b[A-Za-z]:[\\/]|(?:^|\s)[.~]?[\\/][\w.-]+[\\/]|"
    r"^\s*(?:import\s|from\s+\w+\s+import|def\s+\w+\(|class\s+\w+|"
    r"SELECT\s+.+\s+FROM|function\s+\w+|curl\s|git\s|pip\s|npm\s|"
    r"(?:const|let|var|public|private|static)\s|#include\s|[A-Za-z_]\w*\s*=\s*)|"
    r"[$¥￥]\s*\d|\d+\s*(?:美元|元|万元|净利润)",
    re.IGNORECASE | re.MULTILINE,
)
CODE_BLOCK = re.compile(r"```[^\n]*\n.*?(?:```|\Z)|~~~[^\n]*\n.*?(?:~~~|\Z)", re.S)
CONTACT = re.compile(r"https?://[^\s<>]+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|"
                     r"\b(?:\d{1,3}\.){3}\d{1,3}\b|\b1[3-9]\d{9}\b|\b\d{15,19}[Xx]?\b")
PATH = re.compile(r"\b[A-Za-z]:[\\/][^\s<>，。；]+|(?<!\w)(?:~/|/Users/|/home/|/mnt/)[^\s<>，。；]+")
TOKEN = re.compile(r"\b(?:Bearer\s+\S+|eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|"
                   r"AKIA[A-Z0-9]{16})", re.I)
LABEL = re.compile(r"(?:姓名|我叫|我的名字|手机号|电话号码|住址|身份证|护照|密码|密钥|令牌|"
                   r"password|api[_ -]?key|access[_ -]?token)\s*(?:是|为|[:=：])?\s*[^\s，。；;]+", re.I)
SEGMENTS = re.compile(r"[^。！？!?\n；;]+[。！？!?\n；;]*")


def unsafe_text(text):
    return bool(memory.SECRET.search(text) or PRIVATE.search(text) or CODE_OR_LINK.search(text))


def validate_decisions(payload, inputs):
    memory.exact_keys(payload, ["decisions"])
    if not isinstance(payload["decisions"], list):
        raise ValueError("Observer decisions must be an array")
    expected = {row["id"]: row["ref"] for row in inputs}
    seen, decisions = set(), []
    for item in payload["decisions"]:
        memory.exact_keys(item, ["id", "decision", "observations", "reason"])
        key = item["id"]
        if not isinstance(key, str) or key not in expected or key in seen:
            raise ValueError("Unknown or duplicate observer reference")
        seen.add(key)
        ref = expected[key]
        if item["decision"] == "extract":
            if item["reason"] != "" or not isinstance(item["observations"], list) or not 1 <= len(item["observations"]) <= 2:
                raise ValueError("Extraction requires one or two observations and an empty reason")
            source = next(row["source"] for row in inputs if row["id"] == key)
            prepared = history.prepare_observations(
                ref, {"observations": item["observations"]}, source
            )
            if any(unsafe_text(fields["observation"]) or unsafe_text(fields["evidence"])
                   for _, fields in prepared):
                raise ValueError("Observer output failed the local content boundary; no batch applied")
            decisions.append((ref, "distilled", prepared, ""))
        elif item["decision"] == "dismiss":
            if item["observations"] != [] or item["reason"] not in ("not_durable", "duplicate", "sensitive"):
                raise ValueError("Invalid observer dismissal")
            state = "needs_review" if item["reason"] == "sensitive" else "dismissed"
            decisions.append((ref, state, [], item["reason"]))
        else:
            raise ValueError("Unknown observer decision")
    if seen != set(expected):
        raise ValueError("Every observer input must receive exactly one decision")
    return decisions


def redact(text):
    if not isinstance(text, str):
        return ""
    text = re.sub(r"-----BEGIN [^-]*PRIVATE KEY-----.*?(?:-----END [^-]*PRIVATE KEY-----|\Z)",
                  "[REDACTED_VALUE]", text, flags=re.S)
    text = CODE_BLOCK.sub("[CODE]", text)
    text = re.sub(r"`[^`\n]+`", "[INLINE_CODE]", text)
    # Replace assignments before the generic detector: its \\S+ would eat Chinese punctuation.
    text = LABEL.sub("[REDACTED_VALUE]", text)
    text = memory.SECRET.sub("[REDACTED_VALUE]", text)
    text = TOKEN.sub("[REDACTED_VALUE]", text)
    text = CONTACT.sub("[CONTACT_OR_URL]", text)
    text = PATH.sub("[LOCAL_PATH]", text)
    parts = []
    for match in SEGMENTS.finditer(text):
        segment = match.group()
        # Replace only the risky segment, not the entire user turn.
        if PRIVATE.search(segment):
            parts.append("[SENSITIVE_SEGMENT]\n")
        elif (CODE_OR_LINK.search(segment)
              or re.search(r"(?:^|\n)\s*(?:[{}]|[\w.]+\s*\([^\n]*\)\s*;|\w+\s*=)", segment)):
            parts.append("[CODE_OR_IDENTIFIER]\n")
        else:
            parts.append(segment)
    return "".join(parts).strip()


def chunks(text, maximum=3000):
    """Bound every excerpt without silently discarding the rest of the query."""
    return [text[i:i + maximum] for i in range(0, len(text), maximum)] or [""]
