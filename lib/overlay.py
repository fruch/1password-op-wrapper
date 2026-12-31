#!/usr/bin/env python3
"""On-screen card describing a pending request: overlay.py PARENT_PID TITLE TEXT

Each "Label: value" line of TEXT becomes a row. Started by opread.py when OPREAD_OVERLAY is 1.
The parent stops it when op ends. It never takes keyboard focus. Clicking it hides it.
"""
import os
import sys

DELAY_MS = 2000  # Requests that need no approval usually finish sooner.
WIDTH = 820
STYLE = """
window { background: #fff4ce; border: 3px solid #b45309; }
label { color: #1c1917; font-size: 15px; }
label.title { font-size: 21px; font-weight: bold; }
label.key { color: #78350f; font-weight: bold; }
"""


def parse_rows(text):
    """Split "Label: value" lines into rows. The first line without a label is the reason."""
    rows = []
    for line in text.splitlines():
        label, separator, value = line.partition(": ")
        if separator and value and label[:1].isupper() and len(label) <= 20:
            rows.append((label, value))
        elif line:
            rows.append(("" if any(key == "Reason" for key, _ in rows) else "Reason", line))
    return rows


def build(title, rows):
    import gi

    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, Gtk, Pango

    css = Gtk.CssProvider()
    css.load_from_data(STYLE.encode())
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    grid = Gtk.Grid(column_spacing=14, row_spacing=6, margin=16)

    def add(text, style, lines, column, row, span=1):
        label = Gtk.Label(label=text, xalign=0, yalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR,
                          lines=lines, ellipsize=Pango.EllipsizeMode.END, max_width_chars=1, hexpand=True)
        label.get_style_context().add_class(style)
        grid.attach(label, column, row, span, 1)

    add(title, "title", 2, 0, 0, 2)
    for number, (key, value) in enumerate(rows, 1):
        key_label = Gtk.Label(label=key, xalign=0, yalign=0)
        key_label.get_style_context().add_class("key")
        grid.attach(key_label, 0, number, 1, 1)
        add(value, "value", 2, 1, number)
    window = Gtk.Window(type=Gtk.WindowType.POPUP)
    window.add(grid)
    window.set_size_request(WIDTH, -1)
    window.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    window.connect("button-press-event", lambda *_: window.hide())
    display = Gdk.Display.get_default()
    area = (display.get_primary_monitor() or display.get_monitor(0)).get_workarea()
    window.move(area.x + (area.width - WIDTH) // 2, area.y + 8)
    return window


def main():
    parent, title, text = sys.argv[1:]
    # Wayland does not let a client place its own window; XWayland does.
    os.environ["GDK_BACKEND"] = "x11"
    import gi

    gi.require_version("Gtk", "3.0")
    from gi.repository import GLib, Gtk

    if not Gtk.init_check()[0]:
        return 2
    window = build(title, parse_rows(text))
    GLib.timeout_add(DELAY_MS, window.show_all)
    # The parent normally stops this process. This covers a parent that was killed.
    GLib.timeout_add(500, lambda: os.getppid() == int(parent) or Gtk.main_quit())
    Gtk.main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
