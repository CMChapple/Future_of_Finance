from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, HRFlowable)
from reportlab.lib.enums import TA_LEFT, TA_RIGHT

CCY = "\u00a3"  # GBP pound sign

def money(x):
    return f"{CCY}{x:,.2f}"

# ---- Source figures (NetSuite Balance Sheet, Consolidated, as of 2026-06-11) ----
total_current_assets = 7230209.43
fixed_assets         = 63015.00
other_assets         = 0.00
total_assets         = total_current_assets + fixed_assets + other_assets   # 7,293,224.43

current_liabilities  = 34141.20
long_term_liab       = 0.00
total_liabilities    = current_liabilities + long_term_liab                 # 34,141.20

retained_earnings    = 5412431.00
net_income           = 1846652.23
total_equity         = retained_earnings + net_income                       # 7,259,083.23

current_ratio = total_current_assets / current_liabilities

# Flagged accounts: amount, % of its top-level category, note
flagged = [
    ("1010 - Current account Parent", 5726292.40, total_assets, "Assets",
     "Single intercompany current account holds ~78% of all assets. On a consolidated statement intercompany balances normally eliminate to near zero \u2013 a balance this large warrants review of the elimination ('xElim') postings."),
    ("2010 - Accounts payable", 25731.20, total_liabilities, "Liabilities",
     "Dominates total liabilities, but expected given the very small overall liability base."),
    ("2290 - Tax on Sales (UK VAT)", 7960.00, total_liabilities, "Liabilities",
     "Output VAT payable; normal operating balance, flagged only by the 20% threshold."),
    ("Retained Earnings", 5412431.00, total_equity, "Equity",
     "Accumulated prior-year results; expected to be a large share of equity."),
    ("Net Income (current period)", 1846652.23, total_equity, "Equity",
     "Current-period earnings equal ~25% of equity \u2013 a strong result relative to the accumulated base."),
]

# ---- Document ----
doc = SimpleDocTemplate("/mnt/user-data/outputs/Financial_Report_2026-06-11.pdf",
                        pagesize=A4,
                        leftMargin=20*mm, rightMargin=20*mm,
                        topMargin=18*mm, bottomMargin=18*mm,
                        title="Financial Report",
                        author="NetSuite (UK Parent Company, Consolidated)")

styles = getSampleStyleSheet()
H1 = ParagraphStyle('H1', parent=styles['Title'], fontSize=20, spaceAfter=2, textColor=colors.HexColor("#1a2b4a"))
SUB = ParagraphStyle('SUB', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor("#5a6478"), spaceAfter=2)
H2 = ParagraphStyle('H2', parent=styles['Heading2'], fontSize=13, textColor=colors.HexColor("#1a2b4a"),
                    spaceBefore=14, spaceAfter=6)
BODY = ParagraphStyle('BODY', parent=styles['Normal'], fontSize=9.5, leading=13)
NOTE = ParagraphStyle('NOTE', parent=styles['Normal'], fontSize=8.5, leading=11, textColor=colors.HexColor("#3a3a3a"))
FLAGNAME = ParagraphStyle('FLAGNAME', parent=styles['Normal'], fontSize=9.5, leading=12)

NAVY = colors.HexColor("#1a2b4a")
LIGHT = colors.HexColor("#eef1f6")
GREEN = colors.HexColor("#1b7a3d")
AMBER = colors.HexColor("#9a5b00")

story = []

# Header
story.append(Paragraph("Financial Report", H1))
story.append(Paragraph("UK Parent Company &mdash; Consolidated", SUB))
story.append(Paragraph("As of 11 June 2026 &nbsp;|&nbsp; Source: NetSuite Balance Sheet &nbsp;|&nbsp; Currency: GBP (&pound;)", SUB))
story.append(Spacer(1, 4))
story.append(HRFlowable(width="100%", thickness=1.2, color=NAVY))
story.append(Spacer(1, 8))

# ---------------- Section 1: Financial Position Summary ----------------
story.append(Paragraph("1. Financial Position Summary", H2))

def row(label, amount, bold=False, indent=False):
    lbl = ("&nbsp;&nbsp;&nbsp;&nbsp;" if indent else "") + label
    return [Paragraph(("<b>%s</b>" % lbl) if bold else lbl, BODY),
            Paragraph(("<b>%s</b>" % money(amount)) if bold else money(amount),
                      ParagraphStyle('r', parent=BODY, alignment=TA_RIGHT))]

data = [
    [Paragraph("<b>Account Category</b>", BODY),
     Paragraph("<b>Amount</b>", ParagraphStyle('r', parent=BODY, alignment=TA_RIGHT))],
    row("Current Assets", total_current_assets, indent=True),
    row("Fixed Assets", fixed_assets, indent=True),
    row("Other Assets", other_assets, indent=True),
    row("TOTAL ASSETS", total_assets, bold=True),
    row("Current Liabilities", current_liabilities, indent=True),
    row("Long-Term Liabilities", long_term_liab, indent=True),
    row("TOTAL LIABILITIES", total_liabilities, bold=True),
    row("Retained Earnings", retained_earnings, indent=True),
    row("Net Income (current period)", net_income, indent=True),
    row("TOTAL EQUITY", total_equity, bold=True),
]
t = Table(data, colWidths=[110*mm, 60*mm])
t.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), NAVY),
    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
    ('FONTSIZE', (0,0), (-1,-1), 9.5),
    ('TOPPADDING', (0,0), (-1,-1), 4),
    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ('LINEBELOW', (0,0), (-1,0), 0.5, NAVY),
    ('LINEABOVE', (0,4), (-1,4), 0.5, colors.grey),
    ('LINEABOVE', (0,7), (-1,7), 0.5, colors.grey),
    ('LINEABOVE', (0,10), (-1,10), 0.5, colors.grey),
    ('BACKGROUND', (0,4), (-1,4), LIGHT),
    ('BACKGROUND', (0,7), (-1,7), LIGHT),
    ('BACKGROUND', (0,10), (-1,10), LIGHT),
    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
]))
story.append(t)
story.append(Spacer(1, 8))

# Accounting equation check
eq_rhs = total_liabilities + total_equity
balanced = abs(total_assets - eq_rhs) < 0.01
chk = ("<b>Accounting equation check:</b> Assets %s = Liabilities %s + Equity %s "
       "= %s &nbsp;&rarr;&nbsp; <b><font color='%s'>%s</font></b>") % (
    money(total_assets), money(total_liabilities), money(total_equity),
    money(eq_rhs), GREEN.hexval(),
    "BALANCED" if balanced else "OUT OF BALANCE")
eqbox = Table([[Paragraph(chk, BODY)]], colWidths=[170*mm])
eqbox.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#eaf5ee")),
    ('BOX', (0,0), (-1,-1), 0.6, GREEN),
    ('TOPPADDING', (0,0), (-1,-1), 7),
    ('BOTTOMPADDING', (0,0), (-1,-1), 7),
    ('LEFTPADDING', (0,0), (-1,-1), 8),
    ('RIGHTPADDING', (0,0), (-1,-1), 8),
]))
story.append(eqbox)

# ---------------- Section 2: Health Check ----------------
story.append(Paragraph("2. Health Check", H2))

cr = ("<b>Current Ratio</b> = Current Assets &divide; Current Liabilities = "
      "%s &divide; %s = <b>%.2f</b> &nbsp;(%.0f:1)") % (
      money(total_current_assets), money(current_liabilities),
      current_ratio, current_ratio)
crbox = Table([[Paragraph(cr, BODY)]], colWidths=[170*mm])
crbox.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,-1), LIGHT),
    ('BOX', (0,0), (-1,-1), 0.6, NAVY),
    ('TOPPADDING', (0,0), (-1,-1), 7),
    ('BOTTOMPADDING', (0,0), (-1,-1), 7),
    ('LEFTPADDING', (0,0), (-1,-1), 8),
    ('RIGHTPADDING', (0,0), (-1,-1), 8),
]))
story.append(crbox)
story.append(Spacer(1, 4))
story.append(Paragraph(
    "A ratio above ~2.0 indicates ample short-term liquidity. A reading this extreme "
    "is driven by very small current liabilities combined with the asset concentration "
    "flagged below, rather than by operational strength alone.", NOTE))
story.append(Spacer(1, 8))

story.append(Paragraph("Flagged accounts (exceeding 20% of their category)", BODY))
story.append(Spacer(1, 4))

hdr = [Paragraph("<b>Account</b>", BODY),
       Paragraph("<b>Amount</b>", ParagraphStyle('r', parent=BODY, alignment=TA_RIGHT)),
       Paragraph("<b>% of Category</b>", ParagraphStyle('r', parent=BODY, alignment=TA_RIGHT)),
       Paragraph("<b>Note</b>", BODY)]
frows = [hdr]
for name, amt, cat_total, cat, note in flagged:
    pct = amt / cat_total * 100
    frows.append([
        Paragraph("%s<br/><font size=7 color='#7a7a7a'>Category: %s</font>" % (name, cat), FLAGNAME),
        Paragraph(money(amt), ParagraphStyle('r', parent=BODY, alignment=TA_RIGHT)),
        Paragraph("<b>%.1f%%</b>" % pct, ParagraphStyle('r', parent=BODY, alignment=TA_RIGHT)),
        Paragraph(note, NOTE),
    ])

ft = Table(frows, colWidths=[44*mm, 26*mm, 22*mm, 78*mm], repeatRows=1)
ft.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), NAVY),
    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
    ('FONTSIZE', (0,0), (-1,-1), 8.5),
    ('TOPPADDING', (0,0), (-1,-1), 5),
    ('BOTTOMPADDING', (0,0), (-1,-1), 5),
    ('LEFTPADDING', (0,0), (-1,-1), 6),
    ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#f6f8fb")]),
    ('LINEBELOW', (0,0), (-1,-1), 0.3, colors.HexColor("#d6dbe5")),
]))
story.append(ft)
story.append(Spacer(1, 10))

story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
story.append(Spacer(1, 4))
story.append(Paragraph(
    "Notes: Figures are consolidated for the UK Parent Company as of 11 June 2026, taken from the "
    "NetSuite Balance Sheet. Account flagging uses a 20% threshold against the top-level category "
    "(Assets, Liabilities, Equity). Percentages are rounded to one decimal place. This report is "
    "generated for management review and is not a substitute for statutory financial statements.",
    NOTE))

doc.build(story)
print("PDF created. Equation balanced:", balanced, "| Current ratio:", round(current_ratio,2))
