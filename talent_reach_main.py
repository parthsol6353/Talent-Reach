from runtime_paths import configure_tcl_tk_paths

configure_tcl_tk_paths()

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import os
import threading
import time
import shutil

from fb_engine import (
    start_facebook_posting,
    stop_facebook_posting
)

# =========================
# MAIN WINDOW
# =========================
root = tk.Tk()

root.title("Talent Reach")

root.geometry("1700x950")

APP_BG = "#eef2f6"
SURFACE = "#ffffff"
SURFACE_ALT = "#f7f9fc"
BORDER = "#d8e0ea"
TEXT = "#172033"
MUTED = "#64748b"
PRIMARY = "#2563eb"
PRIMARY_HOVER = "#1d4ed8"
SUCCESS = "#16a34a"
SUCCESS_HOVER = "#15803d"
DANGER = "#dc2626"
DANGER_HOVER = "#b91c1c"
WARNING = "#f59e0b"
INK = "#0f172a"
LOG_BG = "#101827"
LOG_FG = "#9ff0c7"

FONT_TITLE = ("Segoe UI", 22, "bold")
FONT_SECTION = ("Segoe UI", 12, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_BUTTON = ("Segoe UI", 10, "bold")
FONT_MONO = ("Consolas", 10)

root.configure(bg=APP_BG)

ttk_style = ttk.Style()
ttk_style.theme_use("clam")
ttk_style.configure(
    "TCombobox",
    fieldbackground=SURFACE_ALT,
    background=SURFACE_ALT,
    foreground=TEXT,
    bordercolor=BORDER,
    lightcolor=BORDER,
    darkcolor=BORDER,
    arrowcolor=PRIMARY,
    padding=8
)


def style_button(button, bg=PRIMARY, hover=None, fg="white"):
    hover = hover or bg

    button.config(
        bg=bg,
        fg=fg,
        activebackground=hover,
        activeforeground=fg,
        relief="flat",
        bd=0,
        cursor="hand2",
        font=FONT_BUTTON,
        padx=12,
        pady=7
    )

    button.bind(
        "<Enter>",
        lambda event: button.config(bg=hover)
    )

    button.bind(
        "<Leave>",
        lambda event: button.config(bg=bg)
    )


def style_entry(entry):
    entry.config(
        bg=SURFACE_ALT,
        fg=TEXT,
        insertbackground=TEXT,
        relief="flat",
        highlightthickness=1,
        highlightbackground=BORDER,
        highlightcolor=PRIMARY,
        font=FONT_BODY
    )


def style_textbox(textbox, bg=SURFACE_ALT, fg=TEXT):
    textbox.config(
        bg=bg,
        fg=fg,
        insertbackground=fg,
        relief="flat",
        highlightthickness=1,
        highlightbackground=BORDER,
        highlightcolor=PRIMARY,
        font=FONT_BODY
    )


def style_label(label, bg=SURFACE, fg=TEXT):
    label.config(
        bg=bg,
        fg=fg
    )

# =========================
# GLOBAL VARIABLES
# =========================
selected_poster = None
selected_frame = None
preview_photo = None
posting_running = False

poster_images = []

# =========================
# SETTINGS FUNCTIONS
# =========================
def load_settings():

    settings = {}

    if not os.path.exists("settings.py"):
        return settings

    with open("settings.py", "r") as file:

        lines = file.readlines()

    for line in lines:

        if "=" in line and not line.strip().startswith("#"):

            parts = line.split("=")

            if len(parts) >= 2:

                key = parts[0].strip()

                value = parts[1].strip()

                settings[key] = value

    return settings

# =========================
# SAVE SETTINGS
# =========================
def save_settings(

    batch_size,
    wait_batches,
    cooldown_hours,
    max_scrolls,
    post_wait,
    image_wait,
    popup_wait,
    group_wait

):

    settings_content = f'''# =========================
# FACEBOOK AUTOMATION SETTINGS
# =========================

# =========================
# BATCH SETTINGS
# =========================

BATCH_SIZE = {batch_size}

WAIT_BETWEEN_BATCHES = {wait_batches}

# =========================
# GROUP SETTINGS
# =========================

GROUP_COOLDOWN_HOURS = {cooldown_hours}

MAX_SCROLLS = {max_scrolls}

# =========================
# POST SETTINGS
# =========================

POST_SUCCESS_WAIT = {post_wait}

IMAGE_UPLOAD_WAIT = {image_wait}

POPUP_WAIT = {popup_wait}

GROUP_LOAD_WAIT = {group_wait}

# =========================
# BROWSER SETTINGS
# =========================

KEEP_TABS_OPEN = True

# =========================
# SAFETY SETTINGS
# =========================

ENABLE_RANDOM_DELAYS = False

RANDOM_DELAY_MIN = 2

RANDOM_DELAY_MAX = 5
'''

    with open("settings.py", "w") as file:

        file.write(settings_content)

# =========================
# SETTINGS WINDOW
# =========================
def open_settings_window():

    settings = load_settings()

    settings_window = tk.Toplevel(root)

    settings_window.title("Automation Settings")

    settings_window.geometry("500x650")

    settings_window.configure(bg=APP_BG)

    title = tk.Label(

        settings_window,

        text="Automation Settings",

        font=("Segoe UI", 18, "bold"),

        bg=APP_BG,
        fg=TEXT

    )

    title.pack(pady=20)

    form_frame = tk.Frame(
        settings_window,
        bg=APP_BG
    )

    form_frame.pack(pady=10)

    fields = [

        ("Batch Size", "BATCH_SIZE"),

        ("Wait Between Batches", "WAIT_BETWEEN_BATCHES"),

        ("Cooldown Hours", "GROUP_COOLDOWN_HOURS"),

        ("Max Scroll Attempts", "MAX_SCROLLS"),

        ("Post Success Wait", "POST_SUCCESS_WAIT"),

        ("Image Upload Wait", "IMAGE_UPLOAD_WAIT"),

        ("Popup Wait", "POPUP_WAIT"),

        ("Group Load Wait", "GROUP_LOAD_WAIT")

    ]

    entries = {}

    for label_text, key in fields:

        row = tk.Frame(
            form_frame,
            bg=APP_BG
        )

        row.pack(
            fill="x",
            pady=10,
            padx=20
        )

        label = tk.Label(

            row,

            text=label_text,

            width=25,

            anchor="w",

            font=FONT_BODY,

            bg=APP_BG,
            fg=MUTED

        )

        label.pack(side="left")

        entry = tk.Entry(
            row,
            width=15,
            font=("Arial", 11)
        )

        entry.pack(side="left")

        style_entry(entry)

        entry.insert(
            0,
            settings.get(key, "")
        )

        entries[key] = entry

    # =========================
    # SAVE BUTTON
    # =========================
    def save_all_settings():

        try:

            numeric_settings = {}

            for key, entry in entries.items():

                value = entry.get().strip()

                if not value.isdigit():

                    raise ValueError(
                        f"{key} must be a whole number."
                    )

                numeric_settings[key] = int(value)

            save_settings(

                numeric_settings["BATCH_SIZE"],

                numeric_settings["WAIT_BETWEEN_BATCHES"],

                numeric_settings["GROUP_COOLDOWN_HOURS"],

                numeric_settings["MAX_SCROLLS"],

                numeric_settings["POST_SUCCESS_WAIT"],

                numeric_settings["IMAGE_UPLOAD_WAIT"],

                numeric_settings["POPUP_WAIT"],

                numeric_settings["GROUP_LOAD_WAIT"]

            )

            messagebox.showinfo(

                "Success",

                "Settings saved successfully."

            )

            settings_window.destroy()

            log_message(
                "Settings updated."
            )

        except Exception as e:

            messagebox.showerror(
                "Error",
                str(e)
            )

    save_button = tk.Button(

        settings_window,

        text="SAVE SETTINGS",

        width=20,
        height=2,

        command=save_all_settings
    )

    save_button.pack(pady=30)

    style_button(save_button, PRIMARY, PRIMARY_HOVER)

# =========================
# LEFT PANEL
# =========================
left_frame = tk.Frame(
    root,
    bg=SURFACE,
    width=420
)

left_frame.pack(
    side="left",
    fill="y",
    padx=10,
    pady=10
)

# =========================
# CENTER PANEL
# =========================
center_frame = tk.Frame(
    root,
    bg=SURFACE
)

center_frame.pack(
    side="left",
    fill="both",
    expand=True,
    padx=5,
    pady=10
)

# =========================
# TITLE
# =========================
title_label = tk.Label(
    left_frame,
    text="Talent Reach",
    font=FONT_TITLE,
    bg=SURFACE,
    fg=TEXT
)

title_label.pack(pady=15)

subtitle_label = tk.Label(
    left_frame,
    text="Social Hiring Campaign Manager\nVersion 1.0",
    font=FONT_BODY,
    fg=MUTED,
    bg=SURFACE
)

subtitle_label.pack(pady=(0, 10))

# =========================
# POST TYPE ROW
# =========================
post_type_row = tk.Frame(
    left_frame,
    bg=SURFACE
)

post_type_row.pack(
    fill="x",
    padx=20,
    pady=(10, 0)
)

# =========================
# POST TYPE LABEL
# =========================
post_type_label = tk.Label(
    post_type_row,
    text="Select Post Type",
    font=FONT_SECTION,
    bg=SURFACE,
    fg=TEXT
)

post_type_label.pack(side="left")

# =========================
# SETTINGS BUTTON
# =========================
settings_button = tk.Button(

    post_type_row,

    text="⚙ SETTINGS",

    bg="#444444",
    fg="white",

    font=("Arial", 9, "bold"),

    command=open_settings_window
)

settings_button.pack(
    side="right"
)

settings_button.config(text="Settings")
style_button(settings_button, INK, "#263244")
# =========================
# ABOUT WINDOW
# =========================
def show_about():

    messagebox.showinfo(

        "About Talent Reach",

        "Talent Reach\n\n"
        "Social Hiring Campaign Manager\n\n"
        "Version 1.0\n\n"
        "Developed by Parth Solanki"

    )

about_button = tk.Button(

    post_type_row,

    text="ABOUT",

    bg="#555555",
    fg="white",

    font=("Arial", 9, "bold"),

    command=show_about
)

about_button.pack(
    side="right",
    padx=(0, 5)
)

about_button.config(text="About")
style_button(about_button, "#475569", "#334155")

# =========================
# POST TYPE DROPDOWN
# =========================
post_type = ttk.Combobox(
    left_frame,
    values=[
        "Writeup Only",
        "Image + Caption"
    ],
    state="readonly",
    width=35
)

post_type.set("Image + Caption")

post_type.pack(
    padx=20,
    pady=10
)

# =========================
# WRITEUP BOX
# =========================
writeup_label = tk.Label(
    left_frame,
    text="Writeup / Caption",
    font=FONT_SECTION,
    bg=SURFACE,
    fg=TEXT
)

writeup_label.pack(
    anchor="w",
    padx=20,
    pady=(20, 0)
)

writeup_text = tk.Text(
    left_frame,
    height=7,
    width=45,
    font=("Arial", 11),
    wrap="word"
)

writeup_frame = tk.Frame(
    left_frame,
    bg=SURFACE
)

writeup_frame.pack(
    padx=20,
    pady=10
)

writeup_scroll = tk.Scrollbar(
    writeup_frame
)

writeup_scroll.pack(
    side="right",
    fill="y"
)

writeup_text = tk.Text(
    writeup_frame,
    height=7,
    width=45,
    font=("Arial", 11),
    wrap="word",
    yscrollcommand=writeup_scroll.set
)

writeup_text.pack(
    side="left"
)

style_textbox(writeup_text)

writeup_scroll.config(
    command=writeup_text.yview
)

writeup_text.insert(
    "1.0",
    """Hiring Alert – Ahmedabad

Freshers can apply
Immediate joining

DM or WhatsApp: 6354152448

#AhmedabadJobs #HiringNow"""
)

# =========================
# SELECTED POSTER LABEL
# =========================
selected_poster_label = tk.Label(
    left_frame,
    text="No poster selected",
    font=FONT_BUTTON,
    bg=SURFACE,
    fg=SUCCESS
)

selected_poster_label.pack(pady=10)

# =========================
# GROUP COUNT LABEL
# =========================
group_count_label = tk.Label(
    left_frame,
    text="Total Groups: 0",
    font=FONT_BUTTON,
    bg=SURFACE,
    fg=PRIMARY
)

group_count_label.pack(pady=(5, 10))



# =========================
# GROUP LABEL
# =========================
group_label = tk.Label(
    left_frame,
    text="Facebook Group Link",
    font=FONT_SECTION,
    bg=SURFACE,
    fg=TEXT
)

group_label.pack(
    anchor="w",
    padx=20,
    pady=(10, 0)
)

# =========================
# GROUP INPUT FRAME
# =========================
group_input_frame = tk.Frame(
    left_frame,
    bg=SURFACE
)

group_input_frame.pack(
    padx=20,
    pady=10,
    fill="x"
)

# =========================
# GROUP ENTRY
# =========================
group_entry = tk.Entry(
    group_input_frame,
    width=28,
    font=("Arial", 11)
)

group_entry.pack(
    side="left",
    padx=(0, 10)
)

style_entry(group_entry)

# =========================
# GROUP MANAGER WINDOW
# =========================
def open_group_manager():

    manager_window = tk.Toplevel(root)

    manager_window.title("Group Manager")

    manager_window.geometry("900x660")
    manager_window.minsize(760, 620)

    manager_window.configure(bg=APP_BG)

    # SEARCH LABEL
    search_label = tk.Label(
        manager_window,
        text="Search Group",
        font=FONT_SECTION,
        bg=APP_BG,
        fg=TEXT
    )

    search_label.pack(
        anchor="w",
        padx=20,
        pady=(20, 5)
    )

    # SEARCH ENTRY
    search_entry = tk.Entry(
        manager_window,
        font=FONT_BODY,
        width=60
    )

    search_entry.pack(
        padx=20,
        pady=(0, 10)
    )

    style_entry(search_entry)

    # LIST FRAME
    list_frame = tk.Frame(
        manager_window,
        bg=APP_BG
    )

    list_frame.pack(
        fill="both",
        expand=True,
        padx=20,
        pady=10
    )

    # SCROLLBAR
    scrollbar = tk.Scrollbar(list_frame)

    scrollbar.pack(
        side="right",
        fill="y"
    )

    # LISTBOX
    group_listbox = tk.Listbox(

        list_frame,

        font=FONT_BODY,

        selectbackground=PRIMARY,

        selectforeground="white",

        bg=SURFACE,
        fg=TEXT,
        relief="flat",
        highlightthickness=1,
        highlightbackground=BORDER,

        width=120,
        height=25,

        yscrollcommand=scrollbar.set
    )

    group_listbox.pack(
        side="left",
        fill="both",
        expand=True
    )

    scrollbar.config(
        command=group_listbox.yview
    )

    # LOAD GROUPS
    def load_groups(filter_text=""):

        group_listbox.delete(0, tk.END)

        if not os.path.exists("groups.txt"):
            return

        with open("groups.txt", "r") as file:

            groups = [

                line.strip()
                for line in file.readlines()
                if line.strip()
            ]

        for group in groups:

            if filter_text.lower() in group.lower():

                group_listbox.insert(
                    tk.END,
                    group
                )

    # SEARCH
    def search_groups(event=None):

        search_text = search_entry.get().strip()

        load_groups(search_text)

    # DELETE GROUP
    def delete_selected_group():

        selected = group_listbox.curselection()

        if not selected:

            messagebox.showerror(
                "Error",
                "Please select a group."
            )

            return

        group_link = group_listbox.get(
            selected[0]
        )

        confirm = messagebox.askyesno(

            "Delete Group",

            f"Are you sure you want to delete:\n\n{group_link}"
        )

        if not confirm:
            return

        with open("groups.txt", "r") as file:

            groups = [

                line.strip()
                for line in file.readlines()
                if line.strip()
            ]

        groups = [
            g for g in groups
            if g != group_link
        ]

        with open("groups.txt", "w") as file:

            for group in groups:

                file.write(group + "\n")

        load_groups()

        update_group_count()

        log_message(
            f"Deleted group: {group_link}"
        )

    # BUTTON FRAME
    button_frame = tk.Frame(
        manager_window,
        bg=APP_BG
    )

    button_frame.pack(
        pady=(14, 28)
    )

    # DELETE BUTTON
    delete_button = tk.Button(

        button_frame,

        text="Delete Selected",

        width=20,
        height=2,

        command=delete_selected_group
    )

    delete_button.pack(
        side="left",
        padx=10,
        ipadx=10,
        ipady=3
    )

    style_button(delete_button, DANGER, DANGER_HOVER)

    # REFRESH BUTTON
    refresh_button = tk.Button(

        button_frame,

        text="Refresh",

        width=15,
        height=2,

        command=lambda: load_groups()
    )

    refresh_button.pack(
        side="left",
        padx=10,
        ipadx=10,
        ipady=3
    )

    style_button(refresh_button, PRIMARY, PRIMARY_HOVER)

    # SEARCH BIND
    search_entry.bind(
        "<KeyRelease>",
        search_groups
    )

    # INITIAL LOAD
    load_groups()

# =========================
# UPDATE GROUP COUNT
# =========================
# =========================
# CLEAN DUPLICATE GROUPS
# =========================
def clean_duplicate_groups():

    if not os.path.exists("groups.txt"):
        return

    with open("groups.txt", "r") as file:

        groups = [

            line.strip()
            for line in file.readlines()
            if line.strip()
        ]

    # Remove duplicates while keeping order
    unique_groups = list(dict.fromkeys(groups))

    with open("groups.txt", "w") as file:

        for group in unique_groups:

            file.write(group + "\n")

    removed_count = len(groups) - len(unique_groups)

    if removed_count > 0:

        log_message(
            f"Removed {removed_count} duplicate groups."
        )

def update_group_count():

    if not os.path.exists("groups.txt"):

        total_groups = 0

    else:

        with open("groups.txt", "r") as file:

            groups = [

                line.strip()
                for line in file.readlines()
                if line.strip()
            ]

        total_groups = len(groups)

    group_count_label.config(
        text=f"Total Groups: {total_groups}"
    )

# =========================
# AUTO REFRESH GROUP COUNT
# =========================
def auto_refresh_group_count():

    update_group_count()

    root.after(
        3000,
        auto_refresh_group_count
    )

# =========================
# ADD GROUP LINK
# =========================
def add_group_link():

    group_link = group_entry.get().strip()

    if not group_link:

        messagebox.showerror(
            "Error",
            "Please enter a Facebook group link."
        )

        return

    if "facebook.com/groups/" not in group_link:

        messagebox.showerror(
            "Error",
            "Invalid Facebook group link."
        )

        return

    if not os.path.exists("groups.txt"):

        open("groups.txt", "w").close()

    # Read existing groups
    with open("groups.txt", "r") as file:

        existing_groups = [

            line.strip()
            for line in file.readlines()
            if line.strip()
        ]

    # Check duplicate
    if group_link in existing_groups:

        messagebox.showwarning(
            "Duplicate Group",
            "This group already exists."
        )

        log_message(
            "Duplicate group skipped."
        )

        return

    # Add group
    with open("groups.txt", "a") as file:

        file.write(group_link + "\n")

    update_group_count()

    log_message(
        f"Added group: {group_link}"
    )

    group_entry.delete(0, tk.END)

# =========================
# ADD GROUP BUTTON
# =========================
add_group_button = tk.Button(

    group_input_frame,

    text="+ Add",

    command=add_group_link
)

add_group_button.pack(
    side="left"
)

style_button(add_group_button, SUCCESS, SUCCESS_HOVER)

# =========================
# MANAGE GROUP BUTTON
# =========================
manage_group_button = tk.Button(

    group_input_frame,

    text="Manage",

    command=open_group_manager
)

manage_group_button.pack(
    side="left",
    padx=(10, 0)
)

style_button(manage_group_button, PRIMARY, PRIMARY_HOVER)

# =========================
# LOG PANEL
# =========================
log_label = tk.Label(
    left_frame,
    text="Live Logs",
    font=FONT_SECTION,
    bg=SURFACE,
    fg=TEXT
)

log_label.pack(
    anchor="w",
    padx=20,
    pady=(20, 0)
)

log_box = tk.Text(
    left_frame,
    height=14,
    width=45,
    bg=LOG_BG,
    fg=LOG_FG,
    font=FONT_MONO,
    relief="flat",
    padx=10,
    pady=10,
    insertbackground=LOG_FG
)

log_box.pack(
    padx=20,
    pady=10
)

# =========================
# LOG FUNCTION
# =========================
def log_message(message):

    current_time = time.strftime("%H:%M:%S")

    log_box.insert(
        tk.END,
        f"[{current_time}] {message}\n"
    )

    log_box.see(tk.END)

    print(message)

# =========================
# START POSTING
# =========================
def start_posting():

    global posting_running

    if posting_running:
        return

    selected_post_type = post_type.get().strip()

    caption_text = writeup_text.get(
        "1.0",
        tk.END
    ).strip()

    if selected_post_type == "Image + Caption":

        if not selected_poster:

            messagebox.showerror(
                "Error",
                "Please select a poster."
            )

            return

    posting_running = True

    log_message(
        f"Selected Mode: {selected_post_type}"
    )

    def posting_worker():

        global posting_running

        try:

            start_facebook_posting(

                selected_post_type,
                caption_text,
                selected_poster,
                log_message

            )

        finally:

            posting_running = False

    threading.Thread(

        target=posting_worker,

        daemon=True

    ).start()

# =========================
# STOP POSTING
# =========================
def stop_posting():

    global posting_running

    posting_running = False

    stop_facebook_posting()

    log_message(
        "Stop requested by user."
    )

# =========================
# UPDATE PREVIEW
# =========================
def update_preview(path):

    global preview_photo

    try:

        img = Image.open(path)

        img.thumbnail((350, 550))

        preview_photo = ImageTk.PhotoImage(img)

        preview_label.config(
            image=preview_photo,
            text=""
        )

        preview_filename.config(
            text=os.path.basename(path)
        )

    except Exception as e:

        print(e)

# =========================
# SELECT POSTER
# =========================
def select_poster(path, frame):

    global selected_poster
    global selected_frame

    if selected_frame:

        selected_frame.config(
            highlightbackground=BORDER,
            highlightthickness=1
        )

    selected_poster = os.path.abspath(path)

    selected_frame = frame

    frame.config(
        highlightbackground=PRIMARY,
        highlightthickness=4
    )

    filename = os.path.basename(path)

    selected_poster_label.config(
        text=f"Selected: {filename}"
    )

    update_preview(path)

    log_message(
        f"Poster selected: {filename}"
    )

# =========================
# CLEAR SELECTION
# =========================
def clear_poster_selection():

    global selected_poster
    global selected_frame

    selected_poster = None

    if selected_frame:

        selected_frame.config(
            highlightbackground=BORDER,
            highlightthickness=1
        )

    selected_frame = None

    selected_poster_label.config(
        text="No poster selected"
    )

    preview_label.config(
        image="",
        text="No Poster Selected"
    )

    preview_filename.config(
        text=""
    )

# =========================
# UPLOAD POSTER
# =========================
def upload_new_poster():

    file_path = filedialog.askopenfilename(

        filetypes=[
            ("Image Files", "*.png *.jpg *.jpeg")
        ]

    )

    if not file_path:
        return

    posters_folder = "posters"

    if not os.path.exists(posters_folder):

        os.makedirs(posters_folder)

    filename = os.path.basename(file_path)

    destination = os.path.join(
        posters_folder,
        filename
    )

    shutil.copy(
        file_path,
        destination
    )

    log_message(
        f"Uploaded new poster: {filename}"
    )

    refresh_gallery()

# =========================
# DELETE POSTER
# =========================
def delete_poster(path):

    confirm = messagebox.askyesno(

        "Delete Poster",

        f"Delete {os.path.basename(path)} ?"

    )

    if not confirm:
        return

    os.remove(path)

    clear_poster_selection()

    refresh_gallery()

# =========================
# RIGHT CLICK MENU
# =========================
def show_context_menu(event, path):

    menu = tk.Menu(
        root,
        tearoff=0
    )

    menu.add_command(

        label="Delete Poster",

        command=lambda:
        delete_poster(path)

    )

    menu.tk_popup(
        event.x_root,
        event.y_root
    )

# =========================
# REFRESH GALLERY
# =========================
def refresh_gallery():

    for widget in scrollable_frame.winfo_children():

        widget.destroy()

    poster_images.clear()

    load_posters()

# =========================
# LOAD POSTERS
# =========================
def load_posters():

    posters_folder = "posters"

    if not os.path.exists(posters_folder):
        return

    poster_files = [

        f for f in os.listdir(posters_folder)

        if f.lower().endswith(
            (
                ".png",
                ".jpg",
                ".jpeg"
            )
        )
    ]

    row = 0
    col = 0

    for poster in poster_files:

        path = os.path.join(
            posters_folder,
            poster
        )

        try:

            img = Image.open(path)

            img.thumbnail((180, 180))

            photo = ImageTk.PhotoImage(img)

            poster_images.append(photo)

            frame = tk.Frame(
                scrollable_frame,
                bg=SURFACE_ALT,
                bd=0,
                relief="flat",
                highlightbackground=BORDER,
                highlightthickness=1
            )

            frame.grid(
                row=row,
                column=col,
                padx=15,
                pady=15
            )

            btn = tk.Button(
                frame,
                image=photo,
                bd=0,
                bg=SURFACE_ALT,
                activebackground=SURFACE_ALT,
                cursor="hand2",
                command=lambda p=path, f=frame:
                select_poster(p, f)
            )

            btn.pack()

            btn.bind(

                "<Button-3>",

                lambda e, p=path:
                show_context_menu(e, p)

            )

            label = tk.Label(
                frame,
                text=poster,
                bg=SURFACE_ALT,
                fg=TEXT,
                font=("Segoe UI", 9),
                wraplength=165
            )

            label.pack(pady=5)

            col += 1

            if col > 4:

                col = 0
                row += 1

        except Exception as e:

            print(e)

# =========================
# TOP CONTROL BAR
# =========================
poster_button_frame = tk.Frame(
    center_frame,
    bg=SURFACE
)

poster_button_frame.pack(
    pady=10,
    fill="x"
)

posting_button_frame = tk.Frame(
    poster_button_frame,
    bg=SURFACE
)

posting_button_frame.pack(
    side="left",
    padx=20
)

# START BUTTON
start_button = tk.Button(

    posting_button_frame,

    text="Start Posting",

    width=18,
    height=2,

    command=start_posting
)

start_button.pack(
    side="left",
    padx=10
)

style_button(start_button, PRIMARY, PRIMARY_HOVER)

# STOP BUTTON
stop_button = tk.Button(

    posting_button_frame,

    text="Stop",

    width=18,
    height=2,

    command=stop_posting
)

stop_button.pack(
    side="left",
    padx=10
)

style_button(stop_button, DANGER, DANGER_HOVER)

spacer = tk.Frame(
    poster_button_frame,
    bg=SURFACE,
    width=150
)

spacer.pack(side="left")

gallery_button_frame = tk.Frame(
    poster_button_frame,
    bg=SURFACE
)

gallery_button_frame.pack(
    side="left"
)

# Upload Button
upload_button = tk.Button(

    gallery_button_frame,

    text="Upload Poster",

    command=upload_new_poster
)

upload_button.pack(
    side="left",
    padx=10
)

style_button(upload_button, SUCCESS, SUCCESS_HOVER)

# Clear Button
clear_button = tk.Button(

    gallery_button_frame,

    text="Clear",

    command=clear_poster_selection
)

clear_button.pack(
    side="left",
    padx=10
)

style_button(clear_button, "#64748b", "#475569")

# Refresh Button
refresh_button = tk.Button(

    gallery_button_frame,

    text="Refresh",

    command=refresh_gallery
)

refresh_button.pack(
    side="left",
    padx=10
)

style_button(refresh_button, PRIMARY, PRIMARY_HOVER)

# =========================
# POSTER TITLE
# =========================
poster_title = tk.Label(
    center_frame,
    text="Select Poster",
    font=("Segoe UI", 18, "bold"),
    bg=SURFACE,
    fg=TEXT
)

poster_title.pack(pady=10)

# =========================
# MAIN CONTENT AREA
# =========================
content_frame = tk.Frame(
    center_frame,
    bg=SURFACE
)

content_frame.pack(
    fill="both",
    expand=True
)

# =========================
# GALLERY AREA
# =========================
poster_frame = tk.Frame(
    content_frame,
    bg=SURFACE
)

poster_frame.pack(
    side="left",
    fill="both",
    expand=True
)

# =========================
# CANVAS
# =========================
canvas = tk.Canvas(
    poster_frame,
    bg=SURFACE,
    highlightthickness=0
)

scrollbar = ttk.Scrollbar(
    poster_frame,
    orient="vertical",
    command=canvas.yview
)

scrollable_frame = tk.Frame(
    canvas,
    bg=SURFACE
)

scrollable_frame.bind(
    "<Configure>",
    lambda e: canvas.configure(
        scrollregion=canvas.bbox("all")
    )
)

canvas.create_window(
    (0, 0),
    window=scrollable_frame,
    anchor="nw"
)

canvas.configure(
    yscrollcommand=scrollbar.set
)

canvas.pack(
    side="left",
    fill="both",
    expand=True
)

scrollbar.pack(
    side="right",
    fill="y"
)

# =========================
# PREVIEW SIDE PANEL
# =========================
preview_side_frame = tk.Frame(
    content_frame,
    bg=SURFACE_ALT,
    width=350
)

preview_side_frame.pack(
    side="right",
    fill="y",
    padx=(15, 5)
)

preview_side_frame.pack_propagate(False)

# =========================
# PREVIEW TITLE
# =========================
preview_title = tk.Label(
    preview_side_frame,
    text="Poster Preview",
    font=("Segoe UI", 16, "bold"),
    bg=SURFACE_ALT,
    fg=TEXT
)

preview_title.pack(pady=10)

# =========================
# PREVIEW IMAGE
# =========================
preview_label = tk.Label(
    preview_side_frame,
    text="No Poster Selected",
    bg="#e8eef6",
    fg=MUTED,
    bd=0,
    relief="flat",
    font=FONT_BODY,
    width=350,
    height=500
)

preview_label.pack(
    padx=10,
    pady=10
)

# =========================
# PREVIEW FILE NAME
# =========================
preview_filename = tk.Label(
    preview_side_frame,
    text="",
    font=FONT_BUTTON,
    bg=SURFACE_ALT,
    fg=TEXT,
    wraplength=300
)

preview_filename.pack(pady=10)

# =========================
# INITIAL LOAD
# =========================
load_posters()

clean_duplicate_groups()

update_group_count()

auto_refresh_group_count()

# =========================
# RUN GUI
# =========================
root.mainloop()
