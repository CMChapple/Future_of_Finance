if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd
from openpyxl.styles import PatternFill, Font
from openpyxl import Workbook, load_workbook
from openpyxl.utils.dataframe import dataframe_to_rows
import openpyxl as xl
from Styles import COLORS
import QueryHandler as q



def write_df(df, sections:list=None, indent=0, sheet="sheet1", path="/Users/chris/Documents/Documents/Future_of_Finance/sample.xlsx", main_call=True):
    
    wb = Workbook()
    ws = wb.active
    ws.title = sheet

    rows = []

    df["amount"] = pd.to_numeric(df["amount"])

    name = path.split("/")[-1].replace(".xlsx", "")
    columns = df.columns.values.tolist()
    for cat in sections:
        columns.remove(cat)
    columns += sections
    alph = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I']

    ws["A1"] = f"{name} Data Sheet"
    fill = PatternFill(start_color=COLORS["bgc"][1:], end_color=COLORS["bgc"][1:], fill_type="solid")
    ws["A1"].fill = fill
    ws["A1"].font = Font(color="FFFFFF", bold=True, size=18)
    last_column = alph[len(columns)-1]
    ws.merge_cells(f"A1:{last_column}1")
    

    ws.append(columns)
    fill = PatternFill(start_color=COLORS["fgc"][1:], end_color=COLORS["fgc"][1:], fill_type="solid")
    for row in ws[f"A2:{last_column}2"]:
        for cell in row:
            cell.fill = fill
            cell.font = Font(color="FFFFFF", bold=True, size=14)

    
    

    # TODO make section headers and update line 
    if sections:
        selection = sections[0]
        for section in df[selection].unique():                                  # For each section
            section_df = df[df[selection] == section].drop(columns=selection)   # Get only the data from this section
            n = len(columns) - len(sections) - 1 + indent # #dashes = #columns - #sections - 1(for amount col) + indent
            rows.append([section_df["amount"].sum(), *(["-"] * n), section])
            if len(sections) > 1:                                               # If there are more sub-sections
                output = write_df(section_df,   # Then recursivley call the next sub-section
                            sections=sections[1:],
                            indent = indent + 1,
                            sheet = sheet,
                            path = path,
                            main_call=False)
                if output:
                    rows += output
            else:                                                               # Else (base case) write the section
                for row in dataframe_to_rows(section_df, index=False, header=False):
                    rows += [row]

    else:                                                                 # If there are no sections, write all data
        for row in dataframe_to_rows(section_df, index=False, header=False):
            rows += [row]
    
    if main_call:
        for row in rows:
            if type(row) == list:
                ws.append(row)

        wb.save(path)
    else:
        return rows
                
    

if __name__ == "main":
    df = pd.DataFrame(q.getCategories(categories=["Current Assets"], 
                            date="30/06/2026", 
                            subsidiary_id=[""], 
                            startDate="01/01/2026", 
                            group_by=None))

    df["amount"] = pd.to_numeric(df["amount"])
                        


    write_df(df = df,
            sections=["category", "accountsearchdisplayname"],
            indent="",
            sheet="Position Summary")