# ============================================
# runtime_paths.py
# Startup path fixes for source and PyInstaller
# ============================================

import os
import sys


def configure_tcl_tk_paths():
    base_dir = getattr(sys, "_MEIPASS", None)

    candidates = []

    if base_dir:
        candidates.append(base_dir)

    candidates.append(sys.base_prefix)
    candidates.append(sys.prefix)

    for candidate in candidates:
        possible_pairs = [
            (
                os.path.join(candidate, "_tcl_data"),
                os.path.join(candidate, "_tk_data"),
            ),
            (
                os.path.join(candidate, "tcl", "tcl8.6"),
                os.path.join(candidate, "tcl", "tk8.6"),
            ),
        ]

        for tcl_dir, tk_dir in possible_pairs:
            if os.path.exists(os.path.join(tcl_dir, "init.tcl")):
                os.environ.setdefault("TCL_LIBRARY", tcl_dir)

            if os.path.exists(os.path.join(tk_dir, "tk.tcl")):
                os.environ.setdefault("TK_LIBRARY", tk_dir)
