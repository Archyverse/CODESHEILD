"""Reports share one snapshot and escape all user-controlled strings."""

import html
import io
from collections import Counter

from . import database as db
from .services import require
from .uploads import InputError

DISCLAIMER = (
    "Educational static analysis; this report does not guarantee secure code. "
    "Rules use limited same-file heuristics. Model confidence is not a calibrated probability. "
    "Score: 100 minus severity weights (25/15/7/3) times final confidence, capped at 30 per rule. "
    "Review findings manually. Full source is deleted after processing; evidence snippets remain."
)


def snapshot(ident):
    scan = require(db.Scan, ident)
    if scan["status"] != "completed":
        raise InputError("SCAN_INCOMPLETE", "Reports are available after a successful scan.", 409)
    findings = db.listing(db.Finding, scan_id=ident)
    return {
        "application": "CodeShield",
        "scan": scan,
        "findings": findings,
        "severity_summary": dict(Counter(f["severity"] for f in findings)),
        "methodology": DISCLAIMER,
    }


def html_report(data):
    esc = lambda value: html.escape(str(value))
    scan = data["scan"]
    parts = [
        f'<!doctype html><html lang="en"><meta charset="utf-8"><title>CodeShield report</title><style>body{{font:16px system-ui;max-width:960px;margin:40px auto;padding:20px;color:#17233d}}article{{border-top:1px solid #ccc;padding:20px 0}}pre{{white-space:pre-wrap;background:#f1f5f9;padding:16px}}h1,h2{{color:#324eca}}</style><h1>CodeShield · Scan report</h1><p>Score: {scan["security_score"]}/100 · ML: {esc(scan["ml_status"])}</p><p>{esc(DISCLAIMER)}</p><pre>{esc(__import__("json").dumps(scan, indent=2))}</pre>'
    ]
    for f in data["findings"]:
        parts.append(
            f"<article><h2>{esc(f['severity'])} · {esc(f['title'])}</h2><p>{esc(f['file_path'])}:{f['start_line']} · {esc(f['cwe_id'])} · {esc(f['status'])}</p><p>{esc(f['description'])}</p><pre>{esc(f['code_snippet'])}</pre><p>{esc(f['recommendation'])}</p><pre>{esc(f['secure_example'])}</pre><p>Rule confidence: {f['rule_confidence']} · Model confidence: {esc(f['ml_confidence'])} · Final: {f['final_confidence']} · Model: {esc(f['ml_model_version'])}</p></article>"
        )
    return "".join(parts) + "</html>"


def pdf_report(data):
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer

    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    styles["Code"].fontSize = 8
    styles["Code"].alignment = TA_LEFT
    document = SimpleDocTemplate(buffer, title="CodeShield scan report", rightMargin=36, leftMargin=36)
    story = [
        Paragraph("CodeShield — Security review", styles["Title"]),
        Paragraph(
            f"Score: {data['scan']['security_score']}/100; ML: {html.escape(data['scan']['ml_status'])}",
            styles["Normal"],
        ),
        Paragraph(html.escape(DISCLAIMER), styles["Normal"]),
        Spacer(1, 16),
    ]
    for f in data["findings"]:
        for value, style in [
            (f"{f['severity']}: {f['title']}", "Heading2"),
            (f"{f['file_path']}:{f['start_line']} — {f['cwe_id']} — {f['status']}", "Normal"),
            (f["description"], "Normal"),
            (f["recommendation"], "Normal"),
            (
                f"Rule: {f['rule_confidence']}; ML: {f['ml_confidence']}; final: {f['final_confidence']}; model: {f['ml_model_version']}",
                "Normal",
            ),
        ]:
            story.append(Paragraph(html.escape(value), styles[style]))
        story.extend(
            [
                Preformatted(f["code_snippet"], styles["Code"], maxLineLength=90),
                Paragraph("Safer pattern", styles["Heading3"]),
                Preformatted(f["secure_example"], styles["Code"], maxLineLength=90),
                Spacer(1, 12),
            ]
        )
    document.build(story)
    return buffer.getvalue()
