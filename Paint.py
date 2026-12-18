import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from PIL import Image, ImageDraw, ImageTk

BG = "#EEF1F7"
SURFACE = "#FFFFFF"
SURFACE_ALT = "#F7F8FC"
PANEL = "#FBFBFE"
BUTTON = "#EAEDF5"
BUTTON_PRESSED = "#DCE2F0"
ACTIVE = "#6659D9"
ACTIVE_TEXT = "#FFFFFF"
TEXT = "#20243A"
MUTED = "#7D8499"
BORDER = "#DFE3EC"
CANVAS_BORDER = "#CBCFDD"
FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)

QUICK_COLORS = [
    "#000000",
    "#FF3B30",
    "#0A84FF",
    "#30D158",
    "#FFD60A",
    "#BF5AF2",
]

CANVAS_WIDTH = 400
CANVAS_HEIGHT = 400
MAX_UNDO = 50

root = tk.Tk()
root.title("Pocket Paint")
root.geometry("920x620")
root.minsize(920, 620)
root.configure(bg=BG)

image = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), "white")
draw = ImageDraw.Draw(image)
canvas_image = None

current_color = "#000000"
brush_size = 8
tool = "brush"
start_x = start_y = None
last_x = last_y = None
preview_shape = None
moved = False
history = []
fill_var = tk.BooleanVar(value=False)
tool_buttons = {}


def save_snapshot():
    history.append(image.copy())
    if len(history) > MAX_UNDO:
        history.pop(0)


def undo():
    global image, draw, preview_shape
    if not history:
        return
    image = history.pop()
    draw = ImageDraw.Draw(image)
    preview_shape = None
    refresh_canvas()


def get_fill():
    return current_color if fill_var.get() else None


def norm_box(x0, y0, x1, y1):
    return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)


def triangle_points(x0, y0, x1, y1):
    x0, y0, x1, y1 = norm_box(x0, y0, x1, y1)
    return [((x0 + x1) / 2, y0), (x1, y1), (x0, y1)]


def draw_dot(x, y, color):
    r = brush_size / 2
    draw.ellipse((x - r, y - r, x + r, y + r), fill=color)


def highlight_tool():
    for name, button in tool_buttons.items():
        if name == tool:
            button.config(bg=ACTIVE, fg=ACTIVE_TEXT, activebackground=ACTIVE)
        else:
            button.config(bg=BUTTON, fg=TEXT, activebackground=BUTTON_PRESSED)


def choose_color():
    selected = colorchooser.askcolor(title="Choose a color")
    if selected[1] is not None:
        set_color(selected[1])


def set_color(color):
    global current_color, tool
    current_color = color
    if tool == "eraser":
        tool = "brush"
        highlight_tool()
    color_preview.config(bg=current_color)


def set_tool(selected_tool):
    global tool
    tool = selected_tool
    highlight_tool()


def change_brush_size(value):
    global brush_size
    brush_size = int(float(value))


def start_drawing(event):
    global last_x, last_y, start_x, start_y, moved
    last_x, last_y = event.x, event.y
    start_x, start_y = event.x, event.y
    moved = False
    save_snapshot()
    if tool in ("brush", "eraser"):
        color = "white" if tool == "eraser" else current_color
        r = brush_size / 2
        canvas.create_oval(event.x - r, event.y - r, event.x + r, event.y + r,
                           fill=color, outline="")
        draw_dot(event.x, event.y, color)


def draw_motion(event):
    global last_x, last_y, moved
    if start_x is None:
        return
    moved = True
    color = "white" if tool == "eraser" else current_color
    if tool in ("brush", "eraser"):
        canvas.create_line(last_x, last_y, event.x, event.y,
                           fill=color, width=brush_size,
                           capstyle=tk.ROUND)
        draw.line((last_x, last_y, event.x, event.y),
                  fill=color, width=brush_size)
        draw_dot(event.x, event.y, color)
        last_x, last_y = event.x, event.y
    else:
        preview_shape_drawing(event)


def preview_shape_drawing(event):
    global preview_shape
    if preview_shape is not None:
        canvas.delete(preview_shape)
    fill = get_fill() or ""
    if tool == "line":
        preview_shape = canvas.create_line(
            start_x, start_y, event.x, event.y,
            fill=current_color, width=brush_size)
    elif tool == "rectangle":
        preview_shape = canvas.create_rectangle(
            start_x, start_y, event.x, event.y,
            outline=current_color, fill=fill, width=brush_size)
    elif tool == "oval":
        preview_shape = canvas.create_oval(
            start_x, start_y, event.x, event.y,
            outline=current_color, fill=fill, width=brush_size)
    elif tool == "triangle":
        points = triangle_points(start_x, start_y, event.x, event.y)
        preview_shape = canvas.create_polygon(
            points, outline=current_color, fill=fill,
            width=brush_size, joinstyle=tk.ROUND)


def finish_drawing(event):
    global preview_shape, start_x, start_y
    if start_x is None:
        return
    if tool in ("line", "rectangle", "oval", "triangle"):
        if not moved:
            history.pop()
        else:
            fill = get_fill()
            pad = brush_size / 2
            x0, y0, x1, y1 = norm_box(start_x, start_y, event.x, event.y)
            padded = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
            if tool == "line":
                draw.line((start_x, start_y, event.x, event.y),
                          fill=current_color, width=brush_size)
            elif tool == "rectangle":
                draw.rectangle(padded, fill=fill, outline=current_color,
                               width=brush_size)
            elif tool == "oval":
                draw.ellipse(padded, fill=fill, outline=current_color,
                             width=brush_size)
            elif tool == "triangle":
                points = triangle_points(start_x, start_y, event.x, event.y)
                if fill:
                    draw.polygon(points, fill=fill)
                draw.line(points + [points[0]], fill=current_color,
                          width=brush_size, joint="curve")
        preview_shape = None
        refresh_canvas()
    start_x = start_y = None


def refresh_canvas():
    global canvas_image
    canvas.delete("all")
    canvas_image = ImageTk.PhotoImage(image)
    canvas.create_image(0, 0, anchor="nw", image=canvas_image)


def clear_canvas():
    global image, draw, preview_shape
    answer = messagebox.askyesno("Clear Canvas",
                                 "Are you sure you want to clear the canvas?")
    if not answer:
        return
    save_snapshot()
    image = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), "white")
    draw = ImageDraw.Draw(image)
    preview_shape = None
    refresh_canvas()


def open_image():
    global image, draw
    file_path = filedialog.askopenfilename(
        filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp")])
    if file_path:
        try:
            opened_image = Image.open(file_path).convert("RGB")
            opened_image = opened_image.resize((CANVAS_WIDTH, CANVAS_HEIGHT))
            save_snapshot()
            image = opened_image
            draw = ImageDraw.Draw(image)
            refresh_canvas()
        except Exception as error:
            messagebox.showerror("Error", f"Could not open image:\n{error}")


def save_image():
    file_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG Image", "*.png"),
                   ("JPEG Image", "*.jpg"),
                   ("Bitmap Image", "*.bmp")])
    if file_path:
        try:
            image.save(file_path)
            messagebox.showinfo("Saved", "Your drawing has been saved!")
        except Exception as error:
            messagebox.showerror("Error", f"Could not save image:\n{error}")


def make_button(parent, text, command, compact=False):
    button = tk.Button(parent, text=text, command=command,
                       bg=BUTTON, fg=TEXT,
                       activebackground=BUTTON_PRESSED, activeforeground=TEXT,
                       font=FONT_BOLD, relief="flat", bd=0,
                       height=1 if compact else 2,
                       padx=10, pady=8, cursor="hand2")
    button.bind("<Enter>", lambda event: button.config(bg=BUTTON_PRESSED)
                if button["text"] not in ("",) else None)
    button.bind("<Leave>", lambda event: highlight_tool())
    return button


def section_title(parent, text, layout="pack"):
    label = tk.Label(parent, text=text.upper(), bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 8, "bold"))
    if layout == "grid":
        label.grid(row=0, column=0, columnspan=6, sticky="w", pady=(0, 8))
    else:
        label.pack(anchor="w", pady=(0, 8))


header = tk.Frame(root, bg=SURFACE, height=68)
header.pack(fill="x")
header.pack_propagate(False)
tk.Label(header, text="POCKET", bg=SURFACE, fg=ACTIVE,
         font=("Segoe UI", 15, "bold")).pack(side="left", padx=(24, 2), pady=18)
tk.Label(header, text="PAINT", bg=SURFACE, fg=TEXT,
         font=("Segoe UI", 15)).pack(side="left", pady=18)

body = tk.Frame(root, bg=BG)
body.pack(fill="both", expand=True, padx=18, pady=18)

left_panel = tk.Frame(body, bg=PANEL, width=210)
left_panel.pack(side="left", fill="y")
left_panel.pack_propagate(False)

tools_section = tk.Frame(left_panel, bg=PANEL)
tools_section.pack(fill="x", padx=16, pady=(18, 12))
section_title(tools_section, "Tools", "grid")

tool_list = [("Brush", "brush"), ("Eraser", "eraser"), ("Line", "line"),
             ("Rectangle", "rectangle"), ("Oval", "oval"),
             ("Triangle", "triangle")]
for index, (label, name) in enumerate(tool_list):
    button = make_button(tools_section, label, lambda n=name: set_tool(n), compact=True)
    button.grid(row=1 + index // 2, column=index % 2, padx=(0 if index % 2 == 0 else 5, 5 if index % 2 == 0 else 0),
                pady=4, sticky="nsew")
    tool_buttons[name] = button
for column in range(2):
    tools_section.columnconfigure(column, weight=1)

colors_section = tk.Frame(left_panel, bg=PANEL)
colors_section.pack(fill="x", padx=16, pady=(12, 12))
section_title(colors_section, "Palette", "grid")
for index, hex_code in enumerate(QUICK_COLORS):
    tk.Button(colors_section, text="", bg=hex_code, activebackground=hex_code,
              relief="flat", bd=0, width=3, height=1, cursor="hand2",
              highlightthickness=1, highlightbackground=BORDER,
              command=lambda c=hex_code: set_color(c)
              ).grid(row=1, column=index, padx=2, pady=3)
make_button(colors_section, "Choose custom color", choose_color, compact=True).grid(
    row=2, column=0, columnspan=6, pady=(10, 0), sticky="ew")

canvas_area = tk.Frame(body, bg=BG)
canvas_area.pack(side="left", fill="both", expand=True, padx=18)

canvas_header = tk.Frame(canvas_area, bg=BG, height=32)
canvas_header.pack(fill="x")
canvas_header.pack_propagate(False)
tk.Label(canvas_header, text="CANVAS", bg=BG, fg=MUTED,
         font=("Segoe UI", 8, "bold")).pack(side="left")
tk.Label(canvas_header, text="400 x 400", bg=BG, fg=MUTED,
         font=FONT_SMALL).pack(side="right")

canvas_frame = tk.Frame(canvas_area, bg=SURFACE, highlightthickness=1,
                        highlightbackground=CANVAS_BORDER, padx=7, pady=7)
canvas_frame.pack(anchor="n")
canvas = tk.Canvas(canvas_frame, width=CANVAS_WIDTH, height=CANVAS_HEIGHT,
                   bg="white", cursor="cross", highlightthickness=0)
canvas.pack()

right_panel = tk.Frame(body, bg=PANEL, width=210)
right_panel.pack(side="left", fill="y")
right_panel.pack_propagate(False)

options_section = tk.Frame(right_panel, bg=PANEL)
options_section.pack(fill="x", padx=16, pady=(18, 12))
section_title(options_section, "Brush")

size_header = tk.Frame(options_section, bg=PANEL)
size_header.pack(fill="x")
tk.Label(size_header, text="Size", bg=PANEL, fg=TEXT,
         font=FONT_BOLD).pack(side="left")
size_value = tk.Label(size_header, text=str(brush_size), bg=PANEL, fg=ACTIVE,
                      font=FONT_BOLD)
size_value.pack(side="right")

def update_brush_size(value):
    change_brush_size(value)
    size_value.config(text=str(int(float(value))))

size_slider = tk.Scale(options_section, from_=1, to=100, orient="horizontal",
                       command=update_brush_size, showvalue=False,
                       bg=PANEL, fg=TEXT, troughcolor=BUTTON,
                       activebackground=ACTIVE, highlightthickness=0,
                       bd=0, sliderlength=26, width=14)
size_slider.set(brush_size)
size_slider.pack(fill="x", pady=(6, 14))

color_preview = tk.Label(options_section, bg=current_color, height=2,
                         relief="flat", highlightthickness=1,
                         highlightbackground=BORDER)
color_preview.pack(fill="x")

tk.Checkbutton(options_section, text="Fill shapes", variable=fill_var,
               bg=PANEL, fg=TEXT, font=FONT_BOLD, activebackground=PANEL,
               activeforeground=TEXT, selectcolor=BUTTON,
               highlightthickness=0, cursor="hand2").pack(
                   anchor="w", pady=(14, 0))

actions_section = tk.Frame(right_panel, bg=PANEL)
actions_section.pack(fill="x", padx=16, pady=(16, 12))
section_title(actions_section, "File")
actions = [("Undo", undo), ("Clear", clear_canvas),
           ("Open", open_image), ("Save", save_image)]
for label, command in actions:
    make_button(actions_section, label, command, compact=True).pack(
        fill="x", pady=3)

canvas.bind("<Button-1>", start_drawing)
canvas.bind("<B1-Motion>", draw_motion)
canvas.bind("<ButtonRelease-1>", finish_drawing)
root.bind("<Control-z>", lambda event: undo())

highlight_tool()
root.mainloop()