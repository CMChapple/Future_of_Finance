#!/usr/bin/env python

"""
@author: Christopher Chapple
@credits: Christopher Chapple, Serhii Tymoshenko
@version 0.26.7.3
@maintainer: Christopher Chapple
@email: christopher@cloudoingood.com
@status Development

The Future of Finance — GUI.

Entry point for the report-automation tool. Presents a script picker and
launches the matching workflow (e.g. the NetSuite Health Check).
"""

import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk, ImageDraw
from Reports.HealthCheck import main as health_check
from API_Clients.NetSuiteClient import query
from Styles import COLORS, BASE_FONT
from Alias import settings
import QueryHandler as q 

# Directory holding this script, used to build reliable paths to assets.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


PAD = 20    # Padding from the window edge for border-aligned objects
GAP = 10    # Gap between border-aligned objects

CORNER_RADIUS = 12   # Edge radius for rounded buttons
CARD_RADIUS = 24     # Edge radius for the inner border "card"




def make_round_rect_image(width:int, height:int, radius:int, color:str, ss=4):
    """Return an anti-aliased rounded-rectangle as an ImageTk.PhotoImage.

    The Tk canvas can't anti-alias, so the shape is drawn at `ss`× size with
    Pillow and downscaled with LANCZOS, which smooths the curved edges.

    :param width: The width of the drawn rectangle
    :type width: int

    :param height: The height of the drawn rectangle
    :type height: int

    :param radius: The radius or roundness of the rectangle edge
    :type radius: int

    :param color: The hexadecimal code for the fill color
    :type color: str

    :param ss: The super-sampling factor, decides how smooth an image is while shrinking in exchange for higher render costs.
    :type ss: int

    :returns: A canvas object that is a rectangle with rounded edges
    :rtype: PhotoImage
    """

    img = Image.new("RGBA", (width * ss, height * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([0, 0, width * ss - 1, height * ss - 1],
                           radius=radius * ss, fill=color)
    img = img.resize((width, height), Image.LANCZOS)
    return ImageTk.PhotoImage(img)


def load_logo(filename, targetHeight):
    """Load images/<filename>, scaled to `target_height` with its aspect kept.

    @param: filename The path of the target image
    @param: targetHeight The size in which the image is shrunk
    """
    img = Image.open(os.path.join(SCRIPT_DIR, "images", filename))
    # Convert palette/other modes to RGBA so LANCZOS can interpolate real
    # color channels — otherwise it falls back to pixelated nearest-neighbor.
    img = img.convert("RGBA")
    scale = targetHeight / img.height
    new_size = (round(img.width * scale), targetHeight)
    img = img.resize(new_size, Image.LANCZOS)
    return ImageTk.PhotoImage(img)


def add_logo(parent, img):
    """Create a Label holding `img`, keeping a reference so Tk can't GC it.
    
    @param: parent The window containing the added logo
    @param: img The logo to be added
    """
    label = tk.Label(parent, image=img, bg=COLORS["bgc"])
    label.image = img

    return label


def make_button(parent, width, height, radius, text, command, font_size=12):
    """Build a rounded, anti-aliased canvas button with hover feedback.

    Returns the Canvas so the caller positions it with pack()/place().
    `command` is called with no arguments when the button is clicked.
    """
    canvas = tk.Canvas(parent, width=width, height=height,
                       bg=COLORS["bgc"], highlightthickness=0)

    # Pre-render the normal and hover backgrounds so hovering only swaps images.
    img_normal = make_round_rect_image(width, height, radius, COLORS["fgc"])
    img_hover = make_round_rect_image(width, height, radius, COLORS["fgcb"])
    canvas.img_normal = img_normal   # keep references so they aren't GC'd
    canvas.img_hover = img_hover

    bg_item = canvas.create_image(0, 0, anchor="nw", image=img_normal)
    canvas.create_text(width // 2, height // 2, text=text,
                       fill="white", font=(BASE_FONT, font_size, "bold"))

    # "all" is a built-in tag matching every canvas item, so one bind each
    # covers both the background image and the text label.
    canvas.tag_bind("all", "<Button-1>", 
                    lambda e: command())
    canvas.tag_bind("all", "<Enter>", 
                    lambda e: canvas.itemconfig(bg_item, image=img_hover))
    canvas.tag_bind("all", "<Leave>",
                    lambda e: canvas.itemconfig(bg_item, image=img_normal))
    return canvas


def popup(message, title="Notice"):
    """Show a simple modal message dialog. Callable from any window/pane."""
    messagebox.showinfo(title, message)


def make_placeholder_entry(parent, placeholder, width, textvariable=None, is_placeholder=True):
    """A themed Entry that shows greyed placeholder text until focused/filled.

    tk.Entry has no native placeholder, so we manage it: the placeholder is
    drawn in the dim fg color and cleared on focus; if left empty, it returns.
    """
    entry = tk.Entry(parent, textvariable=textvariable, width=width,
                     bg=COLORS["bgc"], fg=COLORS["fgc"],
                     insertbackground=COLORS["fgc"], justify="center")
    entry.showing_placeholder = is_placeholder

    def show_placeholder():
        entry.delete(0, "end")
        entry.insert(0, placeholder)
        entry.config(fg=COLORS["fgcd"])
        entry.showing_placeholder = True

    def on_focus_in(event):
        if entry.showing_placeholder:
            entry.delete(0, "end")
            entry.config(fg=COLORS["fgc"])
            entry.showing_placeholder = False

    def on_focus_out(event):
        if not entry.get():
            show_placeholder()

    entry.bind("<FocusIn>", on_focus_in)
    entry.bind("<FocusOut>", on_focus_out)
    show_placeholder()
    return entry


def health_check_window():

    WIN_W, WIN_H = 450, 600   # Main window dimensions
    BORDER_PAD = 10           # Inset of the inner "card" from the window edge

    """Open the data-collection window for the NetSuite Health Check script."""
    window = tk.Tk()
    window.title("Health Check")
    window.geometry(f"{WIN_W}x{WIN_H}")
    window.resizable(False, False)
    window.configure(bg=COLORS["bgc"])

    # ttk widgets ignore bg/fg; they are themed through a Style object. The
    # "clam" theme honors these color options (the default macOS theme ignores most).
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Finance.TCombobox",
                    fieldbackground=COLORS["bgc"],   # the text field area
                    background=COLORS["fgcd"],       # the arrow button area
                    foreground=COLORS["fgc"],        # the text color
                    arrowcolor=COLORS["bgc"],
                    bordercolor=COLORS["fgc"],
                    lightcolor=COLORS["bgc"],
                    darkcolor=COLORS["bgc"])
    style.map("Finance.TCombobox",
              fieldbackground=[("readonly", COLORS["bgc"])],
              foreground=[("readonly", COLORS["fgc"])],
              selectbackground=[("readonly", COLORS["bgc"])],
              selectforeground=[("readonly", COLORS["fgc"])])
    
    ############################ BORDER FRAME ############################
    # A rounded "card" in the normal bg color, inset from the darker window bg.
    # Drawn first and lowered so every other widget sits on top of it.
    card_w, card_h = WIN_W - 2 * BORDER_PAD, WIN_H - 2 * BORDER_PAD
    border_canvas = tk.Canvas(window, bg=COLORS["bgd"], highlightthickness=0)
    border_canvas.place(x=0, y=0, relwidth=1, relheight=1)
    card_img = make_round_rect_image(card_w, card_h, CARD_RADIUS, COLORS["bgc"])
    border_canvas.img = card_img  # keep a reference so it isn't garbage-collected
    border_canvas.create_image(BORDER_PAD, BORDER_PAD, anchor="nw", image=card_img)

    tk.Misc.lower(border_canvas)
    
    ############################ WINDOW TITLE ############################
    title_label = tk.Label(window,
                           text="Financial Health Check",
                           bg=COLORS["bgc"],
                           fg=COLORS["fgc"],
                           font=(BASE_FONT, 36, "bold"))
    title_label.pack(pady=(30, 20))

    ############################ INPUT FORM ############################
    # All inputs live in one 2-column grid: column 0 = labels, column 1 = field.
    # Multi-dropdown rows (the two dates) put their dropdowns in a sub-frame so
    # they occupy that single field column without disturbing column widths.
    form = tk.Frame(window, bg=COLORS["bgc"])
    form.pack(pady=10)

    def grid_label(text, row):
        """Place a themed, left-aligned label in column 0 of the given row."""
        label = tk.Label(form, text=text, anchor="w", bg=COLORS["bgc"],
                         fg=COLORS["fgc"], font=(BASE_FONT, 12))
        label.grid(row=row, column=0, sticky="w", padx=(0, GAP), pady=GAP // 2)
        return label

    def date_field(row, day_var, month_var, year_var, day_value="DD", month_value="MM", year_value="YYYY"):
        """Build day/month/year entry boxes inside column 1 of the row."""
        frame = tk.Frame(form, bg=COLORS["bgc"])
        frame.grid(row=row, column=1, sticky="w", pady=GAP // 2)
        day_e = make_placeholder_entry(frame, day_value, 5, day_var, is_placeholder=day_value=="DD")
        day_e.pack(side="left", padx=(0, GAP))
        month_e = make_placeholder_entry(frame, month_value, 5, month_var, is_placeholder=month_value=="MM")
        month_e.pack(side="left", padx=(0, GAP))
        year_e = make_placeholder_entry(frame, year_value, 6, year_var, is_placeholder=year_value=="YYYY")
        year_e.pack(side="left")
        return day_e, month_e, year_e

    # --- Row 0: As of date ---
    day_var = tk.StringVar()
    month_var = tk.StringVar()
    year_var = tk.StringVar()
    grid_label("As of:", 0)
    day_dropdown, month_dropdown, year_dropdown = date_field(0, day_var, month_var, year_var)

    #################### Row 1: Fiscal year start ####################
    fy_day_var, fy_month_var, fy_year_var = tk.StringVar(), tk.StringVar(), tk.StringVar()

    default_fy = settings["fiscal_year"].split("/")

    grid_label("Fiscal year start:", 1)
    
    fy_day_dropdown, fy_month_dropdown, fy_year_dropdown = date_field(
        1, fy_day_var, fy_month_var, fy_year_var, *default_fy)
    
    fy_day_dropdown.get

    ####### Row 2: Subsidiaries (multi-select, up to four) #######
    subsidiaries = ["Consolidated"]
    subsidiaries += [row["name"] for row in query("SELECT name FROM subsidiary s")]

    MAX_SUBSIDIARIES = 4
    grid_label("Subsidiaries:", 2)
    subsidiary_field = tk.Frame(form, bg=COLORS["bgc"])
    subsidiary_field.grid(row=2, column=1, sticky="w", pady=GAP // 2)

    sub_scroll = tk.Scrollbar(subsidiary_field)
    sub_scroll.pack(side="right", fill="y")
    # "extended" allows Cmd/Ctrl- and Shift-click multi-select. exportselection
    # is off so the highlight persists when focus moves to other widgets.
    subsidiary_listbox = tk.Listbox(subsidiary_field, selectmode="extended",
                                    exportselection=False, height=5, width=24,
                                    bg=COLORS["bgc"], fg=COLORS["fgc"],
                                    selectbackground=COLORS["fgc"],
                                    selectforeground=COLORS["bgc"],
                                    highlightthickness=1,
                                    highlightbackground=COLORS["fgcd"],
                                    font=(BASE_FONT, 11),
                                    yscrollcommand=sub_scroll.set)
    for name in subsidiaries:
        subsidiary_listbox.insert("end", name)
    subsidiary_listbox.pack(side="left")
    sub_scroll.config(command=subsidiary_listbox.yview)

    # Enforce the cap: if a new pick exceeds MAX_SUBSIDIARIES, revert to the
    # last valid selection and beep instead of accepting the extra one.
    subsidiary_listbox.valid_selection = ()

    def limit_subsidiary_selection(event):
        selection = subsidiary_listbox.curselection()
        if len(selection) > MAX_SUBSIDIARIES:
            subsidiary_listbox.selection_clear(0, "end")
            for index in subsidiary_listbox.valid_selection:
                subsidiary_listbox.selection_set(index)
            window.bell()
        else:
            subsidiary_listbox.valid_selection = selection

    subsidiary_listbox.bind("<<ListboxSelect>>", limit_subsidiary_selection)

    def selected_subsidiaries():
        """Return the list of currently-selected subsidiary names."""
        return [subsidiary_listbox.get(i) for i in subsidiary_listbox.curselection()]

    ####### Row 3: Directory (chosen via the native folder picker) #######
    dir_var = tk.StringVar(value=settings["default_directory"])
    dir_display_var = tk.StringVar(value=settings["default_directory"])
    grid_label("Directory:", 3)
    dir_field = tk.Frame(form, bg=COLORS["bgc"])
    dir_field.grid(row=3, column=1, sticky="w", pady=GAP // 2)

    def ellipsize_path(path, max_chars=40):
        """Trim a long path to its tail, prefixed with an ellipsis (keeps the
        end, where the chosen folder is most recognizable)."""
        if len(path) <= max_chars:
            return path
        return "…" + path[-(max_chars - 1):]

    def update_dir_display(*_):
        path = dir_var.get()
        dir_display_var.set(ellipsize_path(path) if path else "No folder selected")

    dir_var.trace_add("write", update_dir_display)  # keep the label in sync

    def choose_directory():
        # askdirectory returns "" if the user cancels — keep the prior value then.
        path = filedialog.askdirectory()
        if path:
            dir_var.set(path)

    browse_button = make_button(dir_field, 90, 28, CORNER_RADIUS // 2,
                                "Browse", choose_directory, font_size=9)
    browse_button.pack(side="left", padx=(0, GAP))

    dir_display = tk.Label(dir_field, textvariable=dir_display_var, bg=COLORS["bgc"],
                           fg=COLORS["fgc"], font=(BASE_FONT, 10), anchor="w")
    dir_display.pack(side="left")

    # Shared currency options for both the native and report currency pickers.
    currencies = ["USD ($)", "EUR (\u20AC)", "GBP (\u00A3)", "JPY (\u00A5)", "BGN (\u043B\u0432)", "CYP (\u00A3)", "CZK (K\u010D)", "DKK (kr)", "HUF (Ft)", "PLN (z\u0142)", "RON (lei)", "SEK (kr)", "CHF (Fr)", "ISK (kr)", "NOK (kr)",  "TRY (\u20BA)", "AUD ($)", "BRL (R$)", "CAD ($)", "CNY (\u00A5)", "HKD ($)", "IDR (Rp)", "ILS (\u20AA)", "INR (\u20B9)", "KRW (\u20A9)", "MXN ($)", "MYR (RM)", "NZD ($)", "PHP (\u20B1)", "SGD ($)", "THB (\u0E3F)", "ZAR (R)"]

    # --- Row 4: Native currency ---
    native_currency_var = tk.StringVar()
    grid_label("Native Currency:", 4)
    native_currency_field = tk.Frame(form, bg=COLORS["bgc"])
    native_currency_field.grid(row=4, column=1, sticky="w", pady=GAP // 2)
    native_currency_dropdown = ttk.Combobox(native_currency_field,
                                            textvariable=native_currency_var,
                                            values=currencies, state="readonly",
                                            style="Finance.TCombobox", width=12)
    native_currency_dropdown.set("Select")
    native_currency_dropdown.pack(side="left", padx=(0, GAP))

    # --- Row 5: Report currency ---
    currency_var = tk.StringVar()
    grid_label("Currency:", 5)
    currency_field = tk.Frame(form, bg=COLORS["bgc"])
    currency_field.grid(row=5, column=1, sticky="w", pady=GAP // 2)
    currency_dropdown = ttk.Combobox(currency_field, textvariable=currency_var,
                                     values=currencies, state="readonly",
                                     style="Finance.TCombobox", width=12)
    currency_dropdown.set("Select")
    currency_dropdown.pack(side="left", padx=(0, GAP))

    # --- Row 6: currency mode  ---
    currency_mode_var = tk.StringVar(value="cosmetic")
    currency_mode_field = tk.Frame(form, bg=COLORS["bgc"])
    currency_mode_field.grid(row=6, column=1, sticky="w", pady=GAP // 2)
    grid_label("Exchange:", 6)

    for text, value in (("Ignore", "cosmetic"),
                        ("Calculate", "exchange")):
        tk.Radiobutton(currency_mode_field, text=text, value=value,
                       variable=currency_mode_var,
                       bg=COLORS["bgc"], fg=COLORS["fgc"],
                       selectcolor=COLORS["bgc"],
                       activebackground=COLORS["bgc"],
                       activeforeground=COLORS["fgc"],
                       font=(BASE_FONT, 12)).pack(side="left", padx=(0, GAP))

    # --- Row 7: output options ---
    save_data_var = tk.BooleanVar()
    ai_insights_var = tk.BooleanVar()
    output_options_field = tk.Frame(form, bg=COLORS["bgc"])
    output_options_field.grid(row=7, column=1, sticky="w", pady=GAP // 2)

    for text, variable in (("Save Data to .xlsx", save_data_var),
                           ("AI Insights", ai_insights_var)):
        tk.Checkbutton(output_options_field, text=text, variable=variable,
                       bg=COLORS["bgc"], fg=COLORS["fgc"],
                       selectcolor=COLORS["bgc"],
                       activebackground=COLORS["bgc"],
                       activeforeground=COLORS["fgc"],
                       font=(BASE_FONT, 12)).pack(side="left", padx=(0, GAP))

    ############################ ENTER BUTTON ############################
    # Days per month; February is 29
    DAYS_IN_MONTH = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

    def validate_date(day, month, year, label):
        """Return an error string if the d/m/y is non-numeric or not a real
        date, else None. Future dates are allowed (SuiteQL returns 0s)."""
        if not (day.isdigit() and month.isdigit() and year.isdigit()):
            return f"The {label} date must contain numbers only."
        d, m = int(day), int(month)
        if not 1 <= m <= 12:
            return f"The {label} month must be between 1 and 12."
        if not 1 <= d <= DAYS_IN_MONTH[m - 1]:
            return f"The {label} date {d}/{m} is not a real date."
        return None

    def validate_inputs():
        """Return an error message for the first problem found, else None."""
        asof = (day_dropdown.get(), month_dropdown.get(), year_dropdown.get())
        fiscal_year = (fy_day_dropdown.get(), fy_month_dropdown.get(), fy_year_dropdown.get())

        # 1. Nothing left blank or still showing a placeholder.
        placeholders = {"DD", "MM", "YYYY"}
        if any(not v.strip() or v in placeholders for v in asof + fiscal_year):
            return "Please fill in all date fields."
        if currency_dropdown.get() == "Select":
            return "Please select a currency."
        if not selected_subsidiaries():
            return "Please select at least one subsidiary."
        if not dir_var.get():
            return "Please choose an output directory."

        # 2. Both dates must be real calendar dates.
        message = validate_date(*asof, "as of")
        if message:
            return message
        message = validate_date(*fiscal_year, "fiscal year start")
        if message:
            return message

        # 3. Fiscal year start must be on or before the as-of date.
        # Compare as (year, month, day) tuples for chronological ordering.
        asof_key = (int(asof[2]), int(asof[1]), int(asof[0]))
        fy_key = (int(fiscal_year[2]), int(fiscal_year[1]), int(fiscal_year[0]))
        if fy_key > asof_key:
            return "The fiscal year start must be on or before the as-of date."

        return None

    def run_health_check():
        """Validate inputs, run the Health Check, confirm, then return to main."""
        error = validate_inputs()
        if error:
            popup(error, title="Invalid Input")
            return

        # "exchange" (Calculate) -> True, "cosmetic" (Ignore) -> False
        convert = currency_mode_var.get() == "exchange"
        health_check(
            [day_dropdown.get(), month_dropdown.get(), year_dropdown.get()],
            currency_dropdown.get(),
            [fy_day_dropdown.get(), fy_month_dropdown.get(), fy_year_dropdown.get()],
            dir_var.get()+"/",
            selected_subsidiaries(),
            native_currency=native_currency_dropdown.get(),
            convert=convert,
            toggle_ai=ai_insights_var.get(),
            save_data=save_data_var.get()
        )
        # Popup is shown while the window still exists (it acts as the parent),
        # then we tear down this window and reopen the main screen.
        popup("The Health Check report has finished.", title="Health Check Complete")
        window.destroy()
        main()

    healthCheckButton = make_button(window, 160, 48, CORNER_RADIUS,
                                    "Enter", run_health_check)
    healthCheckButton.pack(pady=20)

    window.mainloop()


def options_pane():
    """Open the settings window: tab buttons on the left select a setup file,
    which is shown in (and saved from) an editable text box on the right."""

    WIN_W, WIN_H = 600, 400   # Window dimensions
    BORDER_PAD = 10           # Inset of the inner "card" from the window edge
    SETUP_DIR = os.path.join(SCRIPT_DIR, "..", "setup")

    # Tab name -> settings file it edits. Add future tabs here.
    TABS = {"General": "generalSettings.txt",
            "API": "apiSettings.txt",
            "Alias": "alias.txt"}

    window = tk.Tk()
    window.title("Settings")
    window.geometry(f"{WIN_W}x{WIN_H}")
    window.resizable(False, False)
    window.configure(bg=COLORS["bgd"])

    ############################ BORDER FRAME ############################
    card_w, card_h = WIN_W - 2 * BORDER_PAD, WIN_H - 2 * BORDER_PAD
    border_canvas = tk.Canvas(window, bg=COLORS["bgd"], highlightthickness=0)
    border_canvas.place(x=0, y=0, relwidth=1, relheight=1)
    card_img = make_round_rect_image(card_w, card_h, CARD_RADIUS, COLORS["bgc"])
    border_canvas.img = card_img  # keep a reference so it isn't garbage-collected
    border_canvas.create_image(BORDER_PAD, BORDER_PAD, anchor="nw", image=card_img)
    tk.Misc.lower(border_canvas)

    ############################# TAB COLUMN #############################
    # Tab buttons stack from the top; the column is tall enough that two or
    # more future tabs can be appended without any layout changes.
    tab_column = tk.Frame(window, bg=COLORS["bgc"])
    tab_column.place(x=PAD + BORDER_PAD, y=PAD + BORDER_PAD)

    ############################## EDITOR ##############################
    editor_frame = tk.Frame(window, bg=COLORS["bgc"])
    editor_frame.place(x=140 + PAD, y=PAD + BORDER_PAD,
                       width=WIN_W - (140 + 2 * PAD + BORDER_PAD),
                       height=WIN_H - (2 * PAD + 2 * BORDER_PAD + 48))

    scrollbar = tk.Scrollbar(editor_frame)
    scrollbar.pack(side="right", fill="y")

    text_box = tk.Text(editor_frame, wrap="none",
                       bg=COLORS["bgc"], fg=COLORS["fgc"],
                       insertbackground=COLORS["fgc"],
                       highlightthickness=1,
                       highlightbackground=COLORS["fgcd"],
                       font=("Menlo", 11),   # monospace suits config files
                       yscrollcommand=scrollbar.set)
    text_box.pack(side="left", fill="both", expand=True)
    scrollbar.config(command=text_box.yview)

    # Tracks which settings file the text box is currently showing.
    current_file = tk.StringVar(value=TABS["General"])

    def load_tab(filename):
        """Show `filename` from the setup folder in the text box."""
        current_file.set(filename)
        text_box.delete("1.0", "end")
        try:
            with open(os.path.join(SETUP_DIR, filename), encoding="utf-8") as f:
                text_box.insert("1.0", f.read())
        except FileNotFoundError:
            popup(f"Could not find {filename} in the setup folder.",
                  title="File Not Found")

    def save_current():
        """Write the text box contents back to the file being displayed."""
        # Text widgets append a trailing newline; "end-1c" trims it.
        content = text_box.get("1.0", "end-1c")
        with open(os.path.join(SETUP_DIR, current_file.get()), "w",
                  encoding="utf-8") as f:
            f.write(content)
        popup(f"Saved {current_file.get()}.", title="Settings Saved")

    # Rounded buttons stand in as tabs for now.
    for name, filename in TABS.items():
        make_button(tab_column, 110, 36, CORNER_RADIUS, name,
                    lambda f=filename: load_tab(f),
                    font_size=10).pack(pady=(0, GAP))

    ############################ SAVE BUTTON ############################
    save_button = make_button(window, 110, 36, CORNER_RADIUS,
                              "Save", save_current, font_size=10)
    save_button.place(relx=1.0, rely=1.0,
                      x=-(PAD + BORDER_PAD), y=-(PAD + BORDER_PAD),
                      anchor="se")

    load_tab(TABS["General"])  # open on the General tab
    window.mainloop()


def main():

    WIN_W, WIN_H = 500, 300   # Main window dimensions
    BORDER_PAD = 10           # Inset of the inner "card" from the window edge

    # Root window: a darker bg shows through as the border frame around the card.
    window = tk.Tk()
    window.title("Future of Finance")
    window.geometry(f"{WIN_W}x{WIN_H}")
    window.resizable(False, False)
    window.configure(bg=COLORS["bgd"])

    # ttk widgets ignore bg/fg; they are themed through a Style object. The
    # "clam" theme honors these color options (the default macOS theme ignores most).
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Finance.TCombobox",
                    fieldbackground=COLORS["bgc"],   # the text field area
                    background=COLORS["fgcd"],       # the arrow button area
                    foreground=COLORS["fgc"],        # the text color
                    arrowcolor=COLORS["fgc"],
                    bordercolor=COLORS["fgc"],
                    lightcolor=COLORS["bgc"],
                    darkcolor=COLORS["bgc"])
    # The "readonly" state overrides field/foreground colors, so re-map them too.
    style.map("Finance.TCombobox",
              fieldbackground=[("readonly", COLORS["bgc"])],
              foreground=[("readonly", COLORS["fgc"])],
              selectbackground=[("readonly", COLORS["bgc"])],
              selectforeground=[("readonly", COLORS["fgc"])])

    ############################ BORDER FRAME ############################
    # A rounded "card" in the normal bg color, inset from the darker window bg.
    # Drawn first and lowered so every other widget sits on top of it.
    card_w, card_h = WIN_W - 2 * BORDER_PAD, WIN_H - 2 * BORDER_PAD
    border_canvas = tk.Canvas(window, bg=COLORS["bgd"], highlightthickness=0)
    border_canvas.place(x=0, y=0, relwidth=1, relheight=1)
    card_img = make_round_rect_image(card_w, card_h, CARD_RADIUS, COLORS["bgc"])
    border_canvas.img = card_img  # keep a reference so it isn't garbage-collected
    border_canvas.create_image(BORDER_PAD, BORDER_PAD, anchor="nw", image=card_img)

    tk.Misc.lower(border_canvas)

    ############################ WINDOW TITLE ############################
    title_label = tk.Label(window,
                           text="The Future of Finance",
                           bg=COLORS["bgc"],
                           fg=COLORS["fgc"],
                           font=(BASE_FONT, 36, "bold"))
    title_label.pack(pady=(60, 30))

    ############################## DROPDOWN ##############################
    # Dropdown selecting which script to run.
    script_var = tk.StringVar()
    dropdown = ttk.Combobox(window,
                            textvariable=script_var,
                            state="readonly",
                            style="Finance.TCombobox",
                            width=40)
    dropdown["values"] = ["Health Check",
                          "Trial Balance",
                          "Cash Flow",
                          "Option 4",
                          "Option 5"]
    dropdown.set("Select a Script")  # prompt text shown until a choice is made
    dropdown.pack(pady=(0, 10))

    ########################### CONTINUE BUTTON ###########################
    def run_selected():
        """Launch the workflow matching the dropdown selection."""
        # Compare by index so renaming a menu entry won't break the dispatch.
        selected = script_var.get()
        options = dropdown["values"]

        if selected == options[0]:        # Health Check
            window.destroy()
            health_check_window()
        # Options 2–5 are not yet implemented.

    btn_w, btn_h = 160, 48
    create_button = make_button(window, btn_w, btn_h, CORNER_RADIUS,
                                "Create Report", run_selected)
    create_button.pack(pady=30)

    ############################ COMPANY LOGOS ############################
    # Logos anchored along the bottom edge; "Powered By" sits above them.
    logo_height = 32
    claude_img = load_logo("ClaudeLogo.png", logo_height)
    oracle_img = load_logo("OracleLogo.png", logo_height)
    cdg_img = load_logo("CDGLogo.png", logo_height)

    # CDG logo in the bottom-left corner.
    add_logo(window, cdg_img).place(relx=0.0, rely=1.0, x=PAD, y=-PAD, anchor="sw")

    # Oracle logo flush in the bottom-right corner.
    add_logo(window, oracle_img).place(relx=1.0, rely=1.0, x=-PAD, y=-PAD, anchor="se")

    # Claude logo just to the left of the Oracle logo.
    add_logo(window, claude_img).place(relx=1.0, rely=1.0,
                                       x=-(PAD + oracle_img.width() + GAP), y=-PAD,
                                       anchor="se")

    # "Powered By" label centered above the bottom-right logos.
    powered_by_label = tk.Label(window,
                                text="Powered By",
                                bg=COLORS["bgc"],
                                fg=COLORS["fgc"],
                                font=(BASE_FONT, 10))
    powered_by_label.place(relx=1.0, rely=1.0,
                           x=-(PAD + claude_img.width() // 2),
                           y=-(2 * GAP + PAD + claude_img.height()),
                           anchor="e")

    ########################### SETTINGS BUTTON ###########################    
    set_w, set_h = btn_w // 2, btn_h // 2
    def open_settings():
        window.destroy()
        options_pane()

    settings_button = make_button(window, set_w, set_h, CORNER_RADIUS // 2,
                                  "Settings", open_settings, font_size=8)
    settings_button.place(relx=1, rely=0.0, x=-PAD, y=PAD, anchor="ne")

    window.mainloop()



main()