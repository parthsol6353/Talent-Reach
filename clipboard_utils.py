import ctypes
import time

from selenium.webdriver.common.keys import Keys


CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = ctypes.c_void_p
kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
kernel32.GlobalUnlock.restype = ctypes.c_int
user32.OpenClipboard.argtypes = [ctypes.c_void_p]
user32.OpenClipboard.restype = ctypes.c_int
user32.EmptyClipboard.argtypes = []
user32.EmptyClipboard.restype = ctypes.c_int
user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
user32.SetClipboardData.restype = ctypes.c_void_p
user32.CloseClipboard.argtypes = []
user32.CloseClipboard.restype = ctypes.c_int


def set_clipboard_text(text):
    text = text or ""
    data = ctypes.create_unicode_buffer(text)
    size = ctypes.sizeof(data)

    opened = False

    for _ in range(10):
        if user32.OpenClipboard(None):
            opened = True
            break
        time.sleep(0.1)

    if not opened:
        raise RuntimeError("Could not open Windows clipboard.")

    try:
        user32.EmptyClipboard()

        handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, size)
        if not handle:
            raise RuntimeError("Could not allocate clipboard memory.")

        locked = kernel32.GlobalLock(handle)
        if not locked:
            raise RuntimeError("Could not lock clipboard memory.")

        ctypes.memmove(locked, ctypes.addressof(data), size)
        kernel32.GlobalUnlock(handle)

        if not user32.SetClipboardData(CF_UNICODETEXT, handle):
            raise RuntimeError("Could not set clipboard text.")

    finally:
        user32.CloseClipboard()


def paste_text(element, text):
    element.click()
    set_clipboard_text(text)
    time.sleep(0.2)
    element.send_keys(Keys.CONTROL, "v")
