"""
:author: Christopher Chapple
:credits: Christopher Chapple
:version: 0.26.7.27
:maintainer: Christopher Chapple
:email: christopher@cloudoingood.com
:status: Development

The Future of Finance — PDF Creator.

This file handles the output generation using the Reportlab library.
It is mainly accessed by its buildPDF method which takes in a list of objects
and converts it to a ReportLab Story object which is then printed to a pdf
and downloaded to the specified directory.
"""

from reportlab.lib.pagesizes    import A4
from reportlab.lib.styles       import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus         import SimpleDocTemplate, Paragraph, Table
from Styles                     import COLORS
from pandas                     import DataFrame



PAGE_WIDTH, PAGE_HEIGHT = A4    # Unpacked page size
BANNER_HEIGHT = 100             # Height of the banner that sits behind the title, in points.
margins = (32, 50)              # The page margins [top/bottom, left/right]

def draw_first_page(canvas, doc):
    """Draw a teal banner across the top of page 1.

    Hooked in via onFirstPage below. ReportLab runs this at the *start* of the
    page, before the story's flowables are laid down, so the rectangle lands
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

styles = getSampleStyleSheet()

styles["Normal"].spaceAfter = 12 # Creates a space after paragraphs

# Adds a new style for the subheader
styles.add(ParagraphStyle(
    name="Subtitle",
    parent=styles["Title"],
    fontSize=13,
    leading=16,
    spaceAfter=36,
    textColor="#e6e6e6",
))

table_origin = [
    # Header row: teal background, light accent text, bold.
    ("BACKGROUND",    (0, 0), (-1, 0), COLORS["bgc"]),
    ("BACKGROUND",    (0, 1), (0, -1), COLORS["fgcb"]),
    ("TEXTCOLOR",     (0, 0), (-1, 0), COLORS["fgc"]),
    ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
    # Numbers read better flush-right.
    ("ALIGN",         (1, 0), (-1, -1), "RIGHT"),
    # No grid lines — keep it clean; just a little padding so cells breathe.
    ("TOPPADDING",    (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ("LEFTPADDING",   (0, 0), (-1, -1), 8),
    ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
    ("ROWBACKGROUNDS", (1, 1), (-1, -1), [COLORS["white"], COLORS["grey"]]),
]



def buildTable(dataframe: DataFrame):
    """
    Creates a table with formatting from a Pandas DataFrame object. Rows that start with the keyword "Total" will be emphasized.

    :param dataframe: A DataFrame containing data to be converted
    :returns: A Table containing all the data of the input DataFrame
    :rtype: Table
    """
    table_style     = table_origin[:]   # Resets the table_style with a fresh coppy
    tableData       = []                # Holds the content of the table
    subtotal_rows   = []                # Holds the indexes of subtotals
    total_rows      = []                # Holds the indexes of totals

    # Set first row to column titles with title case lettering
    tableData.append(dataframe.columns.values.tolist())
    for i in range(len(tableData[0])):
        tableData[0][i] = tableData[0][i].title()


    for _, row in dataframe.iterrows():
        tableData.append(row.tolist())
        if "category" in list(row.index):
            if str(row["category"]).startswith("Total"):    # If the row starts with 'Total' it is a subtotal
                subtotal_rows.append(len(tableData) - 1)    # IE 'Total Assets', then add the index to the list
            if str(row["category"]).startswith("TOTAL"):    # If the row starts with 'TOTAL' it is a grand total
                total_rows.append(len(tableData) - 1)       # IE 'TOTAL CHANGE IN CASH', then add the index to the list

    # Set each subtotal row apart: bold, with the header palette inverted.
    for r in subtotal_rows: # For each index in st_r change the style of that row
        table_style.append(("FONTNAME",   (0, r), (-1, r), "Helvetica-Bold"))
        table_style.append(("BACKGROUND", (0, r), (-1, r), COLORS["fgc"]))
        table_style.append(("TEXTCOLOR",  (0, r), (-1, r), COLORS["bgc"]))
    # Set each total row apart: bold, with the header palette.
    for r in total_rows:    # For each index in t-r change the style of that row
        table_style.append(("FONTNAME",   (0, r), (-1, r), "Helvetica-Bold"))
        table_style.append(("BACKGROUND", (0, r), (-1, r), COLORS["bgc"]))
        table_style.append(("TEXTCOLOR",  (0, r), (-1, r), COLORS["fgc"]))

    # Sets the width of the table to the margins if there are less than 4 columns wide
    # If there are more than 3, then use the tables native width
    frameWidth  = PAGE_WIDTH - (4 * margins[1])
    num_col     = len(tableData[0])
    if num_col <= 3:
        table = Table(tableData, colWidths= frameWidth/num_col,style=table_style, spaceAfter=12)
    else:
        table = Table(tableData,style=table_style, spaceAfter=12)

    # spaceAfter is a Flowable attribute (in points), so the layout engine leaves
    # 6pt of room below every table — no manual Spacer needed.
    table.spaceAfter = 6
    return table


# A list to allow programmatic selection of styles
styleMap = [styles["Title"], styles["Subtitle"], styles["Heading1"], styles["Heading2"], styles["Heading3"], styles["Normal"]]

def buildStory(inputStory: list, story: list =None, layer=0):
    """Takes the multidimensional list of Strings (paragraphs and headers) and Dataframes (tables) as an input and converts it into a one dimensional list of Platypus objects based on dimension through recursion. 

    Allows for files to pass stories without importing extra libraries and makes story creation appear as a readable hierarchy
    
    :param inputStory: A list of String and Dataframe objects to be displayed
    :param story: A list object that collects objects top down
    :param layer: An int that stores the current recursive step

    :returns: A list of Platypus objects
    :rtype: list
    """
    for item in inputStory:
        if type(item) == str:   # If the item is a string, then make it a Paragraph
            if "<p>" in item:   # Check for multi paragraph string
                for paragraph in item.split("</p>"):
                    entry = paragraph.replace("<p>", "").strip() # Remove the tags
                    if entry:   # Ignores empty lines
                        story += [Paragraph(entry, styleMap[layer])]
            else:
                story += [Paragraph(item, styleMap[layer])]

        if type(item) == DataFrame: # If the item is a DataFrame, then build a table out of it
            table = buildTable(item)
            story += [table]

        if type(item) == list:  # If the item is a list then enter it as a parameter with +1 layer
            buildStory(item, story, layer + 1)
    
    return story


def view_story(story, layer = 0):
    for item in story:
        if type(item) == list:
            view_story(item, layer + 1)
        elif type(item) == str:
            print(layer, ("   " * layer) + item[:10] + "...")
        elif type(item) == DataFrame:
            print(layer, ("   " * layer) + item.to_string(index=False)[:10] + "...")


def buildPDF(story:list, path:str):
    """
    Acts as the main method, calls buildStory() using an inputed list 
    and then creates a document and downlaods it to the specified directory

    :param story: A list of strings, DataFrames, and nested lists. This will be processed into a true ReportLab Story object. This list may contain up to five nested lists with each list corresponding to a 'layer' of the pdf going from [title, [subtitle, [header1, [header2, [header3, [text]]]]]]
    :param path: A string representing the desired location. Should include the desired file name (i.e. /.../Documents/CashFlow.pdf)
    """

    doc = SimpleDocTemplate(path, pagesize=A4, topMargin=30)
    doc.topMargin, doc.bottomMargin = margins[0], margins[0]
    doc.rightMargin, doc.leftMargin  = margins[1], margins[1]

    story = buildStory(story, [])
    doc.build(story, onFirstPage=draw_first_page)