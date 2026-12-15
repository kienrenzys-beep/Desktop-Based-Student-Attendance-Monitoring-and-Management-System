import tkinter as tk

# Render sharply on HD / high-DPI screens (Windows).
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

from attendance_app import AttendanceApp

root = tk.Tk()
app = AttendanceApp(root)
root.protocol("WM_DELETE_WINDOW", app.on_close)
root.mainloop()
