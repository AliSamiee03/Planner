"""Custom-drawn GTK widgets: timeline, success ring, mini calendar and week bars."""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from typing import Optional, Sequence

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")

from gi.repository import Gdk, GObject, Gtk, Pango, PangoCairo  # noqa: E402

from .jalali import (  # noqa: E402
    WEEKDAY_INITIALS as JALALI_WEEKDAY_INITIALS,
    fa_digits,
    fa_num,
    fa_percent,
    format_jalali_month_year,
    jalali_weekday,
    to_gregorian,
    to_jalali,
)
from .models import PRIORITY_LABELS, Task  # noqa: E402
from .stats import (  # noqa: E402
    format_duration,
    free_intervals,
    layout_timeline,
)
from .theme import (  # noqa: E402
    CORAL,
    FREE_INK,
    GOLD,
    PRIORITY_COLORS,
    SIDEBAR_TEXT,
    TRACK_BG,
)

SERIF = "Nazli"
SANS = "Nazli"


# ----------------------------------------------------------------- helpers
def rgba(hex_color: str, alpha: float = 1.0) -> Gdk.RGBA:
    color = Gdk.RGBA()
    if not color.parse(hex_color):
        color.parse("#000000")
    color.alpha = max(0.0, min(1.0, alpha))
    return color


def set_color(cr: "cairo.Context", hex_color: str, alpha: float = 1.0) -> None:
    Gdk.cairo_set_source_rgba(cr, rgba(hex_color, alpha))


def mix(hex_a: str, hex_b: str, amount: float) -> str:
    """Blend two #RRGGBB colours (amount=0 -> a, amount=1 -> b)."""
    a = [int(hex_a[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex_b[i : i + 2], 16) for i in (1, 3, 5)]
    mixed = [round(x + (y - x) * amount) for x, y in zip(a, b)]
    return "#" + "".join(f"{value:02x}" for value in mixed)


def rounded_rect(cr: "cairo.Context", x: float, y: float, w: float, h: float, r: float) -> None:
    if w <= 0 or h <= 0:
        return
    r = max(0.0, min(r, w / 2.0, h / 2.0))
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def _font(size_px: float, weight: Pango.Weight = Pango.Weight.NORMAL, family: str = SANS) -> Pango.FontDescription:
    desc = Pango.FontDescription()
    desc.set_family(family)
    desc.set_absolute_size(size_px * Pango.SCALE)
    desc.set_weight(weight)
    return desc


def make_layout(
    widget: Gtk.Widget,
    text: str,
    size_px: float,
    weight: Pango.Weight = Pango.Weight.NORMAL,
    family: str = SANS,
    width: Optional[float] = None,
    ellipsize: bool = False,
    align: Pango.Alignment = Pango.Alignment.LEFT,
) -> Pango.Layout:
    layout = widget.create_pango_layout("")
    layout.set_font_description(_font(size_px, weight, family))
    layout.set_alignment(align)
    layout.set_text(text, -1)
    layout.set_auto_dir(False)
    layout.get_context().set_base_dir(Pango.Direction.RTL)
    if width is not None:
        layout.set_width(int(max(1, width) * Pango.SCALE))
        layout.set_single_paragraph_mode(True)
        if ellipsize:
            layout.set_ellipsize(Pango.EllipsizeMode.END)
    return layout


def draw_text(
    cr: "cairo.Context",
    widget: Gtk.Widget,
    text: str,
    x: float,
    y: float,
    size_px: float,
    color: str,
    weight: Pango.Weight = Pango.Weight.NORMAL,
    family: str = SANS,
    width: Optional[float] = None,
    ellipsize: bool = False,
    alpha: float = 1.0,
    halign: str = "left",
) -> tuple[int, int]:
    """Draw a Pango layout.

    With ``width`` set, ``halign`` positions the layout box of that width relative
    to ``x`` and aligns the text inside that box to the matching edge, which is
    what right-aligned Persian labels on the canvas need.
    """
    align = Pango.Alignment.LEFT
    if halign == "center":
        align = Pango.Alignment.CENTER
    elif halign == "right":
        align = Pango.Alignment.RIGHT
    layout = make_layout(widget, text, size_px, weight, family, width, ellipsize, align)
    text_w, text_h = layout.get_pixel_size()
    span = width if width is not None else text_w
    draw_x = x
    if halign == "center":
        draw_x = x - span / 2.0
    elif halign == "right":
        draw_x = x - span
    cr.move_to(draw_x, y)
    set_color(cr, color, alpha)
    PangoCairo.show_layout(cr, layout)
    return text_w, text_h


def draw_chevron(
    cr: "cairo.Context",
    cx: float,
    cy: float,
    size: float,
    direction: int,
    color: str,
    alpha: float = 1.0,
    line_width: float = 1.8,
) -> None:
    cr.set_line_width(line_width)
    cr.set_line_cap(1)  # round
    cr.set_line_join(1)
    cr.move_to(cx - direction * size * 0.32, cy - size * 0.55)
    cr.line_to(cx + direction * size * 0.32, cy)
    cr.line_to(cx - direction * size * 0.32, cy + size * 0.55)
    set_color(cr, color, alpha)
    cr.stroke()


def draw_check(
    cr: "cairo.Context",
    cx: float,
    cy: float,
    size: float,
    color: str,
    alpha: float = 1.0,
    line_width: float = 1.8,
) -> None:
    cr.set_line_width(line_width)
    cr.set_line_cap(1)
    cr.set_line_join(1)
    cr.move_to(cx - size * 0.42, cy + size * 0.02)
    cr.line_to(cx - size * 0.1, cy + size * 0.32)
    cr.line_to(cx + size * 0.48, cy - size * 0.34)
    set_color(cr, color, alpha)
    cr.stroke()


# ------------------------------------------------------------- success ring
class MiniBar(Gtk.DrawingArea):
    """Compact rounded progress bar (Gtk.ProgressBar has a large minimum width)."""

    BAR_HEIGHT = 5.0

    def __init__(self) -> None:
        super().__init__()
        self._fraction = 0.0
        self._complete = False
        self.set_size_request(10, 6)
        self.set_hexpand(True)
        self.connect("draw", self._on_draw)

    def set_value(self, fraction: float, complete: bool = False) -> None:
        self._fraction = max(0.0, min(1.0, fraction))
        self._complete = complete
        self.queue_draw()

    def _on_draw(self, widget: Gtk.Widget, cr: "cairo.Context") -> bool:
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        if width <= 0 or height <= 0:
            return False
        bar_h = self.BAR_HEIGHT
        y = (height - bar_h) / 2.0
        radius = bar_h / 2.0
        rounded_rect(cr, 0.0, y, width, bar_h, radius)
        set_color(cr, "#EEEBE4")
        cr.fill()
        if self._fraction > 0:
            fill_w = min(width, max(bar_h, width * self._fraction))
            rounded_rect(cr, width - fill_w, y, fill_w, bar_h, radius)
            set_color(cr, "#E0A13B" if self._complete else "#3E9476")
            cr.fill()
        return False


class SuccessRing(Gtk.DrawingArea):
    """A compact donut chart showing a percentage."""

    def __init__(
        self,
        size: int = 72,
        arc_color: str = GOLD,
        complete_color: str = "#8FD3B2",
        track_color: str = "#FFFFFF",
        track_alpha: float = 0.13,
        text_color: str = SIDEBAR_TEXT,
    ) -> None:
        super().__init__()
        self._size = size
        self._percent = 0
        self._complete = False
        self._arc_color = arc_color
        self._complete_color = complete_color
        self._track_color = track_color
        self._track_alpha = track_alpha
        self._text_color = text_color
        self.set_size_request(size, size)
        self.set_halign(Gtk.Align.START)
        self.set_valign(Gtk.Align.CENTER)
        self.connect("draw", self._on_draw)

    def set_value(self, percent: int, complete: bool = False) -> None:
        self._percent = max(0, min(100, int(percent)))
        self._complete = complete
        self.queue_draw()

    def _on_draw(self, _widget: Gtk.Widget, cr: "cairo.Context") -> bool:
        width = self.get_allocated_width()
        height = self.get_allocated_height()
        diameter = min(width, height, self._size) - 2
        cx, cy = width / 2.0, height / 2.0
        thickness = max(4.5, diameter * 0.085)
        radius = (diameter - thickness) / 2.0

        cr.set_line_width(thickness)
        cr.set_line_cap(1)  # round
        cr.arc(cx, cy, radius, 0, 2 * math.pi)
        set_color(cr, self._track_color, self._track_alpha)
        cr.stroke()

        if self._percent > 0:
            start = -math.pi / 2
            end = start + 2 * math.pi * (self._percent / 100.0)
            cr.arc(cx, cy, radius, start, end)
            arc = self._complete_color if (self._complete or self._percent >= 100) else self._arc_color
            set_color(cr, arc)
            cr.stroke()

        label = fa_percent(self._percent)
        font_size = max(12.0, diameter * 0.22) if self._percent < 100 else max(11.0, diameter * 0.19)
        layout = make_layout(self, label, font_size, Pango.Weight.BOLD, SERIF)
        text_w, text_h = layout.get_pixel_size()
        cr.move_to(cx - text_w / 2.0, cy - text_h / 2.0 - 0.5)
        set_color(cr, self._text_color)
        PangoCairo.show_layout(cr, layout)
        return False


# ------------------------------------------------------------- mini calendar
class MiniCalendar(Gtk.DrawingArea):
    """Compact month calendar drawn for the dark sidebar."""

    __gsignals__ = {
        "date-selected": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
    }

    WEEKDAY_INITIALS = list(JALALI_WEEKDAY_INITIALS)
    GRID_TOP = 50.0
    ROW_H = 30.5

    def __init__(self) -> None:
        super().__init__()
        self._selected = date.today()
        self._today = date.today()
        jy, jm, _ = to_jalali(self._selected)
        self._jalali_view = (jy, jm)
        self._view = date(self._selected.year, self._selected.month, 1)
        self._tasks_by_date: dict[str, list[Task]] = {}
        self._hover_date: Optional[date] = None
        self._hover_zone: Optional[str] = None
        self._day_cells: list[tuple[float, float, float, float, date]] = []
        self._pointer_cursor: Optional[Gdk.Cursor] = None
        self._default_cursor: Optional[Gdk.Cursor] = None
        self.set_size_request(208, 248)
        self.set_hexpand(True)
        self.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
        )
        self.connect("draw", self._on_draw)
        self.connect("button-press-event", self._on_button_press)
        self.connect("motion-notify-event", self._on_motion)
        self.connect("leave-notify-event", self._on_leave)

    # ------------------------------------------------------------- state
    def set_state(
        self,
        selected: date,
        view_year: int,
        view_month: int,
        tasks_by_date: dict[str, list[Task]],
        today: Optional[date] = None,
    ) -> None:
        self._selected = selected
        self._today = today or date.today()
        # view_year/view_month kept for compatibility but interpreted as Jalali if passed via helper
        self._jalali_view = (view_year, view_month)
        self._tasks_by_date = tasks_by_date
        self._hover_date = None
        self.queue_draw()

    def get_view(self) -> tuple[int, int]:
        return self._jalali_view

    # ------------------------------------------------------------ drawing
    def _on_draw(self, _widget: Gtk.Widget, cr: "cairo.Context") -> bool:
        width = self.get_allocated_width()
        height = self.get_allocated_height()
        pad = 2.0
        jy, jm = self._jalali_view
        title = format_jalali_month_year(jy, jm)
        draw_text(
            cr, self, title, width - pad, 2, 14.5, SIDEBAR_TEXT,
            weight=Pango.Weight.BOLD, halign="right",
        )

        # Month navigation chevrons on the left (RTL: previous points right, next points left).
        next_cx, prev_cx, arrow_cy = 15.0, 45.0, 13.5
        for zone, cx, direction in (("prev", prev_cx, 1), ("next", next_cx, -1)):
            if self._hover_zone == zone:
                cr.arc(cx, arrow_cy, 11.0, 0, 2 * math.pi)
                set_color(cr, "#FFFFFF", 0.10)
                cr.fill()
            draw_chevron(cr, cx, arrow_cy, 9.0, direction, SIDEBAR_TEXT, alpha=0.9, line_width=1.6)

        cell_w = (width - pad * 2) / 7.0
        # Weekday initials: Saturday (col 0) on the right, Friday (col 6) on the left.
        for col, initial in enumerate(self.WEEKDAY_INITIALS):
            cx = width - pad - cell_w * (col + 0.5)
            draw_text(
                cr, self, initial, cx, 31.0, 10.5,
                "#7B978B" if col == 6 else "#A9C3B7",
                weight=Pango.Weight.BOLD, halign="center",
            )

        first_of_month = to_gregorian(jy, jm, 1)
        grid_start = first_of_month - timedelta(days=jalali_weekday(first_of_month))
        self._day_cells = []

        for row in range(6):
            for col in range(7):
                cell_date = grid_start + timedelta(days=row * 7 + col)
                cell_x = width - pad - (col + 1) * cell_w
                cell_y = self.GRID_TOP + row * self.ROW_H
                self._day_cells.append((cell_x, cell_y, cell_w, self.ROW_H, cell_date))
                cx = cell_x + cell_w / 2.0
                cy = cell_y + 11.0
                cjy, cjm, cjd = to_jalali(cell_date)
                in_month = (cjy == jy and cjm == jm)
                is_selected = cell_date == self._selected
                is_today = cell_date == self._today
                is_hover = cell_date == self._hover_date

                if is_selected:
                    cr.arc(cx, cy, 13.2, 0, 2 * math.pi)
                    set_color(cr, GOLD)
                    cr.fill()
                elif is_hover:
                    cr.arc(cx, cy, 13.2, 0, 2 * math.pi)
                    set_color(cr, "#FFFFFF", 0.09)
                    cr.fill()

                if is_today and not is_selected:
                    cr.arc(cx, cy, 12.2, 0, 2 * math.pi)
                    cr.set_line_width(1.4)
                    set_color(cr, "#F2BC64", 0.95)
                    cr.stroke()

                if is_selected:
                    text_color = "#21352B"
                    weight = Pango.Weight.BOLD
                elif not in_month:
                    text_color = "#567367"
                    weight = Pango.Weight.NORMAL
                else:
                    text_color = "#A9C3B7" if col == 6 else "#E2EDE7"
                    weight = Pango.Weight.BOLD if is_today else Pango.Weight.MEDIUM

                draw_text(
                    cr, self, fa_num(cjd), cx, cy - 9.0, 11.5,
                    text_color, weight=weight, halign="center",
                )

                tasks = self._tasks_by_date.get(cell_date.isoformat())
                if tasks:
                    all_done = all(task.is_done for task in tasks)
                    all_missed = all(task.is_missed for task in tasks)
                    if is_selected:
                        dot_color = "#263A30"
                    elif all_done:
                        dot_color = "#8FD3B2"
                    elif all_missed:
                        dot_color = "#E27B69"
                    else:
                        dot_color = "#F2BC64"
                    cr.arc(cx, cy + 14.5, 2.2, 0, 2 * math.pi)
                    set_color(cr, dot_color)
                    cr.fill()

        return False

    # ------------------------------------------------------------- input
    def _hit_test(self, x: float, y: float) -> tuple[str, Optional[date]]:
        if 1 <= y <= 27:
            if 3 <= x <= 27:
                return "next", None
            if 33 <= x <= 57:
                return "prev", None
        if y >= self.GRID_TOP - 2:
            for cell_x, cell_y, cell_w, cell_h, cell_date in self._day_cells:
                if cell_x <= x < cell_x + cell_w and cell_y <= y < cell_y + cell_h:
                    return "date", cell_date
        return "", None

    def _update_cursor(self, clickable: bool) -> None:
        window = self.get_window()
        if window is None:
            return
        if clickable:
            if self._pointer_cursor is None:
                self._pointer_cursor = Gdk.Cursor.new_from_name(self.get_display(), "pointer")
            window.set_cursor(self._pointer_cursor)
        else:
            if self._default_cursor is None:
                self._default_cursor = Gdk.Cursor.new_from_name(self.get_display(), "default")
            window.set_cursor(self._default_cursor)

    def _on_motion(self, _widget: Gtk.Widget, event: Gdk.EventMotion) -> bool:
        zone, day = self._hit_test(event.x, event.y)
        new_hover_zone = zone if zone in ("prev", "next") else None
        changed = new_hover_zone != self._hover_zone or day != self._hover_date
        self._hover_zone = new_hover_zone
        self._hover_date = day
        self._update_cursor(bool(zone))
        if changed:
            self.queue_draw()
        return False

    def _on_leave(self, _widget: Gtk.Widget, _event: Gdk.EventCrossing) -> bool:
        if self._hover_date is not None or self._hover_zone is not None:
            self._hover_date = None
            self._hover_zone = None
            self.queue_draw()
        self._update_cursor(False)
        return False

    def _on_button_press(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button != 1:
            return False
        zone, day = self._hit_test(event.x, event.y)
        if zone == "prev":
            self._shift_month(-1)
            return True
        if zone == "next":
            self._shift_month(1)
            return True
        if zone == "date" and day is not None:
            self.emit("date-selected", day.isoformat())
            return True
        return False

    def _shift_month(self, delta: int) -> None:
        jy, jm = self._jalali_view
        month_index = jy * 12 + (jm - 1) + delta
        jy, month_index = divmod(month_index, 12)
        self._jalali_view = (jy, month_index + 1)
        self._hover_date = None
        self.queue_draw()


# ----------------------------------------------------------------- week bars
class WeekBars(Gtk.DrawingArea):
    """Seven tiny bars showing each day's completion rate for the week."""

    def __init__(self) -> None:
        super().__init__()
        self._values: list[tuple[int, bool]] = [(0, False)] * 7
        self._today_index: Optional[int] = None
        self.set_size_request(190, 50)
        self.set_hexpand(True)
        self.connect("draw", self._on_draw)

    def set_values(self, values: Sequence[tuple[int, bool]], today_index: Optional[int] = None) -> None:
        self._values = list(values)[:7]
        while len(self._values) < 7:
            self._values.append((0, False))
        self._today_index = today_index
        self.queue_draw()

    def _on_draw(self, _widget: Gtk.Widget, cr: "cairo.Context") -> bool:
        width = self.get_allocated_width()
        track_h = 30.0
        top = 1.0
        bar_w = 11.0
        slot = width / 7.0
        labels = list(JALALI_WEEKDAY_INITIALS)
        for index, (percent, has_tasks) in enumerate(self._values):
            cx = width - slot * (index + 0.5)
            x = cx - bar_w / 2.0
            rounded_rect(cr, x, top, bar_w, track_h, 5.0)
            set_color(cr, "#EFECE5")
            cr.fill()
            if has_tasks and percent > 0:
                fill_h = max(4.0, track_h * min(100, percent) / 100.0)
                rounded_rect(cr, x, top + track_h - fill_h, bar_w, fill_h, 5.0)
                set_color(cr, "#E0A13B" if percent >= 100 else "#3E9476")
                cr.fill()
            elif has_tasks:
                rounded_rect(cr, x, top + track_h - 4.0, bar_w, 4.0, 2.0)
                set_color(cr, "#D98B7B")
                cr.fill()
            label_color = "#B06B26" if index == self._today_index else "#8B9790"
            draw_text(
                cr, self, labels[index], cx, top + track_h + 4.0, 10.0,
                label_color,
                weight=Pango.Weight.BOLD if index == self._today_index else Pango.Weight.MEDIUM,
                halign="center",
            )
        return False


# --------------------------------------------------------------- timeline
class TimelineCanvas(Gtk.DrawingArea):
    """24-hour vertical day timeline with free windows and task blocks."""

    GUTTER = 62.0
    RIGHT_PAD = 10.0
    HOUR_H = 48.0
    TOP = 28.0
    BOTTOM = 24.0
    TRACK_H = 24 * HOUR_H

    def __init__(self) -> None:
        super().__init__()
        self._tasks: list[Task] = []
        self._selected_day: Optional[date] = None
        self._task_bounds: list[tuple[float, float, float, float, Task]] = []
        self._tooltip_text = ""
        self.set_size_request(320, int(self.TOP + self.TRACK_H + self.BOTTOM))
        self.set_hexpand(True)
        self.set_has_tooltip(True)
        self.add_events(Gdk.EventMask.POINTER_MOTION_MASK)
        self.connect("draw", self._on_draw)
        self.connect("motion-notify-event", self._on_motion)

    def set_data(self, tasks: Sequence[Task], selected_day: date) -> None:
        self._tasks = list(tasks)
        self._selected_day = selected_day
        self._tooltip_text = ""
        self.queue_draw()

    def minute_to_y(self, minute: float) -> float:
        return self.TOP + (minute / 60.0) * self.HOUR_H

    # ------------------------------------------------------------ drawing
    def _on_draw(self, _widget: Gtk.Widget, cr: "cairo.Context") -> bool:
        width = self.get_allocated_width()
        if width <= 0:
            return False
        track_x = self.RIGHT_PAD
        track_w = max(40.0, width - self.RIGHT_PAD - self.GUTTER)
        track_right = track_x + track_w
        track_top = self.TOP
        track_bottom = self.TOP + self.TRACK_H
        track_h = self.TRACK_H
        self._task_bounds = []

        # Track background -------------------------------------------------
        rounded_rect(cr, track_x, track_top, track_w, track_h, 14.0)
        set_color(cr, TRACK_BG)
        cr.fill()

        free = free_intervals(self._tasks)

        cr.save()
        rounded_rect(cr, track_x, track_top, track_w, track_h, 14.0)
        cr.clip()

        # Free windows.
        for start, end in free:
            y1 = self.minute_to_y(start)
            y2 = self.minute_to_y(end)
            set_color(cr, "#EAF3EC")
            cr.rectangle(track_x, y1, track_w, y2 - y1)
            cr.fill()

        # Hour and half-hour grid lines.
        for hour in range(1, 24):
            y = self.minute_to_y(hour * 60)
            cr.set_line_width(1.0)
            set_color(cr, "#E3DFD5", 0.85)
            cr.move_to(track_x, y + 0.5)
            cr.line_to(track_right, y + 0.5)
            cr.stroke()
            if self.HOUR_H >= 40:
                half_y = self.minute_to_y(hour * 60 - 30)
                cr.set_line_width(1.0)
                set_color(cr, "#ECE8E0", 0.8)
                cr.move_to(track_x, half_y + 0.5)
                cr.line_to(track_right, half_y + 0.5)
                cr.stroke()
        cr.restore()

        # Track outline.
        rounded_rect(cr, track_x + 0.5, track_top + 0.5, track_w - 1, track_h - 1, 13.5)
        cr.set_line_width(1.0)
        set_color(cr, "#E4DFD4")
        cr.stroke()

        # Hour labels in the right-hand gutter (RTL).
        for hour in range(24):
            y = self.minute_to_y(hour * 60)
            is_daytime = 7 <= hour < 21
            draw_text(
                cr, self, fa_digits(f"{hour:02d}:00"), track_right + 10,
                y - 8.0, 10.5, "#62736A" if is_daytime else "#A1ABA5",
                weight=Pango.Weight.MEDIUM if is_daytime else Pango.Weight.NORMAL,
                halign="left",
            )

        # Free window labels (right-aligned).
        right_text_x = track_right - 16.0
        text_box_w = track_w - 32.0
        for start, end in free:
            height = (end - start) / 60.0 * self.HOUR_H
            if height < 20.0 or track_w < 130:
                continue
            y = self.minute_to_y(start)
            if not self._tasks:
                draw_text(
                    cr, self, "روز آزاد · ۲۴ ساعت", right_text_x,
                    y + height / 2.0 - 20.0, 12.0, "#4F7564",
                    weight=Pango.Weight.BOLD, width=text_box_w,
                    ellipsize=True, alpha=0.95, halign="right",
                )
                draw_text(
                    cr, self, "برای شکل‌دادن به روزت یک کار اضافه کن.",
                    right_text_x, y + height / 2.0 + 3.0,
                    11.0, "#7C9989", width=text_box_w, ellipsize=True,
                    halign="right",
                )
            elif height >= 22.0:
                label = f"آزاد · {format_duration(end - start)}"
                _, lh = make_layout(self, label, 10.5, Pango.Weight.BOLD).get_pixel_size()
                draw_text(
                    cr, self, label, right_text_x, y + (height - lh) / 2.0 - 1.0,
                    10.5, FREE_INK, weight=Pango.Weight.BOLD,
                    width=text_box_w, ellipsize=True, alpha=0.92, halign="right",
                )

        # Task blocks.
        placements = layout_timeline(self._tasks)
        inner_left = track_x + 6.0
        usable = track_w - 12.0
        for placement in placements:
            task = placement.task
            palette = PRIORITY_COLORS[task.priority]
            base = palette["base"]
            slot_w = usable / placement.lanes
            gap = 3.0 if placement.lanes > 1 else 0.0
            x = inner_left + placement.lane * slot_w + gap / 2.0
            block_w = max(6.0, slot_w - gap)
            y1 = self.minute_to_y(task.start_minutes) + 1.5
            y2 = self.minute_to_y(task.end_minutes) - 1.5
            block_h = max(3.0, y2 - y1)
            self._task_bounds.append((x, y1, block_w, block_h, task))

            if task.is_done:
                fill_color = mix(base, "#FCFAF5", 0.64)
                border_color = mix(base, "#FFFFFF", 0.25)
                text_color = "#26372F"
                text_alpha = 0.88
                on_color = palette["on"]
            elif task.is_missed:
                fill_color = mix("#D96146", "#FCFAF5", 0.78)
                border_color = mix("#D96146", "#FFFFFF", 0.35)
                text_color = "#5A2A22"
                text_alpha = 0.9
                on_color = "#D96146"
            else:
                fill_color = base
                border_color = None
                text_color = palette["on"]
                text_alpha = 1.0
                on_color = palette["on"]

            rounded_rect(cr, x, y1, block_w, block_h, min(8.0, block_h / 2.0))
            set_color(cr, fill_color)
            cr.fill_preserve()
            if border_color is not None:
                cr.set_line_width(1.0)
                set_color(cr, border_color, 0.75)
                cr.stroke()
            else:
                cr.new_path()

            if block_h >= 29.0:
                circle_x, circle_y, radius = x + block_w - 16.0, y1 + 15.5, 6.5
                cr.arc(circle_x, circle_y, radius, 0, 2 * math.pi)
                if task.is_done:
                    set_color(cr, on_color, 0.95)
                    cr.fill()
                    draw_check(cr, circle_x, circle_y, 7.2, base, alpha=0.95, line_width=1.7)
                elif task.is_missed:
                    set_color(cr, "#D96146", 0.12)
                    cr.fill_preserve()
                    cr.set_line_width(1.5)
                    set_color(cr, "#D96146", 0.9)
                    cr.stroke()
                    # draw X
                    cr.set_line_width(1.6)
                    set_color(cr, "#D96146", 0.95)
                    cr.move_to(circle_x - 3.2, circle_y - 3.2)
                    cr.line_to(circle_x + 3.2, circle_y + 3.2)
                    cr.move_to(circle_x + 3.2, circle_y - 3.2)
                    cr.line_to(circle_x - 3.2, circle_y + 3.2)
                    cr.stroke()
                else:
                    cr.set_line_width(1.5)
                    set_color(cr, on_color, 0.82)
                    cr.stroke()
                title_right = x + block_w - 28.0
                title_w = block_w - 38.0
                if title_w >= 16:
                    draw_text(
                        cr, self, task.title, title_right, y1 + 5.0, 11.5, text_color,
                        weight=Pango.Weight.BOLD, width=title_w, ellipsize=True,
                        alpha=text_alpha, halign="right",
                    )
                    if block_h >= 50.0:
                        status_label = "انجام‌نشده" if task.is_missed else ("انجام‌شده" if task.is_done else "برنامه‌ریزی‌شده")
                        meta = f"{fa_digits(task.time_range)}  ·  {format_duration(task.duration_minutes)}"
                        if task.is_missed or task.is_done:
                            meta = f"{status_label} · {meta}"
                        draw_text(
                            cr, self, meta, title_right, y1 + 25.0, 10.0, text_color,
                            width=title_w, ellipsize=True, alpha=text_alpha * 0.82,
                            halign="right",
                        )
            elif block_h >= 14.0:
                draw_text(
                    cr, self, task.title, x + block_w - 10.0, y1 + (block_h - 14.0) / 2.0,
                    10.0, text_color, weight=Pango.Weight.BOLD,
                    width=block_w - 18.0, ellipsize=True, alpha=text_alpha,
                    halign="right",
                )

        # Current-time indicator.
        selected = self._selected_day
        now = datetime.now()
        if selected == now.date():
            now_minutes = now.hour * 60 + now.minute
            y = self.minute_to_y(now_minutes)
            if track_top <= y <= track_bottom:
                cr.set_line_width(1.6)
                set_color(cr, CORAL, 0.95)
                cr.move_to(track_x - 2.0, y)
                cr.line_to(track_right + 4.0, y)
                cr.stroke()
                cr.arc(track_right, y, 3.8, 0, 2 * math.pi)
                set_color(cr, "#FFFFFF")
                cr.fill_preserve()
                cr.set_line_width(1.6)
                set_color(cr, CORAL)
                cr.stroke()
                label = f"اکنون  {fa_digits(now.strftime('%H:%M'))}"
                layout = make_layout(self, label, 9.5, Pango.Weight.BOLD)
                lw, lh = layout.get_pixel_size()
                pill_w, pill_h = lw + 16.0, lh + 5.0
                pill_x = track_x + 8.0
                pill_y = y - pill_h / 2.0
                rounded_rect(cr, pill_x, pill_y, pill_w, pill_h, pill_h / 2.0)
                set_color(cr, "#1B3B30")
                cr.fill()
                cr.move_to(pill_x + 8.0, pill_y + 2.5)
                set_color(cr, "#FFF9EE")
                PangoCairo.show_layout(cr, layout)

        return False

    # ----------------------------------------------------------- tooltips
    def _on_motion(self, _widget: Gtk.Widget, event: Gdk.EventMotion) -> bool:
        hit: Optional[Task] = None
        for x, y, w, h, task in reversed(self._task_bounds):
            if x <= event.x <= x + w and y <= event.y <= y + h:
                hit = task
                break
        if hit is None:
            new_text = ""
        else:
            if hit.is_done:
                status = "انجام‌شده"
            elif hit.is_missed:
                status = "انجام‌نشده"
            else:
                status = "در انتظار"
            new_text = (
                f"{hit.title}\n{fa_digits(hit.time_range)}  ·  {format_duration(hit.duration_minutes)}\n"
                f"اولویت P{hit.priority} ({PRIORITY_LABELS[hit.priority]})  ·  {status}"
            )
        if new_text != self._tooltip_text:
            self._tooltip_text = new_text
            self.set_tooltip_text(new_text or None)
        return False
