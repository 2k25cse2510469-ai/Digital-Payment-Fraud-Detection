import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable
)


def generate_fraud_pdf_report(summary, transactions, filename="organisation_fraud_report.pdf"):
    """
    Generates a professional PDF report highlighting suspicious transactions
    and overall risk distribution for organisations.
    Returns: BytesIO buffer containing the PDF bytes.
    """
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    story = []
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#0f2c42")
    )

    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#64748b")
    )

    section_heading = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#1e3a5f"),
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        "BodyDark",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#1f2937")
    )

    table_header_style = ParagraphStyle(
        "TableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=colors.white
    )

    table_cell_style = ParagraphStyle(
        "TableCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#1e293b")
    )

    # 1. Header & Title
    story.append(Paragraph("DIGITAL PAYMENT FRAUD AUDIT REPORT", title_style))
    now_str = datetime.now().strftime("%d %B %Y, %I:%M %p")
    story.append(Paragraph(f"Generated for Organisational Transaction Review | Timestamp: {now_str}", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#123b59"), spaceAfter=14))

    # 2. Executive Summary Metrics Box
    total_tx = summary.get("total", len(transactions))
    low_cnt = summary.get("low", 0)
    med_cnt = summary.get("medium", 0)
    high_cnt = summary.get("high", 0)
    total_vol = summary.get("total_volume", 0)
    high_vol = summary.get("high_risk_volume", 0)

    low_pct = f"{(low_cnt / total_tx * 100):.1f}%" if total_tx > 0 else "0%"
    med_pct = f"{(med_cnt / total_tx * 100):.1f}%" if total_tx > 0 else "0%"
    high_pct = f"{(high_cnt / total_tx * 100):.1f}%" if total_tx > 0 else "0%"

    summary_cards_data = [
        [
            Paragraph("<b>Total Analyzed</b>", table_cell_style),
            Paragraph("<b>Low Risk</b>", table_cell_style),
            Paragraph("<b>Medium Caution</b>", table_cell_style),
            Paragraph("<b>High Suspicion</b>", table_cell_style),
            Paragraph("<b>Suspicious Volume</b>", table_cell_style),
        ],
        [
            Paragraph(f"<font size=13 color='#0f2c42'><b>{total_tx}</b></font>", body_style),
            Paragraph(f"<font size=13 color='#15803d'><b>{low_cnt}</b></font><br/><font size=7 color='#64748b'>({low_pct})</font>", body_style),
            Paragraph(f"<font size=13 color='#b45309'><b>{med_cnt}</b></font><br/><font size=7 color='#64748b'>({med_pct})</font>", body_style),
            Paragraph(f"<font size=13 color='#b91c1c'><b>{high_cnt}</b></font><br/><font size=7 color='#64748b'>({high_pct})</font>", body_style),
            Paragraph(f"<font size=12 color='#b91c1c'><b>INR {high_vol:,.2f}</b></font>", body_style),
        ]
    ]

    summary_table = Table(summary_cards_data, colWidths=[108, 108, 108, 108, 108])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 15))

    # 3. Model Methodology Note
    methodology_text = (
        "<b>Fraud Engine Methodology:</b> Transactions evaluated via trained Random Forest ensemble classifier "
        "(calibrated probability thresholding) combined with behavioral deviation scores across transaction amounts, "
        "frequencies, timing anomalies, channel switches, and authentication attempts. Transactions >= 70% risk require "
        "immediate investigation and preventative intervention."
    )
    story.append(Paragraph(methodology_text, subtitle_style))
    story.append(Spacer(1, 14))

    # 4. Highlighted Suspicious Transactions Table
    story.append(Paragraph("Suspicious & Elevated Risk Transactions (High & Medium)", section_heading))

    suspicious_list = [t for t in transactions if t.get("risk_level") in ("HIGH", "MEDIUM")]
    # Sort by fraud probability descending
    suspicious_list.sort(key=lambda x: float(x.get("fraud_probability", 0)), reverse=True)

    if not suspicious_list:
        story.append(Paragraph("<i>No medium or high risk transactions were identified in this batch.</i>", body_style))
    else:
        # Table of suspicious transactions
        headers = [
            Paragraph("<b>#</b>", table_header_style),
            Paragraph("<b>User / Ref</b>", table_header_style),
            Paragraph("<b>Amount</b>", table_header_style),
            Paragraph("<b>Channel</b>", table_header_style),
            Paragraph("<b>ML Fraud Prob.</b>", table_header_style),
            Paragraph("<b>Risk Level</b>", table_header_style),
            Paragraph("<b>Primary Risk Signals</b>", table_header_style),
        ]

        table_rows = [headers]
        for idx, t in enumerate(suspicious_list[:60], start=1):  # Cap at top 60 in PDF for clarity
            amt = float(t.get("amount", 0))
            prob = float(t.get("fraud_probability", 0))
            lvl = t.get("risk_level", "UNKNOWN")
            user = str(t.get("user_id", f"TXN-{idx:03d}"))
            ch = str(t.get("transaction_type", "—"))

            signals = t.get("signals", "")
            if not signals:
                factors = []
                if amt > 50000: factors.append("High Volume")
                if int(t.get("failed_attempts", 0)) >= 3: factors.append("Auth Failures")
                if int(t.get("is_international", 0)) == 1: factors.append("Cross-Border")
                if int(t.get("merchant_risk", 1)) >= 4: factors.append("High-Risk Merchant")
                if int(t.get("location_changed", 0)) == 1: factors.append("Geo Mismatch")
                signals = ", ".join(factors) if factors else ("Model Anomaly" if lvl == "HIGH" else "Elevated Pattern")

            badge_color = "#b91c1c" if lvl == "HIGH" else "#b45309"

            row = [
                Paragraph(str(idx), table_cell_style),
                Paragraph(user, table_cell_style),
                Paragraph(f"INR {amt:,.2f}", table_cell_style),
                Paragraph(ch, table_cell_style),
                Paragraph(f"<b>{prob:.1f}%</b>", table_cell_style),
                Paragraph(f"<font color='{badge_color}'><b>{lvl}</b></font>", table_cell_style),
                Paragraph(signals, table_cell_style),
            ]
            table_rows.append(row)

        tx_table = Table(table_rows, colWidths=[24, 75, 75, 65, 75, 75, 150])
        tx_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#123b59")),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        story.append(tx_table)

    story.append(Spacer(1, 15))

    # 5. Footer disclaimer
    disclaimer = (
        "<b>Notice:</b> This report is generated automatically by the Digital Payment Fraud Detection and "
        "Anomaly Analysis System. All simulated transfers remain within testing parameters. Flagged transactions "
        "should be cross-checked with organisational payment gateway audit logs."
    )
    story.append(Paragraph(disclaimer, subtitle_style))

    doc.build(story)
    buffer.seek(0)
    return buffer
