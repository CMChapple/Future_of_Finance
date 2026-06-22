from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
from GUI import COLORS
from pandas import DataFrame


# A4 dimensions, unpacked so the page-drawing callback can reference them.
PAGE_WIDTH, PAGE_HEIGHT = A4

# Height of the banner that sits behind the title, in points.
BANNER_HEIGHT = 100

subsidiary = "UK Parent Company"
symbol = "\u00A3"

doc = SimpleDocTemplate("HealthCheck.pdf", pagesize=A4, topMargin=30)

doc.topMargin, doc.bottomMargin = 32, 32
doc.rightMargin, doc.leftMargin  = 50, 50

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

def currency(amount):
    return f"{symbol}{abs(amount):,.2f}"

styles = getSampleStyleSheet()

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

# A centered variant of Heading1 (the base style stays left-aligned for the
# other headings). alignment=TA_CENTER is the only difference.
styles.add(ParagraphStyle(
    name="Centered",
    parent=styles["Normal"],
    alignment=TA_CENTER,
))

tableStyle = [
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

def buildTable(df):
    """Append (category, balance) rows to tableData and bold any subtotal rows.

    `rows` is any iterable of 2-item sequences — no pandas required, e.g.
        [("Current Assets", 7230200.43), ("Total Assets", 7293215.43), ...]
    The caller turns its DataFrame into this with:
        list(zip(df["category"], df["balance"]))
    """
    tableData = [['Account Category', 'Amount']]
    subtotalRows = []
    for _, row in df.iterrows():
        tableData.append([row["category"], currency(row["balance"])])
        if str(row["category"]).startswith("Total"):
            subtotalRows.append(len(tableData) - 1)
    # Set each subtotal row apart: bold, with the header palette inverted.
    for r in subtotalRows:
        tableStyle.append(("FONTNAME",   (0, r), (-1, r), "Helvetica-Bold"))
        tableStyle.append(("BACKGROUND", (0, r), (-1, r), COLORS["fgc"]))
        tableStyle.append(("TEXTCOLOR",  (0, r), (-1, r), COLORS["bgc"]))
    # Stretch the table across the full text frame (page width minus the L/R
    # margins) so it occupies the page. 70/30 favors the category labels over
    # the amount column.
    frameWidth = PAGE_WIDTH - doc.leftMargin - doc.rightMargin
    return Table(tableData, colWidths=[frameWidth * 0.7, frameWidth * 0.3],
                 style=tableStyle)


# A list to allow programatic selection of styles
styleMap = [styles["Title"], styles["Subtitle"], styles["Heading1"], styles["Heading2"], styles["Heading3"], styles["Normal"]]
# Recursively Builds the story from an array of strings
def buildStory(inputStory, story=None, layer=0):
    for item in inputStory:
        if type(item) == str:
            story += [Paragraph(item, styleMap[layer])]
        if type(item) == DataFrame:
            table = buildTable(item)
            story += [table]
        if type(item) == list:
            buildStory(item, story, layer + 1)
    return story

def buildPDF(story):
    story = buildStory(story, [])
    doc.build(story, onFirstPage=draw_first_page)