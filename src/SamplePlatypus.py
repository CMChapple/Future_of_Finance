from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import Color
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
import pandas as pd
from ClaudeClient import ask

# A4 dimensions, unpacked so the page-drawing callback can reference them.
PAGE_WIDTH, PAGE_HEIGHT = A4

COLORS = {
    "bgc":  "#%02x%02x%02x" % (24, 51, 51),     # Default background
    "bgd":  "#%02x%02x%02x" % (14, 31, 31),
    "fgc":  "#%02x%02x%02x" % (149, 203, 180),   # Default foreground / accent
    "white": "#FFFFFF"
}

# Height of the banner that sits behind the title, in points.
BANNER_HEIGHT = 100

############ VARIABLES For INPUTS ############
# These variables are printed onto the pdf and will be passed down from the previous code. Currently contains place holders
date = "15 June, 2026"
subsidiary = "UK Parent Company"
symbol = "\u00A3"
currencyType = f"GBP ({symbol})"
basis = "Accural"
positionSummary = {"Category": ["Assets", "Assets", "Assets", "Liabilities", "Liabilities", "Equity", "Equity"], "Sub-Category": ["Current Assets", "Fixed Assets", "Other Assets", "Current Liabilities", "Long-Term Liabilities", "Retained Earnings", "Net Income (Current Period)"], "Amount":[7230209.43, 63015, 0, 34141.2, 0, 5412431, 1846652.23]}
positionSummary = pd.DataFrame(data= positionSummary)

balanced = False
balanceText = ""

def currency(amount):
    return f"{symbol}{amount:,.2f}"


def draw_first_page(canvas, doc):
    """Draw a teal banner across the top of page 1.

    Hooked in via onFirstPage below. ReportLab runs this at the *start* of the
    page, before the story's flowables are laid down — so the rectangle lands
    behind the title text rather than on top of it.
    """
    canvas.saveState()
    canvas.setFillColor(COLORS["bgc"])
    # rect(x, y, width, height): anchored at the bottom-left, so start
    # BANNER_HEIGHT down from the top and fill the full page width.
    pad = 10
    canvas.rect(pad, PAGE_HEIGHT - BANNER_HEIGHT - pad, PAGE_WIDTH - 2 * pad, BANNER_HEIGHT,
                stroke=0, fill=1)
    canvas.restoreState()


doc = SimpleDocTemplate("SamplePlatypus.pdf", pagesize=A4, topMargin=30)

doc.topMargin, doc.bottomMargin = 32, 32
doc.rightMargin, doc.leftMargin  = 50, 50

styles = getSampleStyleSheet()

# Color the title with the same placeholder teal, and open up the gap to the
# line beneath it (the "Title" style ships with spaceAfter=6).
styles["Title"].textColor = COLORS["fgc"]
# styles["Title"].spaceAfter =

# "Subtitle" isn't a built-in sample style, so register our own. parent=Title
# inherits the centered alignment + font as a starting point; we just shrink
# it, recolor it, and add space before the body. (textColor takes 0-1 floats
# or a hex string — NOT a 0-255 tuple.)
styles.add(ParagraphStyle(
    name="Subtitle",
    parent=styles["Title"],
    fontSize=13,
    leading=16,
    spaceAfter=36,
    textColor="#ffffff",
))

styles.add(ParagraphStyle(
    name="Truthity",
    parent=styles["Normal"],
    fontSize=11,
    leading=16,
    spaceAfter=36,
    textColor="#838383",  
))


# Build the position-summary table: group by "Category" (keeping first-
# appearance order via sort=False) and emit each group's sub-category rows
# followed by a bold subtotal row. Category never gets its own column — it
# only names the subtotal — so each data row stays "Sub-Category | Amount".
table_data = [['Account Category', 'Amount']]

subTot = {}
subtotal_rows = []   # row indices we'll style as subtotals
for category, group in positionSummary.groupby("Category", sort=False):
    for _, row in group.iterrows():
        table_data.append([row["Sub-Category"], f"{currency(row['Amount'])}"])
    subTot[category] = group["Amount"].sum()
    table_data.append([f"Total {category}", f"{currency(subTot[category])}"])
    subtotal_rows.append(len(table_data) - 1)

balanced =  currency(subTot["Assets"]) == currency(subTot["Liabilities"] + subTot["Equity"])
if balanced:
    balanceScript = [f"Your <b>Assets</b> ({currency(subTot["Assets"])}) are equal to your <b>Liabilities</b> ({currency(subTot["Liabilities"])}) plus your <b>Equity</b> ({currency(subTot["Equity"])}).",""]
    balanceText = "<b>Your books are balanced.</b>"
    verdict_color = "#009130"
else:
    balanceScript = [f"Your <b>Assets</b> ({currency(subTot["Assets"])}) are <b>not equal</b> to your <b>liabilities</b> ({currency(subTot["Liabilities"])}) plus your <b>equity</b> ({currency(subTot["Equity"])}) ",f"which is {currency(subTot["Equity"] + subTot["Liabilities"])}."]
    balanceText = "<b>Your books are not balanced.</b>"
    verdict_color = "#D10000"

table_style = [
    # Header row: teal background, light accent text, bold.
    ("BACKGROUND",    (0, 0), (-1, 0), COLORS["bgc"]),
    ("TEXTCOLOR",     (0, 0), (-1, 0), COLORS["fgc"]),
    ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
    # Numbers read better flush-right.
    ("ALIGN",         (1, 0), (1, -1), "RIGHT"),
    # No grid lines — keep it clean; just a little padding so cells breathe.
    ("TOPPADDING",    (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ("LEFTPADDING",   (0, 0), (-1, -1), 8),
    ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
]
# Set each subtotal row apart: bold, with the header palette inverted.
for r in subtotal_rows:
    table_style.append(("FONTNAME",   (0, r), (-1, r), "Helvetica-Bold"))
    table_style.append(("BACKGROUND", (0, r), (-1, r), COLORS["fgc"]))
    table_style.append(("TEXTCOLOR",  (0, r), (-1, r), COLORS["bgc"]))

# colWidths sum to doc.width (page width minus L/R margins) so the table
# stretches edge to edge; 70/30 favors the sub-category labels over amounts.
position_table = Table(table_data, hAlign="CENTER",
                       colWidths=[doc.width * 0.7, doc.width * 0.3])
position_table.setStyle(TableStyle(table_style))

# The verdict color (red/green) Truthity resolved to above; reused inline so
# balanceText can keep that color while sharing a line with other text.


story = [
    Paragraph(f"Financial Report: {subsidiary}", styles["Title"]),
    Paragraph(f"As of {date} | Currency: {currencyType} | Basis: {basis}", styles["Subtitle"]),
    Paragraph("Position Summary", styles["Heading1"]),
    position_table,
    Paragraph(balanceScript[0], styles["Normal"]),
    Paragraph(f'{balanceScript[1]} <font color="{verdict_color}">{balanceText}</font>', styles["Normal"]),
    Paragraph("Health Check", styles["Heading1"])
]

doc.build(story, onFirstPage=draw_first_page)