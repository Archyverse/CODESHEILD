"""Explainable rules, with Python AST and conservative same-scope data-flow.

This is not a compiler or a whole-program analyzer. A sink is evidence, never proof
of exploitability. We deliberately keep rules readable for a college demonstration.
"""

import ast
import hashlib
import re
from dataclasses import asdict, dataclass

from .uploads import InputError


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    category: str
    cwe: str
    severity: str
    description: str
    recommendation: str
    secure_example: str
    confidence: float = 0.85


RULES = [
    Rule(
        "CS001",
        "Dynamic SQL query",
        "SQL_INJECTION",
        "CWE-89",
        "High",
        "Untrusted or dynamically assembled SQL reaches a database sink.",
        "Use parameterized queries; keep SQL structure constant.",
        'cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))',
    ),
    Rule(
        "CS002",
        "Command built from external input",
        "COMMAND_INJECTION",
        "CWE-78",
        "Critical",
        "External data reaches a command execution API.",
        "Avoid a shell and use a fixed executable with validated arguments.",
        'subprocess.run(["echo", validated_value], shell=False, check=True)',
    ),
    Rule(
        "CS003",
        "Unescaped HTML rendering",
        "XSS",
        "CWE-79",
        "High",
        "External input is inserted into HTML without escaping.",
        "Use an auto-escaping template or a text-only DOM property.",
        "element.textContent = userText",
    ),
    Rule(
        "CS004",
        "User-controlled file path",
        "PATH_TRAVERSAL",
        "CWE-22",
        "High",
        "External input reaches a file operation.",
        "Resolve the path and enforce containment within an allowed directory.",
        'target = (root / name).resolve()\nif not target.is_relative_to(root):\n    raise ValueError("Invalid path")',
    ),
    Rule(
        "CS005",
        "Hard-coded credential",
        "HARDCODED_SECRET",
        "CWE-798",
        "High",
        "A credential-like value is embedded in source.",
        "Read credentials from the environment and rotate exposed values.",
        'API_KEY = os.environ["API_KEY"]',
    ),
    Rule(
        "CS006",
        "Dynamic code execution",
        "UNSAFE_EVAL",
        "CWE-95",
        "Critical",
        "A dynamic evaluation API can interpret data as executable code.",
        "Use a data parser with a fixed schema instead of evaluating code.",
        "value = json.loads(text)",
    ),
    Rule(
        "CS007",
        "Unsafe deserialization",
        "UNSAFE_DESERIALIZATION",
        "CWE-502",
        "High",
        "A deserializer can instantiate executable objects.",
        "Use JSON or a safe YAML loader for untrusted input.",
        "value = yaml.safe_load(text)",
    ),
    Rule(
        "CS008",
        "Fast hash used for passwords",
        "WEAK_CRYPTOGRAPHY",
        "CWE-916",
        "High",
        "A fast general-purpose hash is unsuitable for password storage.",
        "Use Argon2, scrypt, or bcrypt with a unique salt.",
        "password_hash = password_hasher.hash(password)",
    ),
    Rule(
        "CS009",
        "Weak cryptographic primitive",
        "WEAK_CRYPTOGRAPHY",
        "CWE-327",
        "Medium",
        "MD5, SHA-1 or a legacy cipher appears in source.",
        "Use modern algorithms; review whether this operation is security-sensitive.",
        "digest = hashlib.sha256(data).hexdigest()",
        0.75,
    ),
    Rule(
        "CS010",
        "Predictable security token",
        "INSECURE_RANDOMNESS",
        "CWE-338",
        "Medium",
        "A non-cryptographic random generator creates a security-related value.",
        "Use a cryptographically secure random generator.",
        "token = secrets.token_urlsafe(32)",
    ),
    Rule(
        "CS011",
        "User-controlled outbound URL",
        "SSRF",
        "CWE-918",
        "High",
        "External input controls an outbound HTTP destination.",
        "Allowlist destinations and block private networks, redirects and DNS rebinding.",
        'requests.get("https://trusted.example/api", timeout=5)',
    ),
    Rule(
        "CS012",
        "Permissive CORS configuration",
        "INSECURE_CONFIGURATION",
        "CWE-942",
        "Medium",
        "The configuration allows requests from every origin.",
        "Allow only explicitly trusted origins.",
        'allow_origins=["https://your-app.example"]',
    ),
    Rule(
        "CS013",
        "Debug mode enabled",
        "INSECURE_CONFIGURATION",
        "CWE-489",
        "Medium",
        "Debug behavior may expose sensitive details in deployment.",
        "Disable debug mode outside local development.",
        "app.run(debug=False)",
    ),
    Rule(
        "CS014",
        "Untrusted innerHTML assignment",
        "XSS",
        "CWE-79",
        "High",
        "External data reaches the browser HTML parser.",
        "Use textContent for text or a vetted HTML sanitizer.",
        "element.textContent = req.query.message",
    ),
    Rule(
        "CS015",
        "Subprocess shell enabled",
        "COMMAND_INJECTION",
        "CWE-78",
        "High",
        "shell=True enables shell metacharacter interpretation.",
        "Use an argument list with shell=False.",
        'subprocess.run(["ls", "-l"], shell=False, check=True)',
        0.8,
    ),
]
REGISTRY = {rule.id: rule for rule in RULES}
SOURCE = re.compile(
    r"\b(?:request\.(?:args|form|values|GET|POST|data|json)|req\.(?:query|body|params)|input\s*\(|location\.(?:search|hash)|document\.URL)"
)
SANITIZER = re.compile(r"\b(?:escape|html\.escape|DOMPurify\.sanitize|parseInt|int)\s*\(")


def fingerprint(rule_id, path, statement):
    # Ignore whitespace and line shifts so rescan comparisons survive formatting edits.
    return hashlib.sha256(f"{rule_id}:{path}:{re.sub(r'\s+', '', statement)}".encode()).hexdigest()


def analyze(content, path, language):
    lines = content.splitlines()
    findings = []

    def emit(rule_id, lineno, source=None):
        rule = REGISTRY[rule_id]
        statement = lines[lineno - 1] if 0 < lineno <= len(lines) else ""
        start = max(0, lineno - 3)
        findings.append(
            {
                "rule_id": rule.id,
                "fingerprint": fingerprint(rule.id, path, statement),
                "title": rule.title,
                "description": rule.description,
                "vulnerability_type": rule.category,
                "cwe_id": rule.cwe,
                "owasp_category": "Review against OWASP Top 10",
                "severity": rule.severity,
                "file_path": path,
                "start_line": lineno,
                "end_line": lineno,
                "code_snippet": "\n".join(
                    line[:500] + (" … [line truncated]" if len(line) > 500 else "")
                    for line in lines[start : min(len(lines), lineno + 2)]
                ),
                "snippet_start_line": start + 1,
                "source": source,
                "sink": statement.strip(),
                "data_flow": [source, statement.strip()] if source else [],
                "impact": rule.description,
                "recommendation": rule.recommendation,
                "secure_example": rule.secure_example,
                "rule_confidence": rule.confidence,
                "final_confidence": rule.confidence,
                "ml_label": None,
                "ml_confidence": None,
                "ml_model_version": None,
                "ml_inference_ms": None,
                "model_disagreement": False,
                "status": "open",
            }
        )

    if language == "python":
        try:
            tree = ast.parse(content)
        except (SyntaxError, RecursionError) as error:
            line = getattr(error, "lineno", None)
            raise InputError(
                "INVALID_PYTHON",
                f"Python syntax could not be parsed in {path} at line {line or 1}. Check the source and rescan.",
            ) from None
        if tree is not None:

            class Visitor(ast.NodeVisitor):
                def __init__(self):
                    self.taint = {}
                    self.dynamic = set()
                    self.aliases = {}

                def name(self, node):
                    value = ast.unparse(node)
                    first = value.split(".")[0]
                    return self.aliases.get(first, first) + value[len(first) :]

                def visit_Import(self, node):
                    for alias in node.names:
                        self.aliases[alias.asname or alias.name] = alias.name

                def visit_ImportFrom(self, node):
                    for alias in node.names:
                        self.aliases[alias.asname or alias.name] = f"{node.module}.{alias.name}"

                def origin(self, node):
                    text = ast.unparse(node)
                    if isinstance(node, ast.Call) and self.name(node.func) in {"int", "float"}:
                        return None
                    if SOURCE.search(text):
                        return text
                    return next(
                        (
                            self.taint[n.id]
                            for n in ast.walk(node)
                            if isinstance(n, ast.Name) and n.id in self.taint
                        ),
                        None,
                    )

                def visit_FunctionDef(self, node):
                    previous = self.taint.copy(), self.dynamic.copy(), self.aliases.copy()
                    self.taint, self.dynamic = {}, set()
                    for child in node.body:
                        self.visit(child)
                    self.taint, self.dynamic, self.aliases = previous

                visit_AsyncFunctionDef = visit_FunctionDef

                def visit_Assign(self, node):
                    origin = self.origin(node.value)
                    dynamic = isinstance(node.value, (ast.JoinedStr, ast.BinOp)) or bool(origin)
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            self.taint.pop(target.id, None)
                            self.dynamic.discard(target.id)
                            if origin:
                                self.taint[target.id] = origin
                            if dynamic:
                                self.dynamic.add(target.id)
                    self.generic_visit(node)

                def visit_Call(self, node):
                    name = self.name(node.func)
                    args = node.args
                    origin = self.origin(args[0]) if args else None
                    dynamic = bool(args) and (
                        isinstance(args[0], (ast.JoinedStr, ast.BinOp))
                        or isinstance(args[0], ast.Name)
                        and args[0].id in self.dynamic
                    )
                    if name.endswith((".execute", ".executemany", ".raw")) and (origin or dynamic):
                        emit("CS001", node.lineno, origin)
                    if (
                        name
                        in {
                            "os.system",
                            "os.popen",
                            "subprocess.run",
                            "subprocess.call",
                            "subprocess.Popen",
                            "subprocess.check_output",
                        }
                        and origin
                        and not (
                            name.startswith("subprocess.")
                            and isinstance(args[0], (ast.List, ast.Tuple))
                            and args[0].elts
                            and not self.origin(args[0].elts[0])
                            and not any(
                                k.arg == "shell"
                                and isinstance(k.value, ast.Constant)
                                and k.value.value is True
                                for k in node.keywords
                            )
                        )
                    ):
                        emit("CS002", node.lineno, origin)
                    if name.startswith("subprocess.") and any(
                        k.arg == "shell" and isinstance(k.value, ast.Constant) and k.value.value is True
                        for k in node.keywords
                    ):
                        emit("CS015", node.lineno, origin)
                    if name in {"eval", "exec", "builtins.eval", "builtins.exec"}:
                        emit("CS006", node.lineno, origin)
                    if name in {"pickle.loads", "pickle.load", "marshal.loads", "yaml.unsafe_load"} or (
                        name == "yaml.load"
                        and not any(
                            k.arg == "Loader" and self.name(k.value).endswith("SafeLoader")
                            for k in node.keywords
                        )
                    ):
                        emit("CS007", node.lineno, origin)
                    if name in {"open", "io.open", "send_file", "flask.send_file"} and origin:
                        emit("CS004", node.lineno, origin)
                    if name.endswith("render_template_string") and origin:
                        emit("CS003", node.lineno, origin)
                    if name.startswith(("requests.", "httpx.", "urllib.request.urlopen")) and origin:
                        emit("CS011", node.lineno, origin)
                    self.generic_visit(node)

            Visitor().visit(tree)

    # Lightweight rules for configuration and JS/TS. Comments do not become findings.
    tainted = {}
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith(("#", "//", "/*", "*", "<!--")):
            continue
        if re.search(
            r"""(?i)\b(?:password|passwd|api[_-]?key|secret|access[_-]?token)\b["']?\s*[:=]\s*["'][^"']{6,}["']""",
            line,
        ) and not re.search(r"(?i)(example|placeholder|changeme|your[_-]|process\.env|os\.environ)", line):
            emit("CS005", number)
        weak = re.search(r'\b(?:hashlib\.(?:md5|sha1)|MD5|DES\.new|createHash\(["\x27](?:md5|sha1))', line)
        if weak:
            emit("CS008" if re.search(r"(?i)password|passwd", line) else "CS009", number)
        if re.search(r"(?i)token|secret|password|otp", line) and re.search(
            r"\brandom\.|Math\.random\(", line
        ):
            emit("CS010", number)
        if re.search(
            r"""(?i)(?:allow_origins|origins|Access-Control-Allow-Origin|origin)["']?\s*[:=]\s*\[?\s*["']\*["']""",
            line,
        ) or re.search(r"\bcors\(\s*\)", line):
            emit("CS012", number)
        if re.search(r"""\b(?:debug|DEBUG)["']?\s*[:=]\s*(?:True|true)\b""", line):
            emit("CS013", number)
        if language not in {"javascript", "typescript", "html"}:
            continue
        direct = SOURCE.search(line)
        origin = (
            direct.group(0)
            if direct
            else next((v for k, v in tainted.items() if re.search(rf"\b{re.escape(k)}\b", line)), None)
        )
        assignment = re.search(r"\b(?:const|let|var)\s+(\w+)\s*=\s*(.*)", line)
        if assignment:
            name, value = assignment.groups()
            tainted.pop(name, None)
            if origin and not SANITIZER.search(value):
                tainted[name] = origin
        if SANITIZER.search(line):
            origin = None
        if origin and re.search(r"\.innerHTML\s*=", line):
            emit("CS014", number, origin)
        if origin and re.search(r"\b(?:res\.send|document\.write)\s*\(", line):
            emit("CS003", number, origin)
        if re.search(r"\b(?:eval|new Function)\s*\(", line):
            emit("CS006", number, origin)
        if origin and re.search(r"\b(?:exec|execSync)\s*\(", line):
            emit("CS002", number, origin)
        if origin and re.search(r"\b(?:readFile|readFileSync|sendFile|writeFile)\s*\(", line):
            emit("CS004", number, origin)
        if origin and re.search(r"\b(?:fetch|axios\.get|axios\.post)\s*\(", line):
            emit("CS011", number, origin)
        if (
            origin
            and re.search(r"\.(?:query|execute)\s*\(", line)
            and ("${" in line or "+" in line or re.search(r"\.(?:query|execute)\(\s*\w+\s*[,)]", line))
        ):
            emit("CS001", number, origin)
    # Same statement may be found more than once by overlapping detectors.
    return list({(f["fingerprint"], f["start_line"]): f for f in findings}.values())


def score(findings):
    weights = {"Critical": 25, "High": 15, "Medium": 7, "Low": 3}
    totals = {}
    for finding in findings:
        rule = finding["rule_id"]
        totals[rule] = min(
            30, totals.get(rule, 0) + weights[finding["severity"]] * finding["final_confidence"]
        )
    return max(0, round(100 - sum(totals.values())))


def capabilities():
    return {
        "registry_version": "1.0",
        "rules": [asdict(rule) for rule in RULES],
        "limitations": "Same-scope heuristics only; no whole-program or dependency analysis.",
    }
