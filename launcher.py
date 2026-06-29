from runtime_paths import configure_tcl_tk_paths

configure_tcl_tk_paths()

import tkinter as tk
from tkinter import messagebox
import pandas as pd
import time
from datetime import datetime

CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vQoK_1WOIR2MnFYlDGwyNXH9bXUC3UPPmrGUHWBtQpziRIEUoM5NDSC-NV5N9ZF377QHe7F1RDwDNpu/pub?output=csv"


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

        messagebox.showerror(
            "Error",
            str(e)
        )


login_root = tk.Tk()

login_root.title("Talent Reach Login")

login_root.geometry("350x200")

tk.Label(
    login_root,
    text="Username"
).pack(pady=5)

username_entry = tk.Entry(
    login_root
)

username_entry.pack()

tk.Label(
    login_root,
    text="Password"
).pack(pady=5)

password_entry = tk.Entry(
    login_root,
    show="*"
)

password_entry.pack()

tk.Button(
    login_root,
    text="Login",
    command=login
).pack(pady=20)

login_root.mainloop()
