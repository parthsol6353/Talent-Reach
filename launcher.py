from runtime_paths import configure_tcl_tk_paths

configure_tcl_tk_paths()

import tkinter as tk
from tkinter import messagebox
import pandas as pd
import time
from datetime import datetime
from error_report import create_error_report

CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vQoK_1WOIR2MnFYlDGwyNXH9bXUC3UPPmrGUHWBtQpziRIEUoM5NDSC-NV5N9ZF377QHe7F1RDwDNpu/pub?output=csv"

APP_BG = "#eef2f6"
SURFACE = "#ffffff"
SURFACE_ALT = "#f7f9fc"
BORDER = "#d8e0ea"
TEXT = "#172033"
MUTED = "#64748b"
PRIMARY = "#2563eb"
PRIMARY_HOVER = "#1d4ed8"


def style_button(button):
    button.config(
        bg=PRIMARY,
        fg="white",
        activebackground=PRIMARY_HOVER,
        activeforeground="white",
        relief="flat",
        bd=0,
        cursor="hand2",
        font=("Segoe UI", 10, "bold"),
        padx=18,
        pady=8
    )

    button.bind(
        "<Enter>",
        lambda event: button.config(bg=PRIMARY_HOVER)
    )

    button.bind(
        "<Leave>",
        lambda event: button.config(bg=PRIMARY)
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
        font=("Segoe UI", 10)
    )


def login():

    username = username_entry.get().strip()
    password = password_entry.get().strip()

    try:

        df = pd.read_csv(
            f"{CSV_URL}&t={int(time.time())}"
        )
        print("\nUsers loaded from Google Sheet:")
        print(df)

        user = df[
            (df["Username"] == username)
            & (df["Password"] == password)
        ]

        if len(user) == 0:
            messagebox.showerror(
                "Login Failed",
                "Invalid Username or Password"
            )
            return

        status = str(
            user.iloc[0]["Status"]
        ).strip()

        expiry = str(
            user.iloc[0]["Expiry"]
        ).strip()

        if status != "Active":

            messagebox.showerror(
                "Access Denied",
                "User is inactive"
            )
            return

        expiry_date = datetime.strptime(
            expiry,
            "%Y-%m-%d"
        )

        if expiry_date.date() < datetime.now().date():

            messagebox.showerror(
                "Access Denied",
                "License expired"
            )
            return

        login_root.destroy()

        import talent_reach_main

    except Exception as e:

        report = create_error_report(
            e,
            "Login / startup",
            {
                "username": username
            }
        )

        try:
            login_root.clipboard_clear()
            login_root.clipboard_append(report["text"])
        except Exception:
            pass

        messagebox.showerror(
            "Error",
            f"{str(e)}\n\n"
            f"Error Code: {report['code']}\n"
            "The error report has been copied. Please send this code/report to support."
        )


login_root = tk.Tk()

login_root.title("Talent Reach Login")

login_root.geometry("440x360")

login_root.configure(bg=APP_BG)

login_root.resizable(False, False)

login_card = tk.Frame(
    login_root,
    bg=SURFACE,
    highlightthickness=1,
    highlightbackground=BORDER
)

login_card.pack(
    fill="both",
    expand=True,
    padx=26,
    pady=24
)

tk.Label(
    login_card,
    text="Talent Reach",
    font=("Segoe UI", 20, "bold"),
    fg=TEXT,
    bg=SURFACE
).pack(pady=(18, 2))

tk.Label(
    login_card,
    text="Secure campaign workspace",
    font=("Segoe UI", 9),
    fg=MUTED,
    bg=SURFACE
).pack(pady=(0, 12))

tk.Label(
    login_card,
    text="Username",
    font=("Segoe UI", 10, "bold"),
    fg=TEXT,
    bg=SURFACE
).pack(anchor="w", padx=42, pady=(0, 5))

username_entry = tk.Entry(
    login_card,
    width=34
)

username_entry.pack(ipady=7)

style_entry(username_entry)

tk.Label(
    login_card,
    text="Password",
    font=("Segoe UI", 10, "bold"),
    fg=TEXT,
    bg=SURFACE
).pack(anchor="w", padx=42, pady=(10, 5))

password_entry = tk.Entry(
    login_card,
    width=34,
    show="*"
)

password_entry.pack(ipady=7)

style_entry(password_entry)

login_button = tk.Button(
    login_card,
    text="Login",
    command=login
)

login_button.pack(pady=(18, 10))

style_button(login_button)

username_entry.bind(
    "<Return>",
    lambda event: login()
)

password_entry.bind(
    "<Return>",
    lambda event: login()
)

login_root.mainloop()
