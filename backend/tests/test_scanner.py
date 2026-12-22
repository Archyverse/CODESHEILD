import pytest

from app.scanner import analyze, fingerprint, score

CASES = [
    (
        "CS001",
        "python",
        'q = "SELECT * FROM x WHERE id=" + request.args["id"]\ncursor.execute(q)',
        'cursor.execute("SELECT * FROM x WHERE id=?", (request.args["id"],))',
    ),
    (
        "CS002",
        "python",
        'x = request.args["cmd"]\nos.system(x)',
        'subprocess.run(["echo", "hello"], shell=False)',
    ),
    (
        "CS003",
        "python",
        'x = request.args["html"]\nrender_template_string(x)',
        'render_template("hello.html", name=request.args["name"])',
    ),
    ("CS004", "python", 'x = request.args["path"]\nopen(x)', 'open("known.txt")'),
    ("CS005", "python", 'api_key = "a_long_dummy_credential"', 'api_key = os.environ["API_KEY"]'),
    ("CS006", "python", "eval(input())", "json.loads(input())"),
    ("CS007", "python", "pickle.loads(data)", "yaml.safe_load(data)"),
    (
        "CS008",
        "python",
        "password_hash = hashlib.md5(password.encode())",
        "password_hash = hasher.hash(password)",
    ),
    ("CS009", "python", "hashlib.md5(data)", "hashlib.sha256(data)"),
    ("CS010", "python", "token = random.randint(1000,9999)", "token = secrets.token_urlsafe(32)"),
    (
        "CS011",
        "python",
        'x = request.args["url"]\nrequests.get(x)',
        'requests.get("https://example.com", timeout=3)',
    ),
    ("CS012", "python", 'allow_origins=["*"]', 'allow_origins=["https://example.com"]'),
    ("CS013", "python", "app.run(debug=True)", "app.run(debug=False)"),
    (
        "CS014",
        "javascript",
        "const x = req.query.x;\nelement.innerHTML = x;",
        "element.textContent = req.query.x;",
    ),
    ("CS015", "python", 'subprocess.run("ls", shell=True)', 'subprocess.run(["ls"], shell=False)'),
    (
        "CS001",
        "javascript",
        "const id = req.query.id;\ndb.query(`SELECT * FROM users WHERE id=${id}`);",
        'db.query("SELECT * FROM users WHERE id=?", [req.query.id]);',
    ),
    ("CS002", "typescript", "const cmd = req.body.cmd;\nexec(cmd);", 'execFile("echo", [req.body.text]);'),
]


@pytest.mark.parametrize("rule,language,bad,good", CASES)
def test_rule_positive_negative(rule, language, bad, good):
    assert rule in {f["rule_id"] for f in analyze(bad, "source.py", language)}
    assert rule not in {f["rule_id"] for f in analyze(good, "source.py", language)}


def test_assignment_alias_and_location():
    code = 'from os import system as run\na = request.args["x"]\nb = a + "!"\nrun(b)'
    finding = next(f for f in analyze(code, "nested/main.py", "python") if f["rule_id"] == "CS002")
    assert finding["start_line"] == 4
    assert finding["file_path"] == "nested/main.py"
    assert finding["data_flow"]


def test_scope_and_overwrite():
    code = 'def bad():\n    x = request.args["x"]\ndef other():\n    open(x)\nx = request.args["x"]\nx = "safe"\nopen(x)'
    assert "CS004" not in {f["rule_id"] for f in analyze(code, "x.py", "python")}


def test_sanitizer_and_raw_sql():
    assert not analyze('cursor.execute("SELECT * FROM users WHERE id=?", (int(input()),))', "x.py", "python")
    assert not analyze("SELECT * FROM users;", "query.sql", "sql")
    assert not analyze("# eval(input())", "x.py", "python")


def test_score_cap_and_fingerprint():
    finding = analyze("eval(input())", "x.py", "python")[0]
    assert score([]) == 100
    assert score([finding] * 100) == 70
    assert fingerprint("CS006", "x.py", "eval( x )") == fingerprint("CS006", "x.py", "eval(x)")


def test_repeated_locations_preserved():
    findings = analyze("eval(x)\neval(x)", "x.py", "python")
    assert [f["start_line"] for f in findings] == [1, 2]


def test_argument_list_is_not_shell_injection():
    safe = 'subprocess.run(["echo", request.args["text"]], shell=False)'
    assert not analyze(safe, "safe.py", "python")
    bad = 'os.system(html.escape(request.args["text"]))'
    assert "CS002" in {f["rule_id"] for f in analyze(bad, "bad.py", "python")}


def test_invalid_python_is_not_reported_as_clean():
    from app.uploads import InputError

    with pytest.raises(InputError) as error:
        analyze("def broken(:", "bad.py", "python")
    assert error.value.code == "INVALID_PYTHON"
