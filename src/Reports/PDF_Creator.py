if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
from Formatting import COLORS, red_print, text_colors, offset_color
from pandas import DataFrame, MultiIndex


# A4 dimensions, unpacked so the page-drawing callback can reference them.
PAGE_WIDTH, PAGE_HEIGHT = A4

# Height of the banner that sits behind the title, in points.
BANNER_HEIGHT = 100
margins = (32, 50)

styles = getSampleStyleSheet()
styles["Normal"].spaceAfter = 12 # Creates a space after paragraphs
styles["Normal"].fontSize = 8

# Adds a new style for the subheader
styles.add(ParagraphStyle(
    name="Subtitle",
    parent=styles["Title"],
    fontSize=13,
    leading=16,
    spaceAfter=36,
    textColor="#e6e6e6",
))


def draw_first_page(canvas):
    canvas.saveState()
    canvas.setFillColor(COLORS["bgc"])
    pad = 10
    canvas.rect(pad, PAGE_HEIGHT - BANNER_HEIGHT - pad, PAGE_WIDTH - 2 * pad, BANNER_HEIGHT,
                stroke=0, fill=1)
    canvas.restoreState()





tableStyle = [
    # Header row: teal background, light accent text, bold.
    ("BACKGROUND",    (0, 0), (-1, 0), COLORS["bgc"]),
    ("BACKGROUND",    (0, 1), (0, -1), COLORS["fgcb"]),
    ("TEXTCOLOR",     (0, 0), (-1, 0), COLORS["fgc"]),
    ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
    ("ALIGN",         (1, 0), (-1, -1), "RIGHT"),     # Flushes data to the right
    ("TOPPADDING",    (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ("LEFTPADDING",   (0, 0), (-1, -1), 8),
    ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
    ("ROWBACKGROUNDS", (1, 1), (-1, -1), [COLORS["white"], COLORS["grey"]]),
]
tableOrigin = tableStyle[:]



def build_multiindex(data:DataFrame, level, table_data:list, subtotal_rows=[], total_rows=[], section_rows=[]):
    red_print(data.index, text_colors["GREEN"])
    index = data.index.get_level_values(0)
    for item in index.unique():
        select_data = data[index == item]
        select_data.index = select_data.index.droplevel()
        if(item != "Total"):
            table_data.append([item])
            if level >= len(section_rows):
                section_rows.append([len(table_data) - 1])
            else:
                section_rows[level].append(len(table_data) - 1)
        if select_data.index.nlevels == 1:
            for _, row in select_data.iterrows():
                table_data.append([row.name, *row.tolist()])
                if str(row.name).startswith("Total"):
                    subtotal_rows.append(len(table_data) - 1)
                elif str(row.name).startswith("TOTAL"):
                    total_rows.append(len(table_data) - 1)
        else:
            build_multiindex(select_data, level+1, table_data, subtotal_rows, total_rows)
    color_code = (24, 51, 51)
    print(section_rows)
    for level in section_rows:
        print(level)
        color_code = offset_color(color_code, 20)
        color = "#%02x%02x%02x" % color_code
        for r in level:
            red_print(r, text_colors["BLUE"])
            tableStyle.append(("FONTNAME",   (0, r), (-1, r), "Helvetica-Bold"))
            tableStyle.append(("BACKGROUND", (0, r), (-1, r), color))
            tableStyle.append(("TEXTCOLOR",  (0, r), (-1, r), COLORS["fgc"]))

    # red_print(table_data, text_colors["MAGENTA"])
    return table_data, subtotal_rows, total_rows, tableStyle
    


    

def build_table(dataframe: DataFrame):
    """
    Creates a table with formatting from a Pandas DataFrame object. Rows that start with the keyword "Total" will be emphasized.

    :param dataframe: A DataFrame containing data to be converted
    :returns: A Table containing all the data of the input DataFrame
    :rtype: Table
    """
    tableStyle = tableOrigin[:]
    tableData = []
    subtotalRows = []
    totalRows = []

    tableData.append(dataframe.columns.values.tolist())
    for i in range(len(tableData[0])):
        tableData[0][i] = tableData[0][i].title()

    if type(dataframe.index) == MultiIndex:
        tableData[0] = ["Account", *tableData[0]]
        tableData, subtotalRows, totalRows, tableStyle = build_multiindex(dataframe, 0, tableData)
    else:
        for _, row in dataframe.iterrows():
            tableData.append(row.tolist())
            if "category" in list(row.index):
                if str(row["category"]).startswith("Total"):
                    subtotalRows.append(len(tableData) - 1)
                if str(row["category"]).startswith("TOTAL"):
                    totalRows.append(len(tableData) - 1)

    # Set each subtotal row apart: bold, with the header palette inverted.
    for r in subtotalRows:
        red_print(r, text_colors["GREEN"])
        tableStyle.append(("FONTNAME",   (0, r), (-1, r), "Helvetica-Bold"))
        tableStyle.append(("BACKGROUND", (0, r), (-1, r), COLORS["fgc"]))
        tableStyle.append(("TEXTCOLOR",  (0, r), (-1, r), COLORS["bgc"]))
    for r in totalRows:
        red_print(r, text_colors["RED"])
        tableStyle.append(("FONTNAME",   (0, r), (-1, r), "Helvetica-Bold"))
        tableStyle.append(("BACKGROUND", (0, r), (-1, r), COLORS["bgc"]))
        tableStyle.append(("TEXTCOLOR",  (0, r), (-1, r), COLORS["fgc"]))
    frameWidth = PAGE_WIDTH - (8 * margins[0])
    numCol = len(tableData[0])
    if numCol <= 3:
        table = Table(tableData, colWidths= frameWidth/numCol,style=tableStyle, spaceAfter=12)
    else:
        table = Table(tableData,style=tableStyle, spaceAfter=12)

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
        # If the item is a string, then make it a Paragraph
        if type(item) == str:
            if "<p>" in item:   # Check for multi paragraph string
                for paragraph in item.split("</p>"):
                    # Remove only the literal <p> opener. NOT str.strip("<p>") —
                    # that strips any of the chars '<','p','>' from the ends and
                    # would eat into a leading <b>/<i> tag (turning "<p><b>" into
                    # "b>" and breaking ReportLab's tag matching).
                    entry = paragraph.replace("<p>", "").strip()
                    if entry:   # skip the empty piece after the final </p>
                        story += [Paragraph(entry, styleMap[layer])]
            else:
                story += [Paragraph(item, styleMap[layer])]

        # If the item is a DataFrame, then build a table out of it
        if type(item) == DataFrame:
            table = build_table(item)
            story += [table]

        # If the item is a list then enter it as a parameter with +1 layer
        if type(item) == list:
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


def buildPDF(story, path):

    doc = SimpleDocTemplate(path, pagesize=A4, topMargin=30)
    doc.topMargin, doc.bottomMargin = margins[0], margins[0]
    doc.rightMargin, doc.leftMargin  = margins[1], margins[1]

    story = buildStory(story, [])
    doc.build(story, onFirstPage=draw_first_page)