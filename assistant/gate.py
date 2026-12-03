import fnmatch
import json
import os
import re
from pathlib import Path

READ_TOOLS = {"Read", "Grep", "Glob"}
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
SHELL_TOOLS = {"Bash", "PowerShell"}
NEVER_TOOLS = {"WebFetch", "WebSearch"}
FREE_TOOLS = {
    "TodoWrite",
    "TaskCreate",
    "TaskUpdate",
    "TaskList",
    "TaskGet",
    "ToolSearch",
    "Skill",
    "EnterPlanMode",
    "ExitPlanMode",
}

ENV_NAME = re.compile(r"(?<![a-z0-9_])\.env(?![a-z0-9_-])")
ENV_TARGETS = (".env", ".env.local")
RISKY = [
    ("push", re.compile(r"\bgit\s+push\b")),
    ("install", re.compile(r"\b(pip|pip3)\s+install\b|\buv\s+(add|sync|pip|tool)\b|\bnpx\b")),
    ("install", re.compile(r"\b(npm|pnpm|yarn|bun)\s+(install|i|add|ci)\b")),
    ("install", re.compile(r"\b(winget|choco|scoop|apt|apt-get|brew|cargo)\s+install\b")),
    ("delete", re.compile(r"\brm\s+(-\w*r|--recursive)|\b(rmdir|rd|del)\s+/s\b")),
    ("delete", re.compile(r"\b(remove-item|ri|rm|del|erase|rd|rmdir)\b.*\s-r(ecurse)?\b")),
]
NOISE = re.compile(r"\s*\d?>\s*(/dev/null|\$null|nul)(?![\w/.])|\s*2>&1")
PLAIN = re.compile(r"^[\w\s./\-=:,\"'+%]*$")
LEAVES = re.compile(r"\$|~|`")
GIT_EXTRAS = re.compile(
    r"--output|--ext-diff|--exec|--textconv|\s-c\s"
    r"|git\s+commit\b.*\s(-\w*n\w*|--no-verify)|git\s+add\b.*\s(-\w*f\w*|--force)"
)
# A command is free only when it is on this list of plainly safe ones; anything else asks or is refused.
READ_ONLY = (
    r"git\s+(status|diff|log|show|rev-parse|ls-files|blame|shortlog)"
    r"|git\s+branch(\s+(-a|-r|-v|-vv|--list|--show-current))*\s*$"
    r"|(cd|set-location|ls|dir|pwd|cat|type|head|tail|wc|get-childitem|gci|get-content|gc"
    r"|test-path|get-location|echo|write-output|write-host)"
)
SAFE_LOOK = re.compile(rf"^({READ_ONLY})(?=\s|$)")
SAFE_WORK = re.compile(rf"^({READ_ONLY}|git\s+(add|commit))(?=\s|$)")
WINDOWS = os.name == "nt"


def _norm(path, folder):
    path = str(path).replace("\\", "/")
    # Git Bash on Windows writes C:/x as /c/x.
    drive = WINDOWS and re.match(r"^/([a-zA-Z])/(.*)", path)
    if drive:
        path = f"{drive.group(1)}:/{drive.group(2)}"
    path = os.path.expanduser(path)
    if not os.path.isabs(path):
        path = os.path.join(str(folder), path)
    path = os.path.normpath(path).replace("\\", "/").lower()
    if not WINDOWS:
        # macOS keeps a doubled first slash, and reaches /var, /tmp and /etc through /private as well.
        path = re.sub(r"^/private(?=/(var|tmp|etc)(/|$))", "", re.sub(r"^/+", "/", path))
    return path


def _inside(path, root):
    return path == root or path.startswith(root.rstrip("/") + "/")


def _spellings(prefix):
    found = {prefix, "/" + prefix[0] + prefix[2:]} if WINDOWS else {prefix}
    home = _norm("~", ".")
    if prefix.startswith(home):
        found.add("~" + prefix[len(home):])
    return found


def _parts(command):
    parts, current, quote, i = [], "", None, 0
    while i < len(command):
        char = command[i]
        if quote:
            quote = None if char == quote else quote
        elif char in "\"'":
            quote = char
        elif command[i : i + 2] in ("&&", "||"):
            parts.append(current)
            current, i = "", i + 2
            continue
        elif char in ";|&\n":
            parts.append(current)
            current, i = "", i + 1
            continue
        current += char
        i += 1
    parts.append(current)
    return [part.strip() for part in parts if part.strip()]


def _tokens(text):
    return [token for token in re.split(r"[\s\"'=<>|;&(),]+", text) if token]


def _reaches_env(text):
    if ENV_NAME.search(text):
        return True
    for token in _tokens(text):
        name = token.rsplit("/", 1)[-1]
        if any(char in name for char in "*?[") and any(fnmatch.fnmatch(target, name) for target in ENV_TARGETS):
            return True
    return False


def _leaves_folder(text, folder):
    if LEAVES.search(text):
        return True
    for token in _tokens(text):
        if ".." in token.split("/"):
            return True
        if re.match(r"^[a-z]:", token):
            if token[2:3] != "/" or not _inside(_norm(token, folder), folder):
                return True
        elif token.startswith("/"):
            if (WINDOWS and not re.match(r"^/[a-z]/", token)) or not _inside(_norm(token, folder), folder):
                return True
    return False


def _plainly_safe(parts, safe):
    return bool(parts) and all(
        safe.match(part) and PLAIN.match(part) and not GIT_EXTRAS.search(part) for part in parts
    )


def _shell(tool, command, kind, folder, approved, names):
    command = (command or "").strip()
    text = NOISE.sub("", command.lower().replace("\\", "/"))
    unquoted = re.sub(r"[\"']", "", text)
    unescaped = re.sub(r"[\\\"']", "", command.lower())
    # The same command seen three ways, so quotes or escapes cannot hide a path.
    views = (text, unquoted, unescaped)
    if any(_reaches_env(view) for view in views):
        return "never", "a .env file"
    if any(name.search(re.sub(r"(/\.?)+/", "/", view)) for view in views for name in names):
        return "never", "a protected folder"

    parts = _parts(text)
    outside = _leaves_folder(text, folder) or _leaves_folder(unquoted, folder)
    # A backslash in Bash can escape past the checks, so such a command is never free.
    plain = not (tool == "Bash" and "\\" in command)
    if kind == "look":
        if plain and not outside and _plainly_safe(parts, SAFE_LOOK):
            return "free", "reading"
        return "never", "a look job only reads"

    if not parts:
        return "ask", "empty command"
    for why, pattern in RISKY:
        if any(pattern.search(part) for part in parts):
            return "ask", why
    if outside:
        return "ask", "outside the folder"
    if command in approved or (plain and _plainly_safe(parts, SAFE_WORK)):
        return "free", "known command"
    return "ask", "new command"


def _target(tool, tool_input, folder):
    raw = tool_input.get("file_path") or tool_input.get("notebook_path") or tool_input.get("path")
    path = _norm(raw, folder) if raw else folder
    if tool == "Glob":
        fixed = re.split(r"[*?\[{]", str(tool_input.get("pattern") or "").replace("\\", "/"))[0]
        if "/" in fixed:
            path = _norm(fixed.rsplit("/", 1)[0] + "/", path)
    return path


def decide(tool, tool_input, kind, folder, approved, blocked, own):
    folder = _norm(folder, ".")
    blocked = [_norm(prefix, folder) for prefix in blocked]
    own = [_norm(prefix, folder) for prefix in own]

    if tool in NEVER_TOOLS or tool.startswith("mcp__"):
        return "never", "no web or connectors"
    if tool in FREE_TOOLS:
        return "free", "harmless"
    if tool in SHELL_TOOLS:
        if tool_input.get("run_in_background"):
            return "never", "commands must run in the foreground"
        names = [re.compile(re.escape(spelling)) for prefix in blocked + own for spelling in _spellings(prefix)]
        # A protected folder can also be named by its short path inside the job's folder.
        names += [
            re.compile(r"(?<![\w./-])(\./)*" + re.escape(prefix[len(folder) + 1 :]) + r"(?![\w.-])")
            for prefix in blocked + own
            if prefix.startswith(folder + "/")
        ]
        return _shell(tool, tool_input.get("command"), kind, folder, approved, names)
    if tool not in READ_TOOLS | WRITE_TOOLS:
        return "ask", "unknown tool"

    path = _target(tool, tool_input, folder)
    name = path.rsplit("/", 1)[-1].split(":")[0].rstrip(" .")
    glob = str(tool_input.get("glob") or "").lower().replace("\\", "/")
    if name == ".env" or name.startswith(".env.") or (glob and _reaches_env(glob)):
        return "never", "a .env file"
    # Matched by how the path starts, on purpose: deny rules can be name patterns.
    if any(path.startswith(prefix) for prefix in blocked):
        return "never", "a protected folder"
    if tool in ("Grep", "Glob") and any(prefix.startswith(path.rstrip("/") + "/") for prefix in blocked + own):
        return "never", "a search that reaches a protected folder"
    if tool in WRITE_TOOLS:
        if any(path.startswith(prefix) for prefix in own):
            return "never", "the assistant's own rules or log"
        if kind == "look":
            return "never", "a look job only reads"
    if not _inside(path, folder):
        return "ask", "outside the folder"
    if tool in WRITE_TOOLS and "/.git/" in path + "/":
        return "ask", "git's own files"
    return "free", "inside the folder"


# Folders the owner's Claude Code deny rules protect are protected here too.
def claude_blocked(path=None):
    path = Path(path) if path else Path.home() / ".claude" / "settings.json"
    if not path.exists():
        return []
    deny = json.loads(path.read_text(encoding="utf-8")).get("permissions", {}).get("deny", [])
    found = []
    for rule in deny:
        match = re.fullmatch(r"Read\((.+)\)", rule)
        if not match or "**/.env" in match.group(1):
            continue
        prefix = match.group(1).rstrip("*").rstrip("/").rstrip("*")
        if prefix.startswith("//"):
            prefix = prefix[1:]
        if prefix not in found:
            found.append(prefix)
    return found
