import os
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk, ImageDraw

# Directory holding this script, used to build reliable paths to assets.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# The Color Offset used when a button is hovered or clicked
COLOR_OFFSET = 20

# A dictionary of colors used in the GUI for easy replication
COLORS = {"bgc" : "#%02x%02x%02x" % (24, 51, 51),

            "bgd" : "#%02x%02x%02x" % (14, 31, 31),    # A darker bg, used as the border frame

            "fgc" : "#%02x%02x%02x" % (149, 203, 180),

            "fgcb" : "#%02x%02x%02x" % (149 + COLOR_OFFSET,
                                        203 + COLOR_OFFSET, 
                                        180 + COLOR_OFFSET),

            "fgcd" : "#%02x%02x%02x" % (149 - COLOR_OFFSET, 
                                        203 - COLOR_OFFSET, 
                                        180 - COLOR_OFFSET)}

BASE_FONT = "Proxima Nova"  # The default font used
PAD = 20 # Padding from edge of the window for broder aligned objects
GAP = 10 # Gap between border aligned objects

CORNER_RADIUS = 12 # Radius of edges for rounded buttons
CARD_RADIUS = 24 # Radius of edges for the inner border "card"

WIN_W, WIN_H = 500, 300 # Main window dimensions
BORDER_PAD = 10 # Inset of the inner "card" from the window edge


def health_check_window():
    window = tk.Tk()
    window.title("Health Check")
    window.geometry("600x400")
    window.configure(bg= COLORS["bgc"])

    # input fields and controls for Health Check will go here

    window.mainloop()

def options_pane():
    window = tk.Tk()
    window.title("Settings")
    window.geometry("500x200")
    window.resizable(False, False)


def main():                            

    # Create a window with var name "window"
    # Set window name title, size, and bg color
    window = tk.Tk()
    window.title("Future of Finance")
    window.geometry(f"{WIN_W}x{WIN_H}")
    window.resizable(False, False)
    window.configure(bg=COLORS["bgd"])

    # ttk widgets ignore bg/fg; they are themed through a Style object.
    # The "clam" theme honors these color options (the default macOS theme ignores most).
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Finance.TCombobox",
                    fieldbackground=COLORS["bgc"],   # the text field area
                    background=COLORS["fgcd"],        # the arrow button area
                    foreground=COLORS["fgc"],        # the text color
                    arrowcolor=COLORS["fgc"],
                    bordercolor=COLORS["fgc"],
                    lightcolor=COLORS["bgc"],
                    darkcolor=COLORS["bgc"])
    # In the "readonly" state, ttk overrides fieldbackground/foreground, so map them too.
    style.map("Finance.TCombobox",
              fieldbackground=[("readonly", COLORS["bgc"])],
              foreground=[("readonly", COLORS["fgc"])],
              selectbackground=[("readonly", COLORS["bgc"])],
              selectforeground=[("readonly", COLORS["fgc"])])

    # The Window Title
    title_label = tk.Label(window, 
                           text="The Future of Finance", 
                           bg=COLORS["bgc"], 
                           fg=COLORS["fgc"] , 
                           font=(BASE_FONT, 36, "bold"))
    title_label.pack(pady=(60, 30))


    ############################# DROPDOWN #############################

    # Dropdown to select what script is ran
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
    dropdown.set("Select a Script")  # default prompt text shown until a choice is made
    dropdown.pack(pady=(0,10))

    ########################## CONTINUE BUTTON ##########################
    btn_w, btn_h = 160, 48

    # Draw a rounded rectangle as an anti-aliased image. The Tk canvas can't
    # anti-alias, so we render at SS× size with Pillow and downscale with
    # LANCZOS, which smooths the curved edges.
    def make_round_rect_image(width, height, radius, fill, ss=4):
        img = Image.new("RGBA", (width * ss, height * ss), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([0, 0, width * ss - 1, height * ss - 1],
                               radius=radius * ss, fill=fill)
        img = img.resize((width, height), Image.LANCZOS)
        return ImageTk.PhotoImage(img)

    # Border frame: a rounded "card" in the normal bg color, inset from the
    # darker window bg by BORDER_PAD. Drawn first and lowered so every other
    # widget sits on top of it.
    card_w, card_h = WIN_W - 2 * BORDER_PAD, WIN_H - 2 * BORDER_PAD
    border_canvas = tk.Canvas(window, bg=COLORS["bgd"], highlightthickness=0)
    border_canvas.place(x=0, y=0, relwidth=1, relheight=1)
    card_img = make_round_rect_image(card_w, card_h, CARD_RADIUS, COLORS["bgc"])
    border_canvas.img = card_img  # keep a reference so it isn't garbage-collected
    border_canvas.create_image(BORDER_PAD, BORDER_PAD, anchor="nw", image=card_img)
    # Canvas overrides .lower() to mean "lower a canvas item" (needs an arg),
    # so call the widget-stacking version explicitly to push the whole canvas back.
    tk.Misc.lower(border_canvas)

    btn_canvas = tk.Canvas(window,
                           width=btn_w,
                           height=btn_h,
                           bg=COLORS["bgc"],
                           highlightthickness=0)
    btn_canvas.pack(pady=30)

    # Pre-render the normal and hover states so we can swap between them.
    btn_img = make_round_rect_image(btn_w, btn_h, CORNER_RADIUS, COLORS["fgc"])
    btn_img_hover = make_round_rect_image(btn_w, btn_h, CORNER_RADIUS, COLORS["fgcb"])
    btn_canvas.img = btn_img              # keep references alive
    btn_canvas.img_hover = btn_img_hover

    rect = btn_canvas.create_image(0, 0, anchor="nw", image=btn_img)
    label = btn_canvas.create_text(btn_w // 2, btn_h // 2, text="Create Report", fill="white", font=(BASE_FONT, 12, "bold"))

    def on_click(event):
        selected = script_var.get()
        
        if selected == dropdown["values"][0]:   # Health Check
            window.destroy()
            health_check_window()
        elif selected == dropdown["values"][1]: # Option 2
            pass
        elif selected == dropdown["values"][2]: # Option 3
            pass
        elif selected == dropdown["values"][3]: # Option 4
            pass
        elif selected == dropdown["values"][4]: # Option 5
            pass

    def on_enter(event):
        btn_canvas.itemconfig(rect, image=btn_img_hover)

    def on_leave(event):
        btn_canvas.itemconfig(rect, image=btn_img)

    for item in (rect, label):
        btn_canvas.tag_bind(item, "<Button-1>", on_click)
        btn_canvas.tag_bind(item, "<Enter>", on_enter)
        btn_canvas.tag_bind(item, "<Leave>", on_leave)

    ############################ COMPANY LOGOS ############################

    # Two logos anchored to the bottom-right corner

    # Load the logos and scale them to a target height with high-quality
    # LANCZOS resampling, preserving each image's aspect ratio.
    logo_height = 32

    def load_logo(filename, target_height):
        img = Image.open(os.path.join(SCRIPT_DIR, "images", filename))
        # Convert palette/other modes to RGBA so LANCZOS can interpolate real
        # color channels — otherwise it falls back to pixelated nearest-neighbor.
        img = img.convert("RGBA")
        scale = target_height / img.height
        new_size = (round(img.width * scale), target_height)
        img = img.resize(new_size, Image.LANCZOS)
        return ImageTk.PhotoImage(img)

    claude_img = load_logo("ClaudeLogo.png", logo_height)
    oracle_img = load_logo("OracleLogo.png", logo_height)
    cdg_img = load_logo("CDGLogo.png", logo_height)

    cdg_label = tk.Label(window, image=cdg_img, bg=COLORS["bgc"])
    cdg_label.image = cdg_img
    cdg_label.place(relx=0.0, rely=1.0, x=PAD, y=-PAD, anchor="sw")

    # Oracle logo sits flush in the corner.
    oracle_label = tk.Label(window, image=oracle_img, bg=COLORS["bgc"])
    oracle_label.image = oracle_img  # keep a reference so it isn't garbage-collected
    oracle_label.place(relx=1.0, rely=1.0, x=-PAD, y=-PAD, anchor="se")

    # Claude logo sits to the left of the Oracle logo.
    claude_label = tk.Label(window, image=claude_img, bg=COLORS["bgc"])
    claude_label.image = claude_img  # keep a reference so it isn't garbage-collected
    claude_label.place(relx=1.0, rely=1.0,
                       x=-(PAD + oracle_img.width() + GAP), y=-PAD,
                       anchor="se")
    
    # "Powered By" label to the left of the two logos, vertically centered on them.
    powered_by_label = tk.Label(window,
                                text="Powered By",
                                bg=COLORS["bgc"],
                                fg=COLORS["fgc"],
                                font=(BASE_FONT, 10))
    powered_by_label.place(relx=1.0, rely=1.0,
                           x=-(PAD + claude_img.width()//2),
                           y=-(2 * GAP + PAD + claude_img.height()),
                           anchor="e")


    ########################### SETTINGS BUTTON ###########################
    # Settings button — same style as btn_canvas, about half the size, top-right corner.
    set_w, set_h = btn_w // 2, btn_h // 2
    set_radius = CORNER_RADIUS // 2

    settings_canvas = tk.Canvas(window,
                                width=set_w,
                                height=set_h,
                                bg=COLORS["bgc"],
                                highlightthickness=0)
    settings_canvas.place(relx=1.0, rely=0.0, x=-PAD, y=PAD, anchor="ne")

    set_img = make_round_rect_image(set_w, set_h, set_radius, COLORS["fgc"])
    set_img_hover = make_round_rect_image(set_w, set_h, set_radius, COLORS["fgcb"])
    settings_canvas.img = set_img              # keep references alive
    settings_canvas.img_hover = set_img_hover

    settings_rect = settings_canvas.create_image(0, 0, anchor="nw", image=set_img)
    settings_label = settings_canvas.create_text(set_w // 2, set_h // 2,
                                                 text="Settings", fill="white",
                                                 font=(BASE_FONT, 8, "bold"))

    def on_settings_click(event):
        pass  # wire up settings window here

    def on_settings_enter(event):
        settings_canvas.itemconfig(settings_rect, image=set_img_hover)

    def on_settings_leave(event):
        settings_canvas.itemconfig(settings_rect, image=set_img)

    for item in (settings_rect, settings_label):
        settings_canvas.tag_bind(item, "<Button-1>", on_settings_click)
        settings_canvas.tag_bind(item, "<Enter>", on_settings_enter)
        settings_canvas.tag_bind(item, "<Leave>", on_settings_leave)

    window.mainloop()

if __name__ == "__main__":
    main()
