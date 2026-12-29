"""PDF report generator for CodeAuth AI analysis results."""

import io
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


# Palette
PRIMARY = colors.HexColor("#1E293B")      # Deep slate
ACCENT = colors.HexColor("#4F46E5")       # Indigo
HUMAN_COLOR = colors.HexColor("#0D9488")  # Teal
AI_COLOR = colors.HexColor("#E11D48")     # Rose
GOOD_COLOR = colors.HexColor("#16A34A")   # Green
WARN_COLOR = colors.HexColor("#D97706")   # Amber
MUTED = colors.HexColor("#64748B")        # Slate gray
BG_LIGHT = colors.HexColor("#F8FAFC")     # Light card fill
BORDER = colors.HexColor("#CBD5E1")       # Hairline border


def _safe(value, fallback="N/A"):
    """Safely convert any value to XML-escaped text for ReportLab Paragraphs."""
    if value is None:
        return escape(fallback)
    text = str(value).strip()
    if not text:
        return escape(fallback)
    return escape(text).replace("\n", "<br/>")


def _score_color(score):
    if score >= 85:
        return GOOD_COLOR
    if score >= 70:
        return HUMAN_COLOR
    if score >= 50:
        return WARN_COLOR
    return AI_COLOR


def _make_authorship_bar(human_pct, ai_pct, width=460, height=24):
    """Build a horizontal stacked bar chart showing Human vs AI likelihood."""
    drawing = Drawing(width, height + 18)
    human_ratio = max(0.0, min(1.0, float(human_pct) / 100.0))
    human_w = width * human_ratio
    ai_w = width - human_w

    if human_w > 0:
        drawing.add(
            Rect(0, 14, human_w, height, fillColor=HUMAN_COLOR, strokeColor=None)
        )
    if ai_w > 0:
        drawing.add(
            Rect(human_w, 14, ai_w, height, fillColor=AI_COLOR, strokeColor=None)
        )

    drawing.add(
        String(
            0,
            2,
            f"Human-written: {round(human_pct)}%",
            fontName="Helvetica-Bold",
            fontSize=9,
            fillColor=HUMAN_COLOR,
        )
    )
    drawing.add(
        String(
            width - 105,
            2,
            f"AI-generated: {round(ai_pct)}%",
            fontName="Helvetica-Bold",
            fontSize=9,
            fillColor=AI_COLOR,
        )
    )
    return drawing


def _make_score_bar(label, score, width=460, height=16):
    """Build a single horizontal progress bar for a 0-100 score."""
    clamped = max(0.0, min(100.0, float(score)))
    drawing = Drawing(width, height + 14)
    drawing.add(
        String(
            0,
            height + 3,
            f"{label}: {round(clamped)}/100",
            fontName="Helvetica-Bold",
            fontSize=9,
            fillColor=PRIMARY,
        )
    )
    drawing.add(
        Rect(0, 0, width, height, fillColor=colors.HexColor("#E2E8F0"), strokeColor=None)
    )
    fill_w = width * (clamped / 100.0)
    if fill_w > 0:
        drawing.add(
            Rect(0, 0, fill_w, height, fillColor=_score_color(clamped), strokeColor=None)
        )
    return drawing


def _bullet_list(items, style, empty_text="None detected."):
    if not items:
        return Paragraph(_safe(empty_text), style)
    return ListFlowable(
        [
            ListItem(Paragraph(_safe(item), style), leftIndent=12)
            for item in items
        ],
        bulletType="bullet",
        start="•",
        leftIndent=14,
        spaceBefore=2,
        spaceAfter=4,
    )


def _add_page_footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(1.8 * cm, 1.4 * cm, A4[0] - 1.8 * cm, 1.4 * cm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(1.8 * cm, 0.9 * cm, "CodeAuth AI — Analysis Report")
    canvas.drawRightString(
        A4[0] - 1.8 * cm, 0.9 * cm, f"Page {doc.page}"
    )
    canvas.restoreState()


def generate_pdf_report(
    result,
    source_name="Pasted code",
    analysis_timestamp=None,
):
    """Generate a professionally formatted PDF report and return its bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.9 * cm,
        title="CodeAuth AI Analysis Report",
        author="CodeAuth AI",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=26,
        textColor=colors.white,
        alignment=0,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#E2E8F0"),
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        textColor=ACCENT,
        spaceBefore=12,
        spaceAfter=6,
    )
    subheading_style = ParagraphStyle(
        "SubHeading",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=PRIMARY,
        spaceBefore=6,
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=PRIMARY,
        spaceAfter=4,
    )
    note_style = ParagraphStyle(
        "Note",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        leading=12,
        textColor=MUTED,
        spaceAfter=4,
    )

    timestamp = analysis_timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    authorship = result.get("authorship", {})
    quality = result.get("quality", {})
    preprocessing = result.get("preprocessing", {})
    structure = result.get("structure", {})
    readability = quality.get("readability", {})
    naming = quality.get("naming_conventions", {})
    duplication = quality.get("code_duplication", {})
    errors = quality.get("error_prone_patterns", {})
    optimization = quality.get("optimization_suggestions", [])
    gemini = quality.get("gemini_recommendations", {})

    story = []

    # 1. Header Banner (Project Name & 2. Analysis Date)
    banner_data = [
        [
            Paragraph("CodeAuth AI", title_style),
        ],
        [
            Paragraph(
                "AI-Powered Code Authorship &amp; Quality Analysis Report",
                subtitle_style,
            )
        ],
        [
            Paragraph(
                f"Analysis Date: {_safe(timestamp)} &nbsp;&nbsp;|&nbsp;&nbsp; "
                f"Source: {_safe(source_name)}",
                subtitle_style,
            )
        ],
    ]
    banner = Table(banner_data, colWidths=[doc.width])
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PRIMARY),
                ("LEFTPADDING", (0, 0), (-1, -1), 16),
                ("RIGHTPADDING", (0, 0), (-1, -1), 16),
                ("TOPPADDING", (0, 0), (0, 0), 14),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 14),
                ("TOPPADDING", (0, 1), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -2), 2),
                ("LINEBELOW", (0, -1), (-1, -1), 3, ACCENT),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 10))

    # Executive Summary Cards (Human %, AI %, Classification, Quality Score)
    human_pct = authorship.get("human_likelihood", 50)
    ai_pct = authorship.get("ai_likelihood", 50)
    auth_class = authorship.get("classification", "Mixed / Uncertain")
    quality_score = quality.get("overall_quality_score", 0)
    quality_class = quality.get("quality_classification", "Unknown")

    summary_cards = Table(
        [
            [
                Paragraph("<b>HUMAN LIKELIHOOD</b>", note_style),
                Paragraph("<b>AI LIKELIHOOD</b>", note_style),
                Paragraph("<b>QUALITY SCORE</b>", note_style),
                Paragraph("<b>CLASSIFICATION</b>", note_style),
            ],
            [
                Paragraph(
                    f'<font size="16" color="#0D9488"><b>{round(human_pct)}%</b></font>',
                    body_style,
                ),
                Paragraph(
                    f'<font size="16" color="#E11D48"><b>{round(ai_pct)}%</b></font>',
                    body_style,
                ),
                Paragraph(
                    f'<font size="16" color="#4F46E5"><b>{round(quality_score)}/100</b></font>',
                    body_style,
                ),
                Paragraph(
                    f'<b>{_safe(auth_class)}</b><br/><font size="8" color="#64748B">'
                    f"Quality: {_safe(quality_class)}</font>",
                    body_style,
                ),
            ],
        ],
        colWidths=[doc.width * 0.22, doc.width * 0.22, doc.width * 0.22, doc.width * 0.34],
    )
    summary_cards.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), BG_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(summary_cards)
    story.append(Spacer(1, 8))

    # 3. Code Summary
    story.append(Paragraph("1. Code Summary", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceAfter=6))

    summary_rows = [
        ["Metric", "Value", "Metric", "Value"],
        [
            "Total Lines",
            str(preprocessing.get("total_lines", 0)),
            "Functions",
            str(structure.get("functions", 0)),
        ],
        [
            "Code Lines",
            str(preprocessing.get("code_lines", 0)),
            "Classes",
            str(structure.get("classes", 0)),
        ],
        [
            "Comment Lines",
            str(preprocessing.get("comment_lines", 0)),
            "For / While Loops",
            f'{structure.get("for_loops", 0)} / {structure.get("while_loops", 0)}',
        ],
        [
            "Blank Lines",
            str(preprocessing.get("blank_lines", 0)),
            "If Conditions",
            str(structure.get("conditions", 0)),
        ],
        [
            "Imports",
            str(structure.get("imports", 0)),
            "Try Blocks / Returns",
            f'{structure.get("try_blocks", 0)} / {structure.get("return_statements", 0)}',
        ],
    ]
    code_table = Table(
        summary_rows,
        colWidths=[doc.width * 0.27, doc.width * 0.23, doc.width * 0.27, doc.width * 0.23],
    )
    code_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(code_table)

    # 4, 5, 6. Authorship Analysis
    story.append(Paragraph("2. Code Authorship Analysis", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceAfter=6))
    story.append(_make_authorship_bar(human_pct, ai_pct, width=doc.width))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            f"<b>Classification:</b> {_safe(auth_class)} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Status:</b> {_safe(result.get('authorship_status', 'Success'))}",
            body_style,
        )
    )
    story.append(
        Paragraph(
            f"<b>Assessment:</b> {_safe(authorship.get('explanation', 'No explanation available.'))}",
            body_style,
        )
    )

    obs_table = Table(
        [
            [
                Paragraph("<b>Human-Associated Indicators &amp; Observations</b>", subheading_style),
                Paragraph("<b>AI-Associated Indicators &amp; Observations</b>", subheading_style),
            ],
            [
                _bullet_list(
                    authorship.get("human_indicators", [])
                    + authorship.get("human_observations", []),
                    body_style,
                    "No strong human-style indicators noted.",
                ),
                _bullet_list(
                    authorship.get("ai_indicators", [])
                    + authorship.get("ai_observations", []),
                    body_style,
                    "No strong AI-style indicators noted.",
                ),
            ],
        ],
        colWidths=[doc.width * 0.5, doc.width * 0.5],
    )
    obs_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BG_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(Spacer(1, 4))
    story.append(obs_table)

    # 7. Code Quality Overview
    story.append(Paragraph("3. Code Quality Score", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceAfter=6))
    story.append(
        _make_score_bar(
            f"Overall Quality ({quality_class})",
            quality_score,
            width=doc.width,
        )
    )
    story.append(Spacer(1, 6))
    story.append(
        _make_score_bar(
            "Readability Score",
            readability.get("readability_score", 0),
            width=doc.width,
        )
    )
    story.append(Spacer(1, 6))
    story.append(
        _make_score_bar(
            "Naming Convention Score",
            naming.get("naming_score", 0),
            width=doc.width,
        )
    )

    # 8. Readability Analysis
    story.append(Paragraph("4. Readability Analysis", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceAfter=6))
    story.append(
        Paragraph(
            f"<b>Readability Score:</b> {readability.get('readability_score', 0)}/100 "
            f"&nbsp;|&nbsp; <b>Total Lines:</b> {readability.get('total_lines', 0)} "
            f"&nbsp;|&nbsp; <b>Comment Lines:</b> {readability.get('comment_lines', 0)} "
            f"&nbsp;|&nbsp; <b>Long Lines (&gt;88 chars):</b> {readability.get('long_line_count', 0)}",
            body_style,
        )
    )
    long_lines = readability.get("long_lines", [])
    if long_lines:
        sample = [
            f"Line {entry['line']} ({entry['length']} characters)"
            for entry in long_lines[:10]
        ]
        story.append(_bullet_list(sample, body_style))
    else:
        story.append(Paragraph("No excessively long lines detected.", body_style))

    # 9. Naming Convention Analysis
    story.append(Paragraph("5. Naming Convention Analysis", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceAfter=6))
    counts = naming.get("naming_counts", {})
    story.append(
        Paragraph(
            f"<b>Naming Score:</b> {naming.get('naming_score', 0)}/100 &nbsp;|&nbsp; "
            f"snake_case: {counts.get('snake_case', 0)} &nbsp;|&nbsp; "
            f"camelCase: {counts.get('camelCase', 0)} &nbsp;|&nbsp; "
            f"PascalCase: {counts.get('PascalCase', 0)} &nbsp;|&nbsp; "
            f"single-char: {counts.get('single_character', 0)}",
            body_style,
        )
    )
    story.append(
        _bullet_list(
            naming.get("issues", []),
            body_style,
            "No major naming convention issues detected.",
        )
    )

    # 10. Code Duplication
    story.append(Paragraph("6. Code Duplication Detection", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceAfter=6))
    dup_count = duplication.get("duplicate_count", 0)
    story.append(Paragraph(f"<b>Repeated 3-line blocks found:</b> {dup_count}", body_style))
    dup_blocks = duplication.get("duplicate_blocks", [])
    if dup_blocks:
        dup_items = [
            f"Repeated {blk['occurrences']}x: " + " / ".join(blk["repeated_block"])
            for blk in dup_blocks[:6]
        ]
        story.append(_bullet_list(dup_items, body_style))
    else:
        story.append(Paragraph("No repeated three-line blocks detected.", body_style))

    # 11. Error-Prone Patterns & Optimization Suggestions
    story.append(Paragraph("7. Error-Prone Patterns &amp; Optimization", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceAfter=6))
    story.append(
        Paragraph(
            f"<b>Potential Issues Detected:</b> {errors.get('issue_count', 0)}",
            body_style,
        )
    )
    story.append(
        _bullet_list(
            errors.get("issues", []),
            body_style,
            "No targeted error-prone patterns detected.",
        )
    )
    if optimization:
        story.append(Paragraph("Optimization Suggestions", subheading_style))
        story.append(_bullet_list(optimization, body_style))

    # 12. Gemini Recommendations
    story.append(Paragraph("8. Gemini AI Improvement Recommendations", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceAfter=6))
    if quality.get("gemini_status") == "Success":
        story.append(
            Paragraph(
                f"<b>Overall Assessment:</b> {_safe(gemini.get('overall_assessment', 'No assessment available.'))}",
                body_style,
            )
        )
        story.append(Paragraph("Strengths", subheading_style))
        story.append(_bullet_list(gemini.get("strengths", []), body_style, "None listed."))

        story.append(Paragraph("Recommended Improvements", subheading_style))
        story.append(_bullet_list(gemini.get("improvements", []), body_style, "None listed."))

        story.append(Paragraph("Optimization Recommendations", subheading_style))
        story.append(
            _bullet_list(
                gemini.get("optimization_recommendations", []),
                body_style,
                "None listed.",
            )
        )

        story.append(Paragraph("Best Practices", subheading_style))
        story.append(_bullet_list(gemini.get("best_practices", []), body_style, "None listed."))
    else:
        story.append(
            Paragraph(
                "Static quality analysis completed, but Gemini AI recommendations "
                f"were unavailable. Reason: {_safe(gemini.get('error', 'Unknown error'))}",
                body_style,
            )
        )

    # 13. Disclaimer
    story.append(Spacer(1, 10))
    disclaimer_box = Table(
        [
            [
                Paragraph(
                    "<b>Disclaimer:</b> CodeAuth AI provides experimental, heuristic-based "
                    "authorship estimates and static code quality assessments. Likelihood "
                    "percentages are probabilistic indicators—not definitive proof of "
                    "human or AI authorship, security, or software correctness. Always "
                    "review code manually before production use.",
                    note_style,
                )
            ]
        ],
        colWidths=[doc.width],
    )
    disclaimer_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEF3C7")),
                ("BOX", (0, 0), (-1, -1), 0.75, WARN_COLOR),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(disclaimer_box)

    doc.build(story, onFirstPage=_add_page_footer, onLaterPages=_add_page_footer)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
