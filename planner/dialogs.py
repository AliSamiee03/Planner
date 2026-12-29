"""Task editor dialog, Jalali date picker and small error helper."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Callable, Optional

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import Gdk, GObject, Gtk  # noqa: E402

from .jalali import (  # noqa: E402
    WEEKDAY_INITIALS,
    WEEKDAY_NAMES,
    fa_digits,
    fa_num,
    format_jalali,
    format_jalali_month_year,
    jalali_month_length,
    jalali_weekday,
    to_ascii_digits,
    to_gregorian,
    to_jalali,
)
from .models import PRIORITY_LABELS, Task  # noqa: E402
from .stats import format_duration  # noqa: E402


class DatePicker(Gtk.MenuButton):
    """A button styled like an input that reveals a Persian Jalali month grid."""

    def __init__(self, selected: date) -> None:
        super().__init__()
        self._selected = selected
        self.set_hexpand(True)
        self.set_direction(Gtk.TextDirection.RTL)
        self.get_style_context().add_class("date-button")

        content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=9)
        icon = Gtk.Image.new_from_icon_name("x-office-calendar-symbolic", Gtk.IconSize.MENU)
        self._label = Gtk.Label(label=self._format(selected))
        self._label.set_xalign(0.0)
        self._label.set_hexpand(True)
        arrow = Gtk.Image.new_from_icon_name("go-down-symbolic", Gtk.IconSize.MENU)
        arrow.set_opacity(0.55)
        content.pack_start(icon, False, False, 0)
        content.pack_start(self._label, True, True, 0)
        content.pack_start(arrow, False, False, 0)
        self.add(content)

        self._popover = Gtk.Popover.new(self)
        self._popover.set_position(Gtk.PositionType.BOTTOM)
        self._popover.set_direction(Gtk.TextDirection.RTL)
        self.set_popover(self._popover)

        cal_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        cal_box.set_direction(Gtk.TextDirection.RTL)
        cal_box.set_margin_top(8)
        cal_box.set_margin_bottom(10)
        cal_box.set_margin_start(10)
        cal_box.set_margin_end(10)

        nav = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        nav.set_direction(Gtk.TextDirection.RTL)
        self._cal_prev = Gtk.Button.new_from_icon_name(
            "go-previous-symbolic", Gtk.IconSize.MENU
        )
        self._cal_next = Gtk.Button.new_from_icon_name(
            "go-next-symbolic", Gtk.IconSize.MENU
        )
        for button, tip in ((self._cal_prev, "ماه قبل"), (self._cal_next, "ماه بعد")):
            button.set_relief(Gtk.ReliefStyle.NONE)
            button.get_style_context().add_class("jalali-nav-btn")
            button.set_tooltip_text(tip)
        self._cal_title = Gtk.Label()
        self._cal_title.set_hexpand(True)
        self._cal_title.get_style_context().add_class("jalali-cal-title")

        nav.pack_start(self._cal_prev, False, False, 0)
        nav.pack_start(self._cal_title, True, True, 0)
        nav.pack_start(self._cal_next, False, False, 0)
        cal_box.pack_start(nav, False, False, 0)

        self._cal_grid = Gtk.Grid()
        self._cal_grid.set_direction(Gtk.TextDirection.RTL)
        self._cal_grid.set_row_homogeneous(True)
        self._cal_grid.set_column_homogeneous(True)
        self._cal_grid.set_row_spacing(2)
        self._cal_grid.set_column_spacing(2)
        cal_box.pack_start(self._cal_grid, False, False, 0)
        self._popover.add(cal_box)
        cal_box.show_all()

        self._cal_view = (to_jalali(selected)[0], to_jalali(selected)[1])
        self._cal_prev.connect("clicked", lambda _b: self._shift_jalali_month(-1))
        self._cal_next.connect("clicked", lambda _b: self._shift_jalali_month(1))
        self.connect("toggled", self._on_toggled)
        self._rebuild_cal_grid()

    @staticmethod
    def _format(day: date) -> str:
        return format_jalali(day)

    def _on_toggled(self, _button: Gtk.MenuButton) -> None:
        if self.get_active():
            jy, jm, _ = to_jalali(self._selected)
            self._cal_view = (jy, jm)
            self._rebuild_cal_grid()

    def _shift_jalali_month(self, delta: int) -> None:
        jy, jm = self._cal_view
        idx = jy * 12 + (jm - 1) + delta
        jy, jm0 = divmod(idx, 12)
        self._cal_view = (jy, jm0 + 1)
        self._rebuild_cal_grid()

    def _rebuild_cal_grid(self) -> None:
        for child in self._cal_grid.get_children():
            self._cal_grid.remove(child)
        jy, jm = self._cal_view
        self._cal_title.set_text(format_jalali_month_year(jy, jm))

        for col, initial in enumerate(WEEKDAY_INITIALS):
            dow_label = Gtk.Label(label=initial)
            dow_label.get_style_context().add_class("jalali-cal-dow")
            dow_label.set_tooltip_text(WEEKDAY_NAMES[col])
            self._cal_grid.attach(dow_label, col, 0, 1, 1)

        first = to_gregorian(jy, jm, 1)
        start_col = jalali_weekday(first)
        length = jalali_month_length(jy, jm)
        today = date.today()
        row = 1
        col = start_col
        for day_num in range(1, length + 1):
            btn = Gtk.Button(label=fa_num(day_num))
            btn.set_relief(Gtk.ReliefStyle.NONE)
            btn.get_style_context().add_class("jalali-day-btn")
            gdate = to_gregorian(jy, jm, day_num)
            if gdate == self._selected:
                btn.get_style_context().add_class("selected")
            elif gdate == today:
                btn.get_style_context().add_class("today")
            btn.set_tooltip_text(f"{WEEKDAY_NAMES[jalali_weekday(gdate)]}، {format_jalali(gdate)}")
            btn.connect("clicked", lambda _b, d=gdate: self._pick_date(d))
            self._cal_grid.attach(btn, col, row, 1, 1)
            col += 1
            if col >= 7:
                col = 0
                row += 1
        self._cal_grid.show_all()

    def _pick_date(self, day: date) -> None:
        self._selected = day
        self._label.set_text(self._format(day))
        jy, jm, _ = to_jalali(day)
        self._cal_view = (jy, jm)
        self._popover.popdown()
        self.set_active(False)
        self._rebuild_cal_grid()

    def get_date(self) -> date:
        return self._selected


class TimeField(Gtk.Box):
    """A friendly ``HH:MM`` time field with +/- buttons and Persian digits.

    Users can type a whole time at once (``۱۴:۳۰``, ``14:30``, ``۹:۳۰`` or even
    ``930``), step by 5 minutes with the buttons / arrow keys / scroll wheel
    (``Shift`` steps by 1 minute), or pick a common slot with the quick buttons
    in the task dialog. Emits ``value-changed`` with the number of minutes since
    midnight whenever the value changes.
    """

    __gsignals__ = {
        "value-changed": (GObject.SignalFlags.RUN_FIRST, None, ()),
    }

    MAX_MINUTES = 23 * 60 + 59

    def __init__(self, value: int, step: int = 5) -> None:
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self._step = max(1, int(step))
        self._value = max(0, min(self.MAX_MINUTES, int(value)))
        self.set_direction(Gtk.TextDirection.LTR)
        self.set_can_focus(False)
        self.set_size_request(126, -1)
        self.get_style_context().add_class("time-field")

        minus = Gtk.Button(label="−")
        minus.set_relief(Gtk.ReliefStyle.NONE)
        minus.get_style_context().add_class("time-spin-btn")
        minus.set_can_focus(False)
        minus.set_tooltip_text("۵ دقیقه زودتر (با Shift: ۱ دقیقه)")
        minus.connect("clicked", lambda _b: self._step_by(-self._step))

        self.entry = Gtk.Entry()
        self.entry.set_direction(Gtk.TextDirection.LTR)
        self.entry.set_alignment(0.5)
        self.entry.set_width_chars(5)
        self.entry.set_max_length(8)
        self.entry.set_has_frame(False)
        self.entry.set_text(self._format(self._value))
        self.entry.set_tooltip_text(
            "ساعت و دقیقه را بنویسید (مثلاً ۱۴:۳۰ یا 930) یا با دکمه‌ها و کلیدهای بالا/پایین تغییر دهید"
        )

        plus = Gtk.Button(label="+")
        plus.set_relief(Gtk.ReliefStyle.NONE)
        plus.get_style_context().add_class("time-spin-btn")
        plus.set_can_focus(False)
        plus.set_tooltip_text("۵ دقیقه دیرتر (با Shift: ۱ دقیقه)")
        plus.connect("clicked", lambda _b: self._step_by(self._step))

        self.pack_start(minus, False, False, 0)
        self.pack_start(self.entry, True, True, 0)
        self.pack_start(plus, False, False, 0)

        self.entry.connect("key-press-event", self._on_key_press)
        self.entry.connect("focus-in-event", self._on_focus_in)
        self.entry.connect("focus-out-event", self._on_focus_out)
        self.entry.connect("activate", self._on_activate)
        self.entry.connect("scroll-event", self._on_scroll)

    @staticmethod
    def _format(value: int) -> str:
        minutes = max(0, min(TimeField.MAX_MINUTES, int(value)))
        return fa_digits(f"{minutes // 60:02d}:{minutes % 60:02d}")

    @staticmethod
    def parse_text(text: str) -> Optional[int]:
        """Parse a typed time (Persian/Arabic/ASCII digits) to minutes, or None."""
        raw = to_ascii_digits(text).strip()
        if not raw:
            return None
        # Normalise common separators (ASCII colon, Persian colon, dot, space).
        for sep in ("ː", ".", " "):
            raw = raw.replace(sep, ":")
        parts = [p for p in raw.split(":") if p != ""]
        try:
            if len(parts) == 1:
                digits = parts[0]
                if not digits.isdigit():
                    return None
                if len(digits) <= 2:
                    hour, minute = int(digits), 0
                elif len(digits) <= 4:
                    hour, minute = int(digits[:-2]), int(digits[-2:])
                else:
                    return None
            elif len(parts) == 2:
                if not (parts[0].isdigit() and parts[1].isdigit()):
                    return None
                hour, minute = int(parts[0]), int(parts[1])
            else:
                return None
        except ValueError:
            return None
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return None
        return hour * 60 + minute

    def get_value(self) -> int:
        parsed = self.parse_text(self.entry.get_text())
        return self._value if parsed is None else parsed

    def set_value(self, value: int, emit: bool = True) -> None:
        value = max(0, min(self.MAX_MINUTES, int(value)))
        changed = value != self._value
        self._value = value
        formatted = self._format(value)
        if self.entry.get_text() != formatted:
            self.entry.set_text(formatted)
            self.entry.set_position(-1)
        if emit and changed:
            self.emit("value-changed")

    def commit(self) -> None:
        """Parse the current text, reformat and emit if the value changed."""
        parsed = self.parse_text(self.entry.get_text())
        self.set_value(parsed if parsed is not None else self._value, emit=True)

    def grab_focus(self) -> bool:
        return self.entry.grab_focus()

    def _step_by(self, delta: int) -> None:
        step = delta
        if delta > 0:
            value = ((self.get_value() + delta) // step) * step
        else:
            value = ((self.get_value() - 1) // step) * step
        if value > self.MAX_MINUTES:
            value = 0
        elif value < 0:
            value = (self.MAX_MINUTES // step) * step
        self.set_value(value, emit=True)

    def _step(self, delta: int, fine: bool = False) -> None:
        self._step_by(delta * (1 if fine else self._step))

    def _on_key_press(self, _entry: Gtk.Entry, event: Gdk.EventKey) -> bool:
        fine = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        if event.keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
            self._step(1, fine)
            return True
        if event.keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
            self._step(-1, fine)
            return True
        if event.keyval == Gdk.KEY_Page_Up:
            self._step(12, fine)
            return True
        if event.keyval == Gdk.KEY_Page_Down:
            self._step(-12, fine)
            return True
        return False

    def _on_focus_in(self, _entry: Gtk.Entry, _event: Gdk.EventFocus) -> bool:
        self.get_style_context().add_class("focused")
        return False

    def _on_focus_out(self, _entry: Gtk.Entry, _event: Gdk.EventFocus) -> bool:
        self.get_style_context().remove_class("focused")
        self.commit()
        return False

    def _on_activate(self, _entry: Gtk.Entry) -> bool:
        self.commit()
        return False

    def _on_scroll(self, _widget: Gtk.Widget, event: Gdk.EventScroll) -> bool:
        fine = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        if event.direction == Gdk.ScrollDirection.UP:
            self._step(1, fine)
            return True
        if event.direction == Gdk.ScrollDirection.DOWN:
            self._step(-1, fine)
            return True
        return False


class TaskDialog(Gtk.Dialog):
    """Create or edit a task. Call ``run()`` and then ``get_result()``."""

    def __init__(
        self,
        parent: Optional[Gtk.Window],
        task: Optional[Task] = None,
        default_date: Optional[date] = None,
    ) -> None:
        editing = task is not None
        super().__init__(
            title="ویرایش کار" if editing else "کار جدید",
            transient_for=parent,
            modal=True,
            destroy_with_parent=True,
        )
        self.get_style_context().add_class("task-dialog")
        self.set_default_direction(Gtk.TextDirection.RTL)
        self.set_direction(Gtk.TextDirection.RTL)
        self.set_default_size(660, -1)
        self.set_resizable(False)
        self.set_position(Gtk.WindowPosition.CENTER_ON_PARENT)
        self._task = task
        self._result: Optional[dict[str, Any]] = None
        self._priority = task.priority if task else 2
        self._priority_buttons: dict[int, Gtk.ToggleButton] = {}
        self._updating_priority = False
        self._updating_time = False

        now = datetime.now()
        if task is not None:
            selected_date = date.fromisoformat(task.date)
            start_minutes = task.start_minutes
            end_minutes = task.end_minutes
        else:
            selected_date = default_date or date.today()
            start_minutes = 9 * 60
            end_minutes = 10 * 60
            if selected_date == now.date():
                rounded = ((now.hour * 60 + now.minute + 14) // 15) * 15
                if rounded <= 22 * 60 + 30:
                    start_minutes = rounded
                    end_minutes = min(start_minutes + 60, 23 * 60 + 59)
        self._last_duration = max(1, end_minutes - start_minutes)

        content = self.get_content_area()
        content.set_spacing(0)
        content.set_border_width(0)
        content.set_direction(Gtk.TextDirection.RTL)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        body.get_style_context().add_class("dialog-body")
        content.pack_start(body, True, True, 0)

        # ------------------------------------------------------------ header
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        icon_wrap = Gtk.Box()
        icon_wrap.get_style_context().add_class("dialog-icon-wrap")
        icon_wrap.set_size_request(44, 44)
        icon_wrap.set_valign(Gtk.Align.CENTER)
        icon = Gtk.Image.new_from_icon_name(
            "document-edit-symbolic" if editing else "list-add-symbolic",
            Gtk.IconSize.LARGE_TOOLBAR,
        )
        icon.set_halign(Gtk.Align.CENTER)
        icon.set_valign(Gtk.Align.CENTER)
        icon_wrap.pack_start(icon, True, True, 0)
        heading = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        heading.set_valign(Gtk.Align.CENTER)
        heading.set_hexpand(True)
        title_label = Gtk.Label(label="ویرایش کار" if editing else "برنامه‌ریزی یک کار جدید")
        title_label.get_style_context().add_class("dialog-title")
        title_label.set_xalign(0.0)
        sub_label = Gtk.Label(
            label=(
                "این بازهٔ زمانی را ویرایش کنید."
                if editing
                else "برای این بازهٔ زمانی یک هدف تعیین کنید."
            )
        )
        sub_label.get_style_context().add_class("dialog-sub")
        sub_label.set_xalign(0.0)
        heading.pack_start(title_label, False, False, 0)
        heading.pack_start(sub_label, False, False, 0)
        header.pack_start(icon_wrap, False, False, 0)
        header.pack_start(heading, True, True, 0)
        body.pack_start(header, False, False, 0)
        body.pack_start(self._spacer(18), False, False, 0)

        fields = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        body.pack_start(fields, False, False, 0)

        # ------------------------------------------------------------- title
        title_group = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        title_group.pack_start(self._field_label("عنوان کار"), False, False, 0)
        self.title_entry = Gtk.Entry()
        self.title_entry.get_style_context().add_class("dialog-entry")
        self.title_entry.set_placeholder_text("چه کاری باید انجام شود؟")
        self.title_entry.set_max_length(160)
        self.title_entry.set_direction(Gtk.TextDirection.RTL)
        self.title_entry.set_hexpand(True)
        if task is not None:
            self.title_entry.set_text(task.title)
        self.title_entry.connect("activate", lambda _e: self._on_save())
        title_group.pack_start(self.title_entry, False, False, 0)
        fields.pack_start(title_group, False, False, 0)

        # -------------------------------------------------------------- date
        date_group = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        date_group.pack_start(self._field_label("تاریخ"), False, False, 0)
        self.date_picker = DatePicker(selected_date)
        date_group.pack_start(self.date_picker, False, False, 0)
        fields.pack_start(date_group, False, False, 0)

        # -------------------------------------------------------------- time
        time_group = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        time_group.pack_start(self._field_label("زمان"), False, False, 0)
        time_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=9)
        time_row.set_direction(Gtk.TextDirection.RTL)

        self.start_field = TimeField(start_minutes)
        self.end_field = TimeField(end_minutes)

        from_label = self._range_label("از")
        to_label = self._range_label("تا")

        time_row.pack_start(from_label, False, False, 0)
        time_row.pack_start(self.start_field, False, False, 0)
        time_row.pack_start(to_label, False, False, 0)
        time_row.pack_start(self.end_field, False, False, 0)

        self.duration_chip = Gtk.Label(label="")
        self.duration_chip.get_style_context().add_class("duration-chip")
        self.duration_chip.set_valign(Gtk.Align.CENTER)
        self.duration_chip.set_margin_start(6)
        time_row.pack_end(self.duration_chip, False, False, 0)
        time_group.pack_start(time_row, False, False, 0)

        # One-click start / duration helpers --------------------------------
        quick_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        quick_row.set_direction(Gtk.TextDirection.RTL)
        quick_label = Gtk.Label(label="تنظیم سریع:")
        quick_label.get_style_context().add_class("quick-label")
        quick_label.set_valign(Gtk.Align.CENTER)
        quick_row.pack_start(quick_label, False, False, 0)

        now_btn = self._quick_button("اکنون", "شروع از ساعت فعلی", lambda _b: self._use_now())
        quick_row.pack_start(now_btn, False, False, 0)
        for minutes, label in (
            (30, "۳۰ دقیقه"),
            (60, "۱ ساعت"),
            (90, "۱٫۵ ساعت"),
            (120, "۲ ساعت"),
        ):
            btn = self._quick_button(
                label, f"تنظیم مدت کار به {label}", lambda _b, m=minutes: self._set_duration(m)
            )
            quick_row.pack_start(btn, False, False, 0)
        time_group.pack_start(quick_row, False, False, 0)
        fields.pack_start(time_group, False, False, 0)

        self.start_field.connect("value-changed", lambda _f: self._on_time_changed("start"))
        self.end_field.connect("value-changed", lambda _f: self._on_time_changed("end"))
        self.start_field.entry.connect("activate", lambda _e: self._on_save())
        self.end_field.entry.connect("activate", lambda _e: self._on_save())
        self._update_duration_chip()

        # ---------------------------------------------------------- priority
        priority_group = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        priority_group.pack_start(self._field_label("اولویت"), False, False, 0)
        priority_row = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL, spacing=8, homogeneous=True
        )
        labels = {1: "P1 · زیاد", 2: "P2 · متوسط", 3: "P3 · کم"}
        for value in (1, 2, 3):
            button = Gtk.ToggleButton()
            button.get_style_context().add_class("priority-option")
            button.get_style_context().add_class(f"p{value}")
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            inner.set_halign(Gtk.Align.CENTER)
            dot = Gtk.Label(label="●")
            dot.get_style_context().add_class("p-dot")
            text = Gtk.Label(label=labels[value])
            text.set_tooltip_text(f"اولویت P{value}: {PRIORITY_LABELS[value]}")
            inner.pack_start(dot, False, False, 0)
            inner.pack_start(text, False, False, 0)
            button.add(inner)
            button.set_active(value == self._priority)
            button.connect("toggled", self._on_priority_toggled, value)
            priority_row.pack_start(button, True, True, 0)
            self._priority_buttons[value] = button
        priority_group.pack_start(priority_row, False, False, 0)
        fields.pack_start(priority_group, False, False, 0)

        # ------------------------------------------------------------- error
        self.error_label = Gtk.Label()
        self.error_label.get_style_context().add_class("form-error")
        self.error_label.set_xalign(0.0)
        self.error_label.set_line_wrap(True)
        self.error_label.set_max_width_chars(56)
        self.error_label.set_no_show_all(True)
        self.error_label.set_margin_top(12)
        body.pack_start(self.error_label, False, False, 0)

        # ------------------------------------------------------------ footer
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        footer.set_direction(Gtk.TextDirection.RTL)
        footer.get_style_context().add_class("dialog-footer")
        hint = Gtk.Label(label="ذخیره: Enter   ·   بستن: Esc")
        hint.get_style_context().add_class("dialog-hint")
        hint.set_xalign(0.0)
        footer.pack_start(hint, True, True, 0)

        cancel = Gtk.Button(label="انصراف")
        cancel.get_style_context().add_class("secondary-button")
        cancel.connect("clicked", lambda _b: self.response(Gtk.ResponseType.CANCEL))
        save = Gtk.Button()
        save.get_style_context().add_class("primary-button")
        save.set_can_default(True)
        save_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        save_icon = Gtk.Image.new_from_icon_name(
            "object-select-symbolic", Gtk.IconSize.MENU
        )
        save_label = Gtk.Label(label="ذخیرهٔ تغییرات" if editing else "افزودن کار")
        save_box.pack_start(save_icon, False, False, 0)
        save_box.pack_start(save_label, False, False, 0)
        save.add(save_box)
        save.connect("clicked", lambda _b: self._on_save())
        cancel.set_size_request(92, -1)
        footer.pack_end(save, False, False, 0)
        footer.pack_end(cancel, False, False, 0)
        content.pack_end(footer, False, False, 0)

        self.connect("key-press-event", self._on_key_press)
        self.show_all()
        self.error_label.hide()
        save.grab_default()
        self.title_entry.grab_focus()

    # ----------------------------------------------------------- builders
    @staticmethod
    def _spacer(height: int) -> Gtk.Box:
        box = Gtk.Box()
        box.set_size_request(-1, height)
        return box

    @staticmethod
    def _field_label(text: str) -> Gtk.Label:
        label = Gtk.Label(label=text)
        label.get_style_context().add_class("field-label")
        label.set_xalign(0.0)
        return label

    @staticmethod
    def _range_label(text: str) -> Gtk.Label:
        label = Gtk.Label(label=text)
        label.get_style_context().add_class("from-to-label")
        label.set_valign(Gtk.Align.CENTER)
        return label

    @staticmethod
    def _quick_button(label: str, tooltip: str, callback: Callable[[Gtk.Button], None]) -> Gtk.Button:
        button = Gtk.Button(label=label)
        button.set_relief(Gtk.ReliefStyle.NONE)
        button.get_style_context().add_class("quick-time-btn")
        button.set_tooltip_text(tooltip)
        button.connect("clicked", callback)
        return button

    # ------------------------------------------------------------- events
    def _on_priority_toggled(self, button: Gtk.ToggleButton, value: int) -> None:
        if self._updating_priority:
            return
        self._updating_priority = True
        try:
            if button.get_active():
                self._priority = value
                for other_value, other in self._priority_buttons.items():
                    if other_value != value:
                        other.set_active(False)
            elif self._priority == value:
                button.set_active(True)
        finally:
            self._updating_priority = False

    def _time_values(self) -> tuple[int, int]:
        return self.start_field.get_value(), self.end_field.get_value()

    def _set_time(self, start: int, end: int) -> None:
        self._updating_time = True
        try:
            self.start_field.set_value(start, emit=False)
            self.end_field.set_value(end, emit=False)
        finally:
            self._updating_time = False
        if end > start:
            self._last_duration = end - start
        self._update_duration_chip()

    def _on_time_changed(self, changed: str) -> None:
        if self._updating_time:
            return
        start, end = self._time_values()
        if changed == "start":
            # Keep the task duration when the start time is moved.
            duration = self._last_duration
            end = min(start + duration, TimeField.MAX_MINUTES)
            if end <= start:
                start = max(0, end - duration)
            self.start_field.set_value(start, emit=False)
            self.end_field.set_value(end, emit=False)
        elif end <= start:
            # Pull the start back so the entered end time is respected.
            if end == 0:
                start, end = 0, min(self._last_duration, TimeField.MAX_MINUTES)
            else:
                start = max(0, end - self._last_duration)
            self.start_field.set_value(start, emit=False)
            self.end_field.set_value(end, emit=False)
        if end > start:
            self._last_duration = end - start
        self._update_duration_chip()

    def _set_duration(self, minutes: int) -> None:
        start, _end = self._time_values()
        if start + minutes > TimeField.MAX_MINUTES:
            start = max(0, TimeField.MAX_MINUTES - minutes)
        end = min(start + minutes, TimeField.MAX_MINUTES)
        self._set_time(start, end)

    def _use_now(self) -> None:
        now = datetime.now()
        current = now.hour * 60 + now.minute
        start = min((current // 5) * 5, TimeField.MAX_MINUTES - 30)
        duration = self._last_duration
        end = min(start + duration, TimeField.MAX_MINUTES)
        self._set_time(start, end)

    def _update_duration_chip(self) -> None:
        start, end = self._time_values()
        context = self.duration_chip.get_style_context()
        if end <= start:
            self.duration_chip.set_text("زمان پایان باید بعد از شروع باشد")
            if not context.has_class("bad"):
                context.add_class("bad")
        else:
            self.duration_chip.set_text(format_duration(end - start))
            if context.has_class("bad"):
                context.remove_class("bad")

    def _show_error(self, message: str) -> None:
        self.error_label.set_text(message)
        self.error_label.show()

    def _on_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self.response(Gtk.ResponseType.CANCEL)
            return True
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and (
            event.state & Gdk.ModifierType.CONTROL_MASK
        ):
            self._on_save()
            return True
        return False

    def _on_save(self) -> None:
        title = self.title_entry.get_text().strip()
        if not title:
            self._show_error("لطفاً پیش از ذخیره، عنوان کار را وارد کنید.")
            self.title_entry.grab_focus()
            return
        self.start_field.commit()
        self.end_field.commit()
        start, end = self._time_values()
        if end <= start:
            self._show_error("زمان پایان باید بعد از زمان شروع باشد.")
            self.end_field.grab_focus()
            return
        selected_date = self.date_picker.get_date()
        self._result = {
            "title": title,
            "date": selected_date.isoformat(),
            "start_minutes": start,
            "end_minutes": end,
            "priority": self._priority,
        }
        self.response(Gtk.ResponseType.OK)

    # ------------------------------------------------------------ results
    def get_result(self) -> Optional[dict[str, Any]]:
        return self._result


def show_error_dialog(parent: Optional[Gtk.Window], title: str, detail: str) -> None:
    dialog = Gtk.MessageDialog(
        transient_for=parent,
        modal=True,
        message_type=Gtk.MessageType.ERROR,
        buttons=Gtk.ButtonsType.NONE,
        text=title,
    )
    dialog.set_default_direction(Gtk.TextDirection.RTL)
    dialog.set_direction(Gtk.TextDirection.RTL)
    dialog.format_secondary_text(detail)
    dialog.add_button("بستن", Gtk.ResponseType.OK)
    dialog.run()
    dialog.destroy()
