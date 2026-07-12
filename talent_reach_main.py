from runtime_paths import configure_tcl_tk_paths

configure_tcl_tk_paths()

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import os
import json
import re
import subprocess
import threading
import time
import shutil
from datetime import datetime

from fb_engine import (
    start_facebook_posting,
    stop_facebook_posting
)
from app_paths import (
    APP_DIR,
    USER_DATA_DIR,
    data_file,
    ensure_user_data,
    logs_dir,
    posters_dir
)
from error_report import create_error_report
from update_manager import check_for_update, download_update_installer
from version import APP_VERSION

ensure_user_data()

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


def copy_text_to_clipboard(text):
    root.clipboard_clear()
    root.clipboard_append(text)


def show_error_report(title, error, context, extra_details=None):
    report = create_error_report(
        error,
        context,
        extra_details
    )

    show_saved_error_report(
        title,
        error,
        report
    )

    return report


def show_saved_error_report(title, error, report):
    try:
        copy_text_to_clipboard(report["text"])
    except Exception:
        pass

    message = (
        f"{error}\n\n"
        f"Error Code: {report['code']}\n"
        f"Saved Report: {report['path']}\n\n"
        f"Report Status: {format_report_submission_status(report)}\n\n"
        "The report has been copied. Please send this code/report to support."
    )

    messagebox.showerror(
        title,
        message
    )


def open_support_report():
    report = create_error_report(
        None,
        "Manual support request",
        submit=False
    )

    try:
        copy_text_to_clipboard(report["text"])
    except Exception:
        pass

    messagebox.showinfo(
        "Support Report",
        f"Support Code: {report['code']}\n"
        f"Saved Report: {report['path']}\n\n"
        f"Report Status: {format_report_submission_status(report)}\n\n"
        "The support report has been copied. Send it to support with your issue details."
    )


def format_report_submission_status(report):
    if report.get("submitted"):
        return "Sent to support successfully."

    message = report.get("submission_message", "")

    if message:
        return f"Saved locally. {message}"

    return "Saved locally."


def safe_log(message):
    if "log_message" in globals():
        root.after(
            0,
            lambda: log_message(message)
        )
    else:
        print(message)


def ask_to_download_update(update_info):
    notes = update_info.get("release_notes", "").strip()

    if len(notes) > 500:
        notes = notes[:500].rstrip() + "..."

    message = (
        f"Current version: {update_info['current_version']}\n"
        f"Latest version: {update_info['latest_version']}\n\n"
        "A new Talent Reach update is available.\n\n"
    )

    if notes:
        message += f"Release notes:\n{notes}\n\n"

    message += "Do you want to download and run the installer now?"

    if messagebox.askyesno("Update Available", message):
        download_update_from_ui(update_info)


def download_update_from_ui(update_info):
    def worker():
        try:
            safe_log("Downloading update installer...")

            def progress(downloaded, total_size):
                percent = int((downloaded / total_size) * 100)
                safe_log(f"Update download progress: {percent}%")

            installer_path = download_update_installer(
                update_info,
                progress
            )

            safe_log(f"Update downloaded: {installer_path}")

            root.after(
                0,
                lambda: messagebox.showinfo(
                    "Update Downloaded",
                    "The update installer has been downloaded and will open now. "
                    "Close Talent Reach before completing the installer."
                )
            )

            os.startfile(installer_path)

        except Exception as e:
            root.after(
                0,
                lambda: show_error_report(
                    "Update Download Error",
                    e,
                    "Downloading update installer"
                )
            )

    threading.Thread(
        target=worker,
        daemon=True
    ).start()


def check_updates_from_ui(silent=False):
    def worker():
        try:
            safe_log("Checking for updates...")
            update_info = check_for_update()

            if update_info["is_newer"]:
                root.after(
                    0,
                    lambda: ask_to_download_update(update_info)
                )
                return

            safe_log("Talent Reach is up to date.")

            if not silent:
                root.after(
                    0,
                    lambda: messagebox.showinfo(
                        "No Update Available",
                        f"Talent Reach is up to date.\nCurrent version: {APP_VERSION}"
                    )
                )

        except Exception as e:
            safe_log(f"Update check failed: {e}")

            if not silent:
                root.after(
                    0,
                    lambda: show_error_report(
                        "Update Check Error",
                        e,
                        "Checking GitHub release updates"
                    )
                )

    threading.Thread(
        target=worker,
        daemon=True
    ).start()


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


def create_sidebar_section(parent, title):
    section = tk.Frame(
        parent,
        bg=SURFACE,
        highlightbackground=BORDER,
        highlightthickness=1
    )

    section.pack(
        fill="x",
        padx=18,
        pady=(8, 10)
    )

    header = tk.Label(
        section,
        text=title,
        font=FONT_SECTION,
        bg=SURFACE,
        fg=TEXT
    )

    header.pack(
        anchor="w",
        padx=14,
        pady=(12, 8)
    )

    return section


def pack_sidebar_button(button):
    button.pack(
        side="left",
        fill="x",
        expand=True,
        padx=4,
        pady=4
    )

    return button

# =========================
# GLOBAL VARIABLES
# =========================
selected_poster = None
selected_frame = None
preview_photo = None
posting_running = False
current_campaign_report = None

poster_images = []

APP_STATE_FILE = data_file("app_state.json")
GROUPS_FILE = data_file("groups.txt")
SETTINGS_FILE = data_file("settings.py")
OCR_TEMP_FILE = data_file("_ocr_input.png")

DEFAULT_CAPTION = """Hiring Alert - Ahmedabad

Freshers can apply
Immediate joining

DM or WhatsApp: 6354152448

#AhmedabadJobs #HiringNow"""


def count_groups_for_report():
    if not os.path.exists(GROUPS_FILE):
        return 0

    with open(GROUPS_FILE, "r") as file:
        return len(
            [
                line.strip()
                for line in file.readlines()
                if line.strip()
            ]
        )


def start_campaign_report(post_type_name, caption_text, poster_path):
    global current_campaign_report

    current_campaign_report = {
        "post_type": post_type_name,
        "poster": poster_path or "",
        "caption_length": len(caption_text or ""),
        "total_groups": count_groups_for_report(),
        "attempted": 0,
        "posted": 0,
        "failed": 0,
        "skipped": 0,
        "started_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "started_timestamp": time.time(),
        "stopped": False,
        "current_group": "",
        "posted_groups": [],
        "failed_groups": [],
        "skipped_groups": []
    }


def record_campaign_log(message):
    if not current_campaign_report:
        return

    text = str(message)
    lower_text = text.lower()

    if lower_text.startswith("opening group:"):
        group = text.split(":", 1)[1].strip()
        current_campaign_report["current_group"] = group
        current_campaign_report["attempted"] += 1
        return

    if lower_text.startswith("skipped due to cooldown:"):
        group = text.split(":", 1)[1].strip()
        current_campaign_report["skipped"] += 1
        current_campaign_report["skipped_groups"].append(group)
        return

    failure_markers = [
        "create post not found",
        "post button not found",
        "image upload input not found",
        "error:"
    ]

    if any(marker in lower_text for marker in failure_markers):
        current_campaign_report["failed"] += 1
        group = current_campaign_report.get("current_group") or text
        current_campaign_report["failed_groups"].append(group)
        return

    if "post uploaded" in lower_text:
        current_campaign_report["posted"] += 1
        group = current_campaign_report.get("current_group")

        if group:
            current_campaign_report["posted_groups"].append(group)
        return

    if "automation stopped" in lower_text or "stop requested" in lower_text:
        current_campaign_report["stopped"] = True


def save_campaign_report(report):
    os.makedirs(logs_dir(), exist_ok=True)
    filename = f"posting_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    path = os.path.join(logs_dir(), filename)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    return path


def load_posting_reports():
    reports = []

    if not os.path.isdir(logs_dir()):
        return reports

    for filename in os.listdir(logs_dir()):
        if not filename.startswith("posting_report_") or not filename.endswith(".json"):
            continue

        path = os.path.join(logs_dir(), filename)

        try:
            with open(path, "r", encoding="utf-8") as file:
                report = json.load(file)

            report["report_path"] = path
            report["report_file"] = filename
            reports.append(report)

        except Exception:
            pass

    reports.sort(
        key=lambda item: item.get("finished_at") or item.get("started_at") or "",
        reverse=True
    )

    return reports


def format_report_date(report):
    return report.get("finished_at") or report.get("started_at") or "Unknown"


def split_report_datetime(report):
    report_datetime = format_report_date(report)

    if " " not in report_datetime:
        return report_datetime, ""

    report_date, report_time = report_datetime.split(" ", 1)
    return report_date, report_time


def open_posting_reports_window():
    reports_window = tk.Toplevel(root)
    reports_window.title("Posting Reports")
    reports_window.geometry("980x680")
    reports_window.minsize(860, 600)
    reports_window.configure(bg=APP_BG)

    title = tk.Label(
        reports_window,
        text="Posting Reports",
        font=("Segoe UI", 18, "bold"),
        bg=APP_BG,
        fg=TEXT
    )

    title.pack(
        anchor="w",
        padx=22,
        pady=(18, 8)
    )

    body = tk.Frame(
        reports_window,
        bg=APP_BG
    )

    body.pack(
        fill="both",
        expand=True,
        padx=20,
        pady=(0, 14)
    )

    list_frame = tk.Frame(
        body,
        bg=APP_BG
    )

    list_frame.pack(
        side="left",
        fill="both",
        expand=True
    )

    detail_frame = tk.Frame(
        body,
        bg=APP_BG
    )

    detail_frame.pack(
        side="left",
        fill="both",
        expand=True,
        padx=(16, 0)
    )

    columns = (
        "date",
        "time",
        "status",
        "total",
        "posted",
        "failed",
        "skipped",
        "success"
    )

    report_tree = ttk.Treeview(
        list_frame,
        columns=columns,
        show="headings",
        height=18
    )

    column_settings = {
        "date": ("Date", 105),
        "time": ("Time", 90),
        "status": ("Status", 80),
        "total": ("Total", 60),
        "posted": ("Posted", 70),
        "failed": ("Failed", 65),
        "skipped": ("Skipped", 70),
        "success": ("Success", 75)
    }

    for key, (heading, width) in column_settings.items():
        report_tree.heading(key, text=heading)
        report_tree.column(key, width=width, anchor="center")

    report_tree.pack(
        side="left",
        fill="both",
        expand=True
    )

    tree_scroll = tk.Scrollbar(
        list_frame,
        orient="vertical",
        command=report_tree.yview
    )

    tree_scroll.pack(
        side="right",
        fill="y"
    )

    report_tree.config(yscrollcommand=tree_scroll.set)

    detail_label = tk.Label(
        detail_frame,
        text="Report Details",
        font=FONT_SECTION,
        bg=APP_BG,
        fg=TEXT
    )

    detail_label.pack(
        anchor="w",
        pady=(0, 8)
    )

    detail_text = tk.Text(
        detail_frame,
        width=44,
        wrap="word"
    )

    detail_text.pack(
        fill="both",
        expand=True
    )

    style_textbox(detail_text, SURFACE, TEXT)

    reports_by_id = {}

    def report_status(report):
        return "Stopped" if report.get("stopped") else "Completed"

    def build_detail_text(report):
        report_date, report_time = split_report_datetime(report)

        lines = [
            f"Date: {report_date}",
            f"Time: {report_time}",
            f"Status: {report_status(report)}",
            f"Post Type: {report.get('post_type', '')}",
            f"Poster: {os.path.basename(report.get('poster', '')) if report.get('poster') else ''}",
            "",
            f"Total Groups: {report.get('total_groups', 0)}",
            f"Attempted/Open Groups: {report.get('attempted', 0)}",
            f"Total Posted: {report.get('posted', 0)}",
            f"Failed: {report.get('failed', 0)}",
            f"Skipped: {report.get('skipped', 0)}",
            f"Success: {report.get('success_percentage', 0)}%",
            f"Duration: {report.get('duration_seconds', 0)} seconds",
            "",
            "Posted Groups:"
        ]

        posted_groups = report.get("posted_groups", [])
        lines.extend(posted_groups if posted_groups else ["None"])
        lines.append("")
        lines.append("Failed Groups:")
        failed_groups = report.get("failed_groups", [])
        lines.extend(failed_groups if failed_groups else ["None"])
        lines.append("")
        lines.append("Skipped Groups:")
        skipped_groups = report.get("skipped_groups", [])
        lines.extend(skipped_groups if skipped_groups else ["None"])
        lines.append("")
        lines.append(f"Saved File: {report.get('report_path', '')}")

        return "\n".join(lines)

    def refresh_reports():
        report_tree.delete(*report_tree.get_children())
        reports_by_id.clear()
        reports = load_posting_reports()

        for report in reports:
            report_date, report_time = split_report_datetime(report)

            row_id = report_tree.insert(
                "",
                "end",
                values=(
                    report_date,
                    report_time,
                    report_status(report),
                    report.get("total_groups", 0),
                    report.get("posted", 0),
                    report.get("failed", 0),
                    report.get("skipped", 0),
                    f"{report.get('success_percentage', 0)}%"
                )
            )
            reports_by_id[row_id] = report

        detail_text.delete("1.0", tk.END)

        if reports:
            first_id = report_tree.get_children()[0]
            report_tree.selection_set(first_id)
            show_selected_report()
        else:
            detail_text.insert("1.0", "No posting reports found yet.")

    def show_selected_report(event=None):
        selected = report_tree.selection()

        if not selected:
            return

        report = reports_by_id.get(selected[0])

        if not report:
            return

        detail_text.delete("1.0", tk.END)
        detail_text.insert("1.0", build_detail_text(report))

    def copy_selected_report():
        selected = report_tree.selection()

        if not selected:
            messagebox.showinfo(
                "Posting Reports",
                "Please select a report first."
            )
            return

        report = reports_by_id.get(selected[0])

        if not report:
            return

        copy_text_to_clipboard(build_detail_text(report))
        messagebox.showinfo(
            "Posting Reports",
            "Report details copied."
        )

    report_tree.bind(
        "<<TreeviewSelect>>",
        show_selected_report
    )

    button_row = tk.Frame(
        reports_window,
        bg=APP_BG
    )

    button_row.pack(
        pady=(0, 18)
    )

    refresh_button = tk.Button(
        button_row,
        text="Refresh",
        command=refresh_reports
    )

    refresh_button.pack(
        side="left",
        padx=8
    )

    style_button(refresh_button, PRIMARY, PRIMARY_HOVER)

    copy_button = tk.Button(
        button_row,
        text="Copy Report",
        command=copy_selected_report
    )

    copy_button.pack(
        side="left",
        padx=8
    )

    style_button(copy_button, "#64748b", "#475569")

    close_button = tk.Button(
        button_row,
        text="Close",
        command=reports_window.destroy
    )

    close_button.pack(
        side="left",
        padx=8
    )

    style_button(close_button, "#475569", "#334155")

    refresh_reports()


def build_campaign_report_message(report, report_path=None, live=False):
    duration_seconds = int(time.time() - report["started_timestamp"])
    minutes = duration_seconds // 60
    seconds = duration_seconds % 60
    completed = report["posted"] + report["failed"]
    success_percentage = round(
        (report["posted"] / completed) * 100,
        2
    ) if completed else 0
    status = "Stopping" if live else ("Stopped" if report["stopped"] else "Completed")
    pending = max(
        report["total_groups"] - report["attempted"] - report["skipped"],
        0
    )

    message = (
        f"Status: {status}\n"
        f"Total Groups: {report['total_groups']}\n"
        f"Attempted/Open Groups: {report['attempted']}\n"
        f"Total Posted: {report['posted']}\n"
        f"Failed: {report['failed']}\n"
        f"Skipped: {report['skipped']}\n"
        f"Remaining: {pending}\n"
        f"Success: {success_percentage}%\n"
        f"Time Taken: {minutes}m {seconds}s"
    )

    if report_path:
        message += f"\n\nSaved Report: {report_path}"

    return message


def update_dashboard_report_summary(status=None, report=None):
    report = report or current_campaign_report

    if status and "dashboard_status_label" in globals():
        dashboard_status_label.config(text=f"Status: {status}")

    if "dashboard_report_label" not in globals():
        return

    if report:
        dashboard_report_label.config(
            text=(
                f"Posted: {report.get('posted', 0)} | "
                f"Failed: {report.get('failed', 0)} | "
                f"Skipped: {report.get('skipped', 0)}"
            )
        )


def show_current_campaign_report():
    if not current_campaign_report:
        messagebox.showinfo(
            "Posting Report",
            "No active posting report is available yet."
        )
        return

    current_campaign_report["stopped"] = True

    messagebox.showinfo(
        "Posting Report",
        build_campaign_report_message(
            current_campaign_report,
            live=True
        )
    )


def finish_campaign_report():
    global current_campaign_report

    if not current_campaign_report:
        return

    report = current_campaign_report
    report["finished_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report["duration_seconds"] = int(time.time() - report["started_timestamp"])
    completed = report["posted"] + report["failed"]
    report["success_percentage"] = round(
        (report["posted"] / completed) * 100,
        2
    ) if completed else 0
    report_path = save_campaign_report(report)
    report["report_path"] = report_path
    current_campaign_report = None
    update_dashboard_report_summary("Ready", report)

    message = build_campaign_report_message(
        report,
        report_path=report_path
    )

    messagebox.showinfo(
        "Posting Report",
        message
    )


def load_app_state():
    if not os.path.exists(APP_STATE_FILE):
        return {}

    try:
        with open(APP_STATE_FILE, "r") as file:
            return json.load(file)

    except Exception:
        return {}


def save_app_state(state):
    try:
        with open(APP_STATE_FILE, "w") as file:
            json.dump(state, file, indent=4)

    except Exception as e:
        if "log_message" in globals():
            log_message(f"Could not save app state: {e}")
        else:
            print(f"Could not save app state: {e}")


def load_last_caption():
    state = load_app_state()
    return state.get("last_caption", DEFAULT_CAPTION)


def save_last_caption(caption_text):
    state = load_app_state()
    state["last_caption"] = caption_text
    save_app_state(state)


def poster_keywords_from_path(path):
    if not path:
        return "Hiring Opportunity"

    name = os.path.splitext(os.path.basename(path))[0]
    name = re.sub(r"\bwhatsapp\b|\bimage\b|\bat\b|\bpm\b|\bam\b", " ", name, flags=re.I)
    name = re.sub(r"\d{2,4}[-_. ]\d{1,2}[-_. ]\d{1,4}", " ", name)
    name = re.sub(r"\d{1,2}[-_. ]\d{1,2}[-_. ]\d{1,2}", " ", name)
    name = re.sub(r"[^A-Za-z0-9]+", " ", name).strip()

    if not name:
        return "Hiring Opportunity"

    return " ".join(word.capitalize() for word in name.split())


def extract_contact(text):
    mobile_match = re.search(
        r"(?:\+91[\s-]?)?([6-9]\d[\d\s-]{7,}\d)",
        text
    )

    if mobile_match:
        digits = re.sub(r"\D", "", mobile_match.group(1))

        if len(digits) >= 10:
            return digits[-10:]

    match = re.search(r"(\+?\d[\d\s-]{8,}\d)", text)

    if not match:
        return "6354152448"

    return re.sub(r"\s+", "", match.group(1))


def extract_location(text, fallback="Ahmedabad"):
    known_locations = [
        "Ahmedabad",
        "Gandhinagar",
        "Surat",
        "Vadodara",
        "Rajkot",
        "Mumbai",
        "Pune",
        "Delhi"
    ]

    for location in known_locations:
        if re.search(rf"\b{re.escape(location)}\b", text, re.I):
            return location

    return fallback


def find_tesseract_executable():
    candidates = [
        "tesseract",
        os.path.join(APP_DIR, "tesseract", "tesseract.exe"),
        os.path.join(APP_DIR, "_internal", "tesseract", "tesseract.exe"),
        os.path.join(USER_DATA_DIR, "tesseract", "tesseract.exe"),
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"
    ]

    for candidate in candidates:
        resolved = shutil.which(candidate)

        if resolved:
            return resolved

        if os.path.exists(candidate):
            return candidate

    return None


def prepare_image_for_ocr(image_path):
    image = Image.open(image_path)
    image = image.convert("L")

    width, height = image.size
    scale = max(2, min(4, 1800 // max(width, 1)))
    image = image.resize(
        (width * scale, height * scale),
        Image.Resampling.LANCZOS
    )

    image = image.point(lambda pixel: 255 if pixel > 165 else 0)
    temp_path = os.path.abspath(OCR_TEMP_FILE)
    image.save(temp_path)

    return temp_path


def extract_text_from_poster(image_path):
    tesseract_path = find_tesseract_executable()

    if not tesseract_path:
        return "", "Tesseract OCR is not installed."

    temp_path = None

    try:
        temp_path = prepare_image_for_ocr(image_path)

        result = subprocess.run(
            [
                tesseract_path,
                temp_path,
                "stdout",
                "-l",
                "eng",
                "--psm",
                "6"
            ],
            capture_output=True,
            text=True,
            timeout=30
        )

        if result.returncode != 0:
            return "", result.stderr.strip() or "OCR failed."

        text = result.stdout.strip()
        text = clean_ocr_text(text)

        if not text:
            return "", "OCR did not find readable text."

        return text, ""

    except Exception as e:
        return "", str(e)

    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass


def clean_ocr_text(text):
    replacements = {
        "Â©": " ",
        "Â®": " ",
        "Â": " ",
        "©": " ",
        "®": " ",
        "|": " ",
        "•": " ",
        "¢": " ",
        "€": " ",
        "™": " "
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r"\s+([,./:-])", r"\1", text)
    text = re.sub(r"([,./:-])\s+", r"\1 ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def clean_detail_value(value):
    value = clean_ocr_text(value or "")
    value = re.sub(r"\b(REQUIREMENT|QUALIFICATION|SALARY|SHIFT|BENEFITS?)\b", " ", value, flags=re.I)
    value = re.sub(r"\s{2,}", " ", value).strip(" -:/")

    return value


def find_line_value(text, keywords):
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for index, line in enumerate(lines):
        lower_line = line.lower()

        if any(keyword in lower_line for keyword in keywords):
            if ":" in line:
                value = clean_detail_value(line.split(":", 1)[1])

                if value:
                    return value

            if index + 1 < len(lines):
                return clean_detail_value(lines[index + 1])

            return clean_detail_value(line)

    return ""


def extract_qualification(text):
    if re.search(r"12\s*th\s*pass", text, re.I) and re.search(r"any\s+graduate", text, re.I):
        return "12th Pass / Any Graduate"

    value = find_line_value(
        text,
        ["qualification", "eligible", "education"]
    )

    value = re.split(
        r"\b(requirement|excellent|communication|salary|shift|working|benefit)\b",
        value,
        flags=re.I
    )[0]

    return clean_detail_value(value)


def extract_requirement(text):
    if re.search(r"excellent\s+english\s+communication", text, re.I):
        return "Excellent English Communication"

    if re.search(r"english\s+communication", text, re.I):
        return "English Communication"

    value = find_line_value(
        text,
        ["requirement", "communication", "english"]
    )

    value = re.split(
        r"\b(qualification|salary|shift|working|benefit|12th|graduate)\b",
        value,
        flags=re.I
    )[0]

    return clean_detail_value(value)


def extract_working_days(text):
    if re.search(r"5\s*days?\s*working|5\s*days", text, re.I):
        return "5 Days Working"

    return clean_detail_value(
        find_line_value(
            text,
            ["working days", "days working"]
        )
    )


def extract_shift(text):
    if re.search(r"24\s*/\s*7.*rotational", text, re.I):
        return "24/7 Rotational Shift"

    if re.search(r"rotational\s+shift", text, re.I):
        return "Rotational Shift"

    return clean_detail_value(
        find_line_value(
            text,
            ["shift", "rotational", "timing"]
        )
    )


def extract_salary(text):
    salary_line = find_line_value(
        text,
        ["salary", "ctc", "package"]
    )

    if salary_line:
        match = re.search(
            r"(?:rs\.?|₹|inr)?\s*[\d,]{2,}(?:\s*[-–]\s*(?:rs\.?|₹|inr)?\s*[\d,]{2,})?",
            salary_line,
            re.I
        )

        if match:
            salary = match.group(0).strip()

            if len(re.sub(r"\D", "", salary)) >= 4:
                if not salary.startswith("₹") and "rs" not in salary.lower() and "inr" not in salary.lower():
                    salary = f"₹{salary}"

                return salary

    match = re.search(
        r"(?:rs\.?|₹|inr)\s*[\d,]{2,}(?:\s*[-–]\s*(?:rs\.?|₹|inr)?\s*[\d,]{2,})?",
        text,
        re.I
    )

    if not match:
        return ""

    salary = match.group(0).strip()

    if len(re.sub(r"\D", "", salary)) < 4:
        return ""

    if not salary.startswith("₹") and "rs" not in salary.lower() and "inr" not in salary.lower():
        salary = f"₹{salary}"

    return salary


def extract_role_from_ocr(text, fallback):
    role_patterns = [
        r"(international\s+chat\s+process)",
        r"(chat\s+process)",
        r"(customer\s+support)",
        r"(telecaller)",
        r"(sales\s+executive)",
        r"(back\s+office)",
        r"(data\s+entry)"
    ]

    for pattern in role_patterns:
        match = re.search(pattern, text, re.I)

        if match:
            return " ".join(
                word.capitalize()
                for word in match.group(1).split()
            )

    return fallback


def poster_details_from_ocr(ocr_text, fallback_role, current_caption):
    combined_text = f"{ocr_text}\n{current_caption}"

    details = {
        "role": extract_role_from_ocr(ocr_text, fallback_role),
        "location": extract_location(combined_text),
        "contact": extract_contact(combined_text),
        "salary": extract_salary(ocr_text),
        "qualification": extract_qualification(ocr_text),
        "requirement": extract_requirement(ocr_text),
        "working_days": extract_working_days(ocr_text),
        "shift": extract_shift(ocr_text),
        "benefits": []
    }

    benefit_keywords = [
        "accommodation",
        "travel",
        "reimbursement",
        "outstation",
        "benefits"
    ]

    for keyword in benefit_keywords:
        if re.search(rf"\b{re.escape(keyword)}\b", ocr_text, re.I):
            details["benefits"].append(keyword.capitalize())

    details["benefits"] = list(dict.fromkeys(details["benefits"]))

    return details


def build_caption_options():
    current_caption = writeup_text.get("1.0", tk.END).strip()
    poster_title_text = poster_keywords_from_path(selected_poster)
    ocr_text, ocr_error = extract_text_from_poster(selected_poster)
    details = poster_details_from_ocr(
        ocr_text,
        poster_title_text,
        current_caption
    )
    location = details["location"]
    contact = details["contact"]
    role = details["role"]
    salary = details["salary"]
    qualification = details["qualification"]
    requirement = details["requirement"]
    working_days = details["working_days"]
    shift = details["shift"]
    benefits = details["benefits"]

    if role.lower() in ["hiring opportunity", "poster"]:
        role = "Hiring Opportunity"

    detail_lines = [
        f"Role: {role}",
        f"Location: {location}"
    ]

    if salary:
        detail_lines.append(f"Salary: {salary}")

    if qualification:
        detail_lines.append(f"Qualification: {qualification}")

    if requirement:
        detail_lines.append(f"Requirement: {requirement}")

    if working_days:
        detail_lines.append(f"Working Days: {working_days}")

    if shift:
        detail_lines.append(f"Shift: {shift}")

    if benefits:
        detail_lines.append(f"Benefits: {', '.join(benefits)}")

    detail_block = "\n".join(detail_lines)
    human_detail_lines = [
        f"Role: {role}",
        f"Location: {location}"
    ]

    if salary:
        human_detail_lines.append(f"Salary: {salary}")

    if qualification:
        human_detail_lines.append(f"Eligibility: {qualification}")

    if requirement:
        human_detail_lines.append(f"Requirement: {requirement}")

    if working_days:
        human_detail_lines.append(working_days)

    if shift:
        human_detail_lines.append(shift)

    if benefits:
        human_detail_lines.append(f"Benefits: {', '.join(benefits)}")

    human_detail_block = "\n".join(human_detail_lines)
    ocr_label = "OCR Text" if ocr_text else "OCR Unavailable"
    ocr_caption = ocr_text if ocr_text else ocr_error

    return [
        (
            "Professional",
            f"""Hiring Alert - {location}

We are hiring for {role}.

{human_detail_block}

Call/WhatsApp: {contact}

#Hiring #Jobs #AhmedabadJobs #CareerOpportunity"""
        ),
        (
            "Short",
            f"""Hiring Now - {location}

{detail_block}

Contact: {contact}

#HiringNow #Jobs #Ahmedabad"""
        ),
        (
            "Friendly",
            f"""Looking for a new job opportunity?

We are hiring for {role} in {location}.

{detail_block}

DM or WhatsApp: {contact}

#JobOpening #FreshersJobs #AhmedabadJobs"""
        ),
        (
            "Urgent",
            f"""Urgent Hiring - {location}

{detail_block}
Limited openings available

Call/WhatsApp: {contact}

#UrgentHiring #HiringNow #Jobs"""
        ),
        (
            "Symbols",
            f"""Hiring Alert - {location}

{detail_block}

Phone/WhatsApp: {contact}

#AhmedabadJobs #HiringNow #FreshersJobs"""
        ),
        (
            ocr_label,
            ocr_caption
        )
    ]

# =========================
# SETTINGS FUNCTIONS
# =========================
def load_settings():

    settings = {}

    if not os.path.exists(SETTINGS_FILE):
        return settings

    with open(SETTINGS_FILE, "r") as file:

        lines = file.readlines()

    for line in lines:

        if "=" in line and not line.strip().startswith("#"):

            parts = line.split("=", 1)

            if len(parts) >= 2:

                key = parts[0].strip()

                value = parts[1].strip()

                settings[key] = value.strip().strip('"').strip("'")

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
    group_wait,
    support_report_url="",
    update_github_repo="parthsol6353/Talent-Reach-Downloads"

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

SUPPORT_REPORT_WEBHOOK_URL = {support_report_url!r}
UPDATE_GITHUB_REPO = {update_github_repo!r}
'''

    with open(SETTINGS_FILE, "w") as file:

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

                numeric_settings["GROUP_LOAD_WAIT"],

                settings.get("SUPPORT_REPORT_WEBHOOK_URL", ""),

                settings.get("UPDATE_GITHUB_REPO", "parthsol6353/Talent-Reach-Downloads")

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

            show_error_report(
                "Settings Error",
                e,
                "Saving automation settings"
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
    width=460
)

left_frame.pack(
    side="left",
    fill="y",
    padx=10,
    pady=10
)

left_frame.pack_propagate(False)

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
    text=f"Social Hiring Campaign Manager\nVersion {APP_VERSION}",
    font=FONT_BODY,
    fg=MUTED,
    bg=SURFACE
)

subtitle_label.pack(pady=(0, 10))

# =========================
# SIDEBAR TABS
# =========================
sidebar_nav_frame = tk.Frame(
    left_frame,
    bg=SURFACE
)

sidebar_nav_frame.pack(
    fill="x",
    padx=14,
    pady=(0, 8)
)

sidebar_content_frame = tk.Frame(
    left_frame,
    bg=SURFACE
)

sidebar_content_frame.pack(
    fill="both",
    expand=True
)

sidebar_tabs = {}
sidebar_tab_buttons = {}


def show_sidebar_tab(tab_name):
    for frame in sidebar_tabs.values():
        frame.pack_forget()

    sidebar_tabs[tab_name].pack(
        fill="both",
        expand=True
    )

    for name, button in sidebar_tab_buttons.items():
        if name == tab_name:
            button.config(bg=PRIMARY, fg="white")
        else:
            button.config(bg=SURFACE_ALT, fg=TEXT)


def add_sidebar_tab(tab_name):
    button = tk.Button(
        sidebar_nav_frame,
        text=tab_name,
        command=lambda name=tab_name: show_sidebar_tab(name)
    )

    button.pack(
        fill="x",
        padx=0,
        pady=3
    )

    button.config(
        bg=SURFACE_ALT,
        fg=TEXT,
        activebackground="#e2e8f0",
        activeforeground=TEXT,
        relief="flat",
        bd=0,
        cursor="hand2",
        font=FONT_BUTTON,
        padx=12,
        pady=8,
        anchor="w"
    )

    sidebar_tab_buttons[tab_name] = button

    frame = tk.Frame(
        sidebar_content_frame,
        bg=SURFACE
    )

    sidebar_tabs[tab_name] = frame
    return frame


dashboard_tab = add_sidebar_tab("Dashboard")
post_setup_tab = add_sidebar_tab("Post")
groups_tab = add_sidebar_tab("Groups")
tools_tab = add_sidebar_tab("Tools")
logs_tab = add_sidebar_tab("Logs")

show_sidebar_tab("Dashboard")

# =========================
# DASHBOARD TAB
# =========================
dashboard_section = create_sidebar_section(dashboard_tab, "Dashboard")

dashboard_groups_label = tk.Label(
    dashboard_section,
    text="Total Groups: 0",
    font=FONT_BUTTON,
    bg=SURFACE,
    fg=PRIMARY
)

dashboard_groups_label.pack(
    anchor="w",
    padx=14,
    pady=(0, 8)
)

dashboard_poster_label = tk.Label(
    dashboard_section,
    text="Poster: Not selected",
    font=FONT_BODY,
    bg=SURFACE,
    fg=MUTED,
    wraplength=380,
    justify="left"
)

dashboard_poster_label.pack(
    anchor="w",
    padx=14,
    pady=(0, 8)
)

dashboard_status_label = tk.Label(
    dashboard_section,
    text="Status: Ready",
    font=FONT_BUTTON,
    bg=SURFACE,
    fg=SUCCESS
)

dashboard_status_label.pack(
    anchor="w",
    padx=14,
    pady=(0, 8)
)

dashboard_report_label = tk.Label(
    dashboard_section,
    text="Posted: 0 | Failed: 0 | Skipped: 0",
    font=FONT_BODY,
    bg=SURFACE,
    fg=MUTED,
    wraplength=380,
    justify="left"
)

dashboard_report_label.pack(
    anchor="w",
    padx=14,
    pady=(0, 12)
)

campaign_section = create_sidebar_section(dashboard_tab, "Campaign Control")

campaign_actions_frame = tk.Frame(
    campaign_section,
    bg=SURFACE
)

campaign_actions_frame.pack(
    fill="x",
    padx=10,
    pady=(0, 12)
)

post_setup_section = create_sidebar_section(post_setup_tab, "Post Setup")

post_type_row = tk.Frame(
    post_setup_section,
    bg=SURFACE
)

post_type_row.pack(
    fill="x",
    padx=14,
    pady=(0, 4)
)

# =========================
# POST TYPE LABEL
# =========================
post_type_label = tk.Label(
    post_type_row,
    text="Post Type",
    font=FONT_SECTION,
    bg=SURFACE,
    fg=TEXT
)

post_type_label.pack(
    side="left"
)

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
settings_button.pack_forget()
# =========================
# ABOUT WINDOW
# =========================
def show_about():

    messagebox.showinfo(

        "About Talent Reach",

        "Talent Reach\n\n"
        "Social Hiring Campaign Manager\n\n"
        f"Version {APP_VERSION}\n\n"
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
about_button.pack_forget()

support_button = tk.Button(

    post_type_row,

    text="SUPPORT",

    bg="#555555",
    fg="white",

    font=("Arial", 9, "bold"),

    command=open_support_report
)

support_button.pack(
    side="right",
    padx=(0, 5)
)

support_button.config(text="Support")
style_button(support_button, "#0f766e", "#115e59")
support_button.pack_forget()

update_button = tk.Button(

    post_type_row,

    text="UPDATE",

    bg="#555555",
    fg="white",

    font=("Arial", 9, "bold"),

    command=lambda: check_updates_from_ui(False)
)

update_button.pack(
    side="right",
    padx=(0, 5)
)

update_button.config(text="Update")
style_button(update_button, "#7c3aed", "#6d28d9")
update_button.pack_forget()

# =========================
# POST TYPE DROPDOWN
# =========================
post_type = ttk.Combobox(
    post_setup_section,
    values=[
        "Writeup Only",
        "Image + Caption"
    ],
    state="readonly",
    width=35
)

post_type.set("Image + Caption")

post_type.pack(
    fill="x",
    padx=14,
    pady=(0, 10)
)

# =========================
# WRITEUP BOX
# =========================
def open_caption_generator():
    if not selected_poster:
        messagebox.showerror(
            "Error",
            "Please select a poster first."
        )
        return

    caption_options = build_caption_options()

    generator_window = tk.Toplevel(root)
    generator_window.title("AI Caption Generator")
    generator_window.geometry("860x620")
    generator_window.minsize(760, 560)
    generator_window.configure(bg=APP_BG)

    title = tk.Label(
        generator_window,
        text="AI Caption Generator",
        font=("Segoe UI", 18, "bold"),
        bg=APP_BG,
        fg=TEXT
    )

    title.pack(
        anchor="w",
        padx=24,
        pady=(22, 4)
    )

    poster_label = tk.Label(
        generator_window,
        text=f"Poster: {os.path.basename(selected_poster)}",
        font=FONT_BODY,
        bg=APP_BG,
        fg=MUTED
    )

    poster_label.pack(
        anchor="w",
        padx=24,
        pady=(0, 14)
    )

    body_frame = tk.Frame(
        generator_window,
        bg=APP_BG
    )

    body_frame.pack(
        fill="both",
        expand=True,
        padx=24,
        pady=8
    )

    option_list = tk.Listbox(
        body_frame,
        width=22,
        font=FONT_BODY,
        bg=SURFACE,
        fg=TEXT,
        selectbackground=PRIMARY,
        selectforeground="white",
        relief="flat",
        highlightthickness=1,
        highlightbackground=BORDER,
        exportselection=False
    )

    option_list.pack(
        side="left",
        fill="y",
        padx=(0, 14)
    )

    preview_text = tk.Text(
        body_frame,
        height=18,
        wrap="word"
    )

    preview_text.pack(
        side="left",
        fill="both",
        expand=True
    )

    style_textbox(preview_text, SURFACE, TEXT)

    for label, _caption in caption_options:
        option_list.insert(tk.END, label)

    def show_selected_caption(event=None):
        selected = option_list.curselection()

        if not selected:
            return

        _label, caption = caption_options[selected[0]]
        preview_text.delete("1.0", tk.END)
        preview_text.insert("1.0", caption)

    def use_selected_caption():
        caption = preview_text.get("1.0", tk.END).strip()

        if not caption:
            messagebox.showerror(
                "Error",
                "Please select a caption option."
            )
            return

        writeup_text.delete("1.0", tk.END)
        writeup_text.insert("1.0", caption)
        save_last_caption(caption)
        log_message("AI caption added to caption box.")
        generator_window.destroy()

    option_list.bind(
        "<<ListboxSelect>>",
        show_selected_caption
    )

    button_row = tk.Frame(
        generator_window,
        bg=APP_BG
    )

    button_row.pack(
        pady=(8, 22)
    )

    use_button = tk.Button(
        button_row,
        text="Use Caption",
        command=use_selected_caption
    )

    use_button.pack(
        side="left",
        padx=8
    )

    style_button(use_button, PRIMARY, PRIMARY_HOVER)

    close_button = tk.Button(
        button_row,
        text="Close",
        command=generator_window.destroy
    )

    close_button.pack(
        side="left",
        padx=8
    )

    style_button(close_button, "#64748b", "#475569")

    option_list.selection_set(0)
    show_selected_caption()


writeup_header_frame = tk.Frame(
    post_setup_section,
    bg=SURFACE
)

writeup_header_frame.pack(
    fill="x",
    padx=14,
    pady=(20, 0)
)

writeup_label = tk.Label(
    writeup_header_frame,
    text="Writeup / Caption",
    font=FONT_SECTION,
    bg=SURFACE,
    fg=TEXT
)

writeup_label.pack(
    side="left",
    anchor="w",
)

generate_caption_button = tk.Button(
    writeup_header_frame,
    text="Generate Caption",
    command=open_caption_generator
)

generate_caption_button.pack(
    side="right"
)

style_button(generate_caption_button, "#7c3aed", "#6d28d9")

writeup_text = tk.Text(
    left_frame,
    height=7,
    width=45,
    font=("Arial", 11),
    wrap="word"
)

writeup_frame = tk.Frame(
    post_setup_section,
    bg=SURFACE
)

writeup_frame.pack(
    fill="x",
    padx=14,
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
    height=6,
    width=38,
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
    load_last_caption()
)

# =========================
# SELECTED POSTER LABEL
# =========================
selected_poster_label = tk.Label(
    post_setup_section,
    text="No poster selected",
    font=FONT_BUTTON,
    bg=SURFACE,
    fg=SUCCESS
)

selected_poster_label.pack(pady=(4, 12))

# =========================
# GROUP COUNT LABEL
# =========================
groups_section = create_sidebar_section(groups_tab, "Groups")

group_count_label = tk.Label(
    groups_section,
    text="Total Groups: 0",
    font=FONT_BUTTON,
    bg=SURFACE,
    fg=PRIMARY
)

group_count_label.pack(
    anchor="w",
    padx=14,
    pady=(0, 8)
)



# =========================
# GROUP LABEL
# =========================
group_label = tk.Label(
    groups_section,
    text="Facebook Group Link",
    font=FONT_SECTION,
    bg=SURFACE,
    fg=TEXT
)

group_label.pack(
    anchor="w",
    padx=14,
    pady=(0, 0)
)

# =========================
# GROUP INPUT FRAME
# =========================
group_input_frame = tk.Frame(
    groups_section,
    bg=SURFACE
)

group_input_frame.pack(
    padx=14,
    pady=(8, 12),
    fill="x"
)

# =========================
# GROUP PASTE BOX
# =========================
group_entry = tk.Text(
    group_input_frame,
    height=4,
    width=38,
    font=("Arial", 11),
    wrap="word"
)

group_entry.pack(
    fill="x"
)

style_textbox(group_entry)

group_button_frame = tk.Frame(
    groups_section,
    bg=SURFACE
)

group_button_frame.pack(
    fill="x",
    padx=10,
    pady=(0, 12)
)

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

        if not os.path.exists(GROUPS_FILE):
            return

        with open(GROUPS_FILE, "r") as file:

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

        with open(GROUPS_FILE, "r") as file:

            groups = [

                line.strip()
                for line in file.readlines()
                if line.strip()
            ]

        groups = [
            g for g in groups
            if g != group_link
        ]

        with open(GROUPS_FILE, "w") as file:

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

    if not os.path.exists(GROUPS_FILE):
        return

    with open(GROUPS_FILE, "r") as file:

        groups = [

            line.strip()
            for line in file.readlines()
            if line.strip()
        ]

    # Remove duplicates while keeping order
    unique_groups = list(dict.fromkeys(groups))

    with open(GROUPS_FILE, "w") as file:

        for group in unique_groups:

            file.write(group + "\n")

    removed_count = len(groups) - len(unique_groups)

    if removed_count > 0:

        log_message(
            f"Removed {removed_count} duplicate groups."
        )


def load_saved_groups():

    if not os.path.exists(GROUPS_FILE):
        return []

    with open(GROUPS_FILE, "r") as file:
        return [
            line.strip()
            for line in file.readlines()
            if line.strip()
        ]


def refresh_sidebar_group_list():

    if "sidebar_group_listbox" not in globals():
        return

    sidebar_group_listbox.delete(0, tk.END)

    for group in load_saved_groups():
        sidebar_group_listbox.insert(tk.END, group)


def update_group_count():

    if not os.path.exists(GROUPS_FILE):

        total_groups = 0

    else:

        groups = load_saved_groups()

        total_groups = len(groups)

    group_count_label.config(
        text=f"Total Groups: {total_groups}"
    )

    if "dashboard_groups_label" in globals():
        dashboard_groups_label.config(
            text=f"Total Groups: {total_groups}"
        )

    refresh_sidebar_group_list()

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

    group_link = group_entry.get("1.0", tk.END).strip()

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

    if not os.path.exists(GROUPS_FILE):

        open(GROUPS_FILE, "w").close()

    # Read existing groups
    with open(GROUPS_FILE, "r") as file:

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
    with open(GROUPS_FILE, "a") as file:

        file.write(group_link + "\n")

    update_group_count()

    log_message(
        f"Added group: {group_link}"
    )

    group_entry.delete("1.0", tk.END)

# =========================
# ADD GROUP BUTTON
# =========================
add_group_button = tk.Button(

    group_button_frame,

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

    group_button_frame,

    text="Manage",

    command=open_group_manager
)

manage_group_button.pack(
    side="left",
    padx=(10, 0)
)

style_button(manage_group_button, PRIMARY, PRIMARY_HOVER)

refresh_groups_button = tk.Button(

    group_button_frame,

    text="Refresh",

    command=refresh_sidebar_group_list
)

refresh_groups_button.pack(
    side="left",
    padx=(10, 0)
)

style_button(refresh_groups_button, "#64748b", "#475569")

group_list_label = tk.Label(
    groups_section,
    text="Saved Groups",
    font=FONT_SECTION,
    bg=SURFACE,
    fg=TEXT
)

group_list_label.pack(
    anchor="w",
    padx=14,
    pady=(4, 8)
)

group_list_frame = tk.Frame(
    groups_section,
    bg=SURFACE
)

group_list_frame.pack(
    fill="both",
    expand=True,
    padx=14,
    pady=(0, 12)
)

group_list_scroll = tk.Scrollbar(group_list_frame)

group_list_scroll.pack(
    side="right",
    fill="y"
)

sidebar_group_listbox = tk.Listbox(
    group_list_frame,
    font=("Segoe UI", 9),
    bg=SURFACE_ALT,
    fg=TEXT,
    relief="flat",
    highlightthickness=1,
    highlightbackground=BORDER,
    selectbackground=PRIMARY,
    selectforeground="white",
    height=10,
    yscrollcommand=group_list_scroll.set
)

sidebar_group_listbox.pack(
    side="left",
    fill="both",
    expand=True
)

group_list_scroll.config(
    command=sidebar_group_listbox.yview
)

# =========================
# TOOLS SECTION
# =========================
tools_section = create_sidebar_section(tools_tab, "Tools")

tools_row_primary = tk.Frame(
    tools_section,
    bg=SURFACE
)

tools_row_primary.pack(
    fill="x",
    padx=10,
    pady=(0, 4)
)

tools_row_secondary = tk.Frame(
    tools_section,
    bg=SURFACE
)

tools_row_secondary.pack(
    fill="x",
    padx=10,
    pady=(0, 12)
)

posting_reports_button = tk.Button(
    tools_row_primary,
    text="Reports",
    command=open_posting_reports_window
)

pack_sidebar_button(posting_reports_button)
style_button(posting_reports_button, "#0f766e", "#115e59")

update_tool_button = tk.Button(
    tools_row_primary,
    text="Update",
    command=lambda: check_updates_from_ui(False)
)

pack_sidebar_button(update_tool_button)
style_button(update_tool_button, "#7c3aed", "#6d28d9")

support_tool_button = tk.Button(
    tools_row_secondary,
    text="Support",
    command=open_support_report
)

pack_sidebar_button(support_tool_button)
style_button(support_tool_button, "#0f766e", "#115e59")

settings_tool_button = tk.Button(
    tools_row_secondary,
    text="Settings",
    command=open_settings_window
)

pack_sidebar_button(settings_tool_button)
style_button(settings_tool_button, INK, "#263244")

about_tool_button = tk.Button(
    tools_section,
    text="About",
    command=show_about
)

about_tool_button.pack(
    fill="x",
    padx=14,
    pady=(0, 12)
)

style_button(about_tool_button, "#475569", "#334155")

# =========================
# LOG PANEL
# =========================
logs_section = create_sidebar_section(logs_tab, "Live Logs")

log_label = tk.Label(
    logs_section,
    text="Recent activity",
    font=FONT_BODY,
    bg=SURFACE,
    fg=MUTED
)

log_label.pack(
    anchor="w",
    padx=14,
    pady=(0, 8)
)

log_box = tk.Text(
    logs_section,
    height=8,
    width=42,
    bg=LOG_BG,
    fg=LOG_FG,
    font=FONT_MONO,
    relief="flat",
    padx=10,
    pady=10,
    insertbackground=LOG_FG
)

log_box.pack(
    fill="x",
    padx=14,
    pady=(0, 14)
)

# =========================
# LOG FUNCTION
# =========================
def log_message(message):

    current_time = time.strftime("%H:%M:%S")
    record_campaign_log(message)
    update_dashboard_report_summary()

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

    save_last_caption(caption_text)

    if selected_post_type == "Image + Caption":

        if not selected_poster:

            messagebox.showerror(
                "Error",
                "Please select a poster."
            )

            return

    posting_running = True
    start_campaign_report(
        selected_post_type,
        caption_text,
        selected_poster
    )
    update_dashboard_report_summary("Posting")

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

        except Exception as e:

            report_details = {
                "post_type": selected_post_type,
                "selected_poster": selected_poster or "",
                "caption_length": len(caption_text)
            }

            report = create_error_report(
                e,
                "Posting automation",
                report_details
            )

            log_message(
                f"Automation error. Error Code: {report['code']}"
            )

            root.after(
                0,
                lambda: show_saved_error_report(
                    "Automation Error",
                    e,
                    report
                )
            )

        finally:

            posting_running = False
            root.after(
                0,
                finish_campaign_report
            )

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
    update_dashboard_report_summary("Stopping")

    if current_campaign_report:
        current_campaign_report["stopped"] = True
        log_message(
            f"Posting summary so far: total={current_campaign_report['total_groups']}, "
            f"posted={current_campaign_report['posted']}, "
            f"failed={current_campaign_report['failed']}, "
            f"skipped={current_campaign_report['skipped']}"
        )
        show_current_campaign_report()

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

    if "dashboard_poster_label" in globals():
        dashboard_poster_label.config(
            text=f"Poster: {filename}"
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

    if "dashboard_poster_label" in globals():
        dashboard_poster_label.config(
            text="Poster: Not selected"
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

    posters_folder = posters_dir()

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

    posters_folder = posters_dir()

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

posting_button_frame = campaign_actions_frame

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
    fill="x",
    expand=True,
    padx=4,
    pady=4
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
    fill="x",
    expand=True,
    padx=4,
    pady=4
)

style_button(stop_button, DANGER, DANGER_HOVER)

gallery_button_frame = tk.Frame(
    poster_button_frame,
    bg=SURFACE
)

gallery_button_frame.pack(
    side="right",
    padx=20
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

root.after(
    2500,
    lambda: check_updates_from_ui(True)
)

# =========================
# RUN GUI
# =========================
root.mainloop()
