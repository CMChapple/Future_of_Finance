#!/usr/bin/env python

"""
@author: Christopher Chapple
@credits: Christopher Chapple, Serhii Tymoshenko
@version 0.26.6.18
@maintainer: Christopher Chapple
@email: christopher@cloudoingood.com
@status Development

The Future of Finance — GUI.

Entry point for the report-automation tool. Presents a script picker and
launches the matching workflow (e.g. the NetSuite Health Check).
"""

import os
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk, ImageDraw

# Directory holding this script, used to build reliable paths to assets.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


# Central color palette so the whole UI can be re-themed from one place.
COLOR_OFFSET = 20
COLORS = {
    "bgc":  "#%02x%02x%02x" % (24, 51, 51),     # Default background
    "bgd":  "#%02x%02x%02x" % (14, 31, 31),     # Darker bg, used as the border frame
    "fgc":  "#%02x%02x%02x" % (149, 203, 180),  # Default foreground / accent
    "fgcb": "#%02x%02x%02x" % (149 + COLOR_OFFSET, 203 + COLOR_OFFSET, 180 + COLOR_OFFSET),  # Brighter (hover)
    "fgcd": "#%02x%02x%02x" % (149 - COLOR_OFFSET, 203 - COLOR_OFFSET, 180 - COLOR_OFFSET),  # Darker
    "white": "#ffffff",
    "grey": "#e2e2e2",
}

BASE_FONT = "Proxima Nova"   # Default font family used throughout the UI

PAD = 20    # Padding from the window edge for border-aligned objects
GAP = 10    # Gap between border-aligned objects

CORNER_RADIUS = 12   # Edge radius for rounded buttons
CARD_RADIUS = 24     # Edge radius for the inner border "card"

WIN_W, WIN_H = 500, 300   # Main window dimensions
BORDER_PAD = 10           # Inset of the inner "card" from the window edge


def make_round_rect_image(width, height, radius, color, ss=4):
    """Return an anti-aliased rounded-rectangle as an ImageTk.PhotoImage.

    The Tk canvas can't anti-alias, so the shape is drawn at `ss`× size with
    Pillow and downscaled with LANCZOS, which smooths the curved edges.

    @param: width The width of the drawn rectangle
    @param: height The height of the drawn rectangle
    @param: radius The radius or roundedness of the rectangle edge
    @param: color The hexidecimal code for the fill color
    @param: ss The supersampling factor, decides how smooth an image is while shrinking in exchange for higher render costs.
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


def health_check_window():
    """Open the data-collection window for the NetSuite Health Check script."""
    window = tk.Tk()
    window.title("Health Check")
    window.geometry("600x400")
    window.configure(bg=COLORS["bgc"])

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


    window.mainloop()


# Credential form layout, grouped by service. Each field is
# (store_field, label, is_secret); store_field matches API_KeyStore's field
# names so the form maps straight onto get_credential/set_credential. Secret
# fields render masked. The account id is not masked — it doubles as the OAuth
# realm and is harmless to show.
SETTINGS_FORM = [
    ("anthropic", "Anthropic", [
        ("api_key", "API Key", True),
    ]),
    ("netsuite", "NetSuite (OAuth 1.0a)", [
        ("account_id",      "Account ID",      False),
        ("consumer_key",    "Consumer Key",    True),
        ("consumer_secret", "Consumer Secret", True),
        ("token_id",        "Token ID",        True),
        ("token_secret",    "Token Secret",    True),
    ]),
]


def options_pane():
    """Open the settings window for entering service credentials.

    Renders a labeled form per service (see SETTINGS_FORM), pre-filled with any
    stored values, and writes changes back through API_KeyStore. A service whose
    fields are all left blank is skipped, so saving one service never clears
    another.
    """
    window = tk.Tk()
    window.title("Settings")
    window.geometry("520x600")
    window.resizable(False, False)
    window.configure(bg=COLORS["bgc"])

    # ttk widgets ignore bg/fg; theme the Entry through a Style, matching the
    # combobox styling used elsewhere.
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Finance.TEntry",
                    fieldbackground=COLORS["bgc"],
                    foreground=COLORS["fgc"],
                    insertcolor=COLORS["fgc"],   # the text caret
                    bordercolor=COLORS["fgc"],
                    lightcolor=COLORS["bgc"],
                    darkcolor=COLORS["bgc"])

    title_label = tk.Label(window,
                           text="Settings",
                           bg=COLORS["bgc"],
                           fg=COLORS["fgc"],
                           font=(BASE_FONT, 24, "bold"))
    title_label.pack(pady=(PAD, GAP))

    # Build the form. entries[service][field] -> the StringVar holding its value.
    entries = {}
    for service, heading, fields in SETTINGS_FORM:
        stored = get_api_key(service) or {}
        entries[service] = {}

        section = tk.Label(window,
                           text=heading,
                           bg=COLORS["bgc"],
                           fg=COLORS["fgc"],
                           font=(BASE_FONT, 14, "bold"))
        section.pack(anchor="w", padx=PAD, pady=(GAP, 2))

        for field, label_text, is_secret in fields:
            row = tk.Frame(window, bg=COLORS["bgc"])
            row.pack(fill="x", padx=PAD, pady=2)

            tk.Label(row,
                     text=label_text,
                     bg=COLORS["bgc"],
                     fg=COLORS["fgc"],
                     width=16,
                     anchor="w",
                     font=(BASE_FONT, 11)).pack(side="left")

            var = tk.StringVar(value=stored.get(field, ""))
            entry = ttk.Entry(row,
                              textvariable=var,
                              style="Finance.TEntry",
                              show="•" if is_secret else "")
            entry.pack(side="left", fill="x", expand=True)
            entries[service][field] = var

    # Status line for save feedback.
    status_var = tk.StringVar(value="")
    status_label = tk.Label(window,
                            textvariable=status_var,
                            bg=COLORS["bgc"],
                            fg=COLORS["fgc"],
                            wraplength=WIN_W,
                            font=(BASE_FONT, 10))
    status_label.pack(pady=(GAP, 0))

    def save():
        """Persist each service whose form has any value; report the outcome."""
        saved, errors = [], []
        for service, heading, fields in SETTINGS_FORM:
            values = {f: entries[service][f].get().strip() for f, _, _ in fields}
            if not any(values.values()):
                continue  # Untouched section — leave whatever is stored as-is.
            try:
                API_KeyStore.set_credential(service, **values)
                saved.append(heading)
            except ValueError as exc:
                errors.append(str(exc))

        if errors:
            status_var.set(" ".join(errors))
        elif saved:
            status_var.set("Saved: " + ", ".join(saved) + ".")
        else:
            status_var.set("Nothing to save.")

    btn_w, btn_h = 160, 48
    save_button = make_button(window, btn_w, btn_h, CORNER_RADIUS,
                              "Save", save)
    save_button.pack(pady=30)

    window.mainloop()


def main():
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
                          "Option 2",
                          "Option 3",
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
    settings_button = make_button(window, set_w, set_h, CORNER_RADIUS // 2,
                                  "Settings", options_pane, font_size=8)
    settings_button.place(relx=1, rely=0.0, x=-PAD, y=PAD, anchor="ne")

    window.mainloop()


if __name__ == "__main__":
    main()