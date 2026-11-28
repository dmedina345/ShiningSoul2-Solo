"""Drive a running mGBA window without stealing focus: post key presses and grab the picture.

Usage:
  python tools/emu.py shot <out.png>
  python tools/emu.py keys "<script>" [<out.png>]

Key script: space-separated steps. A step is a GBA button (a b l r start select up down left right),
optionally followed by *N to hold it N frames-ish (x16 ms, default 6), or wN to wait N x 16 ms.
Example: "start w60 a w30 a down*20 w10"
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

WM_KEYDOWN, WM_KEYUP = 0x0100, 0x0101
# mGBA Qt default keyboard bindings
KEYS = {
    "a": 0x58, "b": 0x5A, "l": 0x41, "r": 0x53,          # X Z A S
    "start": 0x0D, "select": 0x08,                         # Enter Backspace
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "ff": 0x09,                                            # Tab = fast forward (hold)
}


def find_window():
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if "mGBA" in buf.value:
                found.append((hwnd, buf.value))
        return True

    user32.EnumWindows(cb, 0)
    if not found:
        raise SystemExit("no mGBA window found")
    return found[0]


def target(hwnd):
    """Qt delivers keys to the focused child; the top-level window works for posted messages."""
    return hwnd


def post_key(hwnd, vk, down):
    scan = user32.MapVirtualKeyW(vk, 0)
    lparam = 1 | (scan << 16)
    if vk in (0x25, 0x26, 0x27, 0x28):
        lparam |= 1 << 24
    if not down:
        lparam |= (1 << 30) | (1 << 31)
    user32.PostMessageW(hwnd, WM_KEYDOWN if down else WM_KEYUP, vk, lparam)


def run_keys(hwnd, script):
    for step in script.split():
        if step[0] == "w" and step[1:].isdigit():
            time.sleep(int(step[1:]) * 0.016)
            continue
        if step[0] in "+-" and step[1:] in KEYS:     # +a = press and keep holding, -a = release
            post_key(hwnd, KEYS[step[1:]], step[0] == "+")
            continue
        if step[0] == "!":                 # !path.png = screenshot right now (keys stay held)
            shot(hwnd, step[1:])
            continue
        if step in ("ffon", "ffoff"):      # hold / release the fast-forward key
            post_key(hwnd, KEYS["ff"], step == "ffon")
            continue
        name, _, n = step.partition("*")
        hold = int(n) if n else 6
        vk = KEYS[name]
        post_key(hwnd, vk, True)
        time.sleep(hold * 0.016)
        post_key(hwnd, vk, False)
        time.sleep(0.05)


def shot(hwnd, out):
    from PIL import Image

    rect = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    w, h = rect.right, rect.bottom
    hdc = user32.GetDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow(hwnd, mdc, 1 | 2)   # client only + render full content

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                    ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                    ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG),
                    ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]

    bi = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, hdc)
    Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB").save(out)
    print(f"saved {out} ({w}x{h})")


def main() -> None:
    hwnd, title = find_window()
    cmd = sys.argv[1]
    if cmd == "shot":
        shot(hwnd, sys.argv[2])
    elif cmd == "keys":
        run_keys(target(hwnd), sys.argv[2])
        if len(sys.argv) > 3:
            time.sleep(0.3)
            shot(hwnd, sys.argv[3])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
