import tkinter as tk
from tkinter import ttk

def health_check_window():
    window = tk.Tk()
    window.title("Health Check")
    window.geometry("500x325")
    window.configure(bg="#183333")

    # input fields and controls for Health Check will go here

    window.mainloop()


def main():

    colorOffset = 20

    pallet = {"bgColor" : "#%02x%02x%02x" % (24, 51, 51),
              "fgColor1" : "#%02x%02x%02x" % (149, 203, 180),
              "fgColor1b" : "#%02x%02x%02x" % (149 + colorOffset, 203 + colorOffset, 180 + colorOffset),
              "fgColor1d" : "#%02x%02x%02x" % (149 - colorOffset, 203 - colorOffset, 180 - colorOffset)}
    uniFont = "Proxima Nova"
    scriptOptions = [""]

    # Create a window with var name "root"
    # Set root name title, size, and bg color
    root = tk.Tk()
    root.title("Future of Finance - Report Automation")
    root.geometry("500x325")
    root.configure(bg=pallet["bgColor"])

    title_label = tk.Label(root, text="The Future of Finance", bg=pallet["bgColor"], fg=pallet["fgColor1"] , font=(uniFont, 24, "bold"))
    title_label.pack(pady=(60, 30))

    dropdown_label = tk.Label(root, text="Select a Script", bg=pallet["bgColor"], fg=pallet["fgColor1"], font=(uniFont, 12))
    dropdown_label.pack(pady=(0, 6))

    script_var = tk.StringVar()
    dropdown = ttk.Combobox(root, textvariable=script_var, state="readonly", width=40)
    dropdown["values"] = ["Health Check", "Option 2", "Option 3", "Option 4", "Option 5"]
    dropdown.pack()

    corner_radius = 24  # adjust 0 (square) → 24 (pill-like)
    btn_w, btn_h = 160, 48

    def draw_rounded_rect(canvas, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1,
        ]
        return canvas.create_polygon(points, smooth=True, **kwargs)

    btn_canvas = tk.Canvas(root, width=btn_w, height=btn_h, bg=pallet["bgColor"], highlightthickness=0)
    btn_canvas.pack(pady=30)

    rect = draw_rounded_rect(btn_canvas, 2, 2, btn_w - 2, btn_h - 2, corner_radius, fill=pallet["fgColor1"], outline="")
    label = btn_canvas.create_text(btn_w // 2, btn_h // 2, text="Create Report", fill="white", font=(uniFont, 12, "bold"))

    def on_click(event):
        selected = script_var.get()
        
        if selected == dropdown["values"][0]:   # Health Check
            root.destroy()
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
        btn_canvas.itemconfig(rect, fill=pallet["fgColor1b"])

    def on_leave(event):
        btn_canvas.itemconfig(rect, fill=pallet["fgColor1"])

    for item in (rect, label):
        btn_canvas.tag_bind(item, "<Button-1>", on_click)
        btn_canvas.tag_bind(item, "<Enter>", on_enter)
        btn_canvas.tag_bind(item, "<Leave>", on_leave)

    root.mainloop()

if __name__ == "__main__":
    main()
