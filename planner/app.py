"""GTK user interface for Planner."""

from __future__ import annotations

import os
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable, Optional

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")

from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango  # noqa: E402

from . import APP_ID, APP_NAME, APP_VERSION  # noqa: E402
from .jalali import (  # noqa: E402
    JALALI_MONTHS,
    WEEKDAY_NAMES,
    fa_digits,
    fa_num,
    fa_percent,
    format_jalali_long,
    jalali_week_number,
    jalali_weekday,
    to_jalali,
)
from .dialogs import TaskDialog, show_error_dialog  # noqa: E402
from .models import PRIORITY_LABELS, Task, ValidationError  # noqa: E402
from .stats import (  # noqa: E402
    completed_count,
    format_day_range,
    format_duration,
    free_intervals,
    free_minutes,
    group_by_date,
    occupied_minutes,
    success_percent,
    success_phrase,
    timeline_scroll_minute,
    total_planned_minutes,
    week_days,
    week_start,
)
from .store import Store, StoreError  # noqa: E402
from .theme import CSS, GOLD, INK  # noqa: E402
from .widgets import MiniBar, MiniCalendar, SuccessRing, TimelineCanvas, WeekBars  # noqa: E402

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
ICON_PATH = ASSETS_DIR / "icon.svg"


def _flat(button: Gtk.Button) -> Gtk.Button:
    button.set_relief(Gtk.ReliefStyle.NONE)
    return button


def _vspacer(height: int) -> Gtk.Box:
    box = Gtk.Box()
    box.set_size_request(-1, height)
    return box


def _hspacer(width: int) -> Gtk.Box:
    box = Gtk.Box()
    box.set_size_request(width, -1)
    return box


def _period_range(view: str, day: date) -> str:
    if view == "day":
        return day.isoformat()
    start = week_start(day)
    return f"{start.isoformat()}..{(start + timedelta(days=6)).isoformat()}"


class PlannerWindow(Gtk.ApplicationWindow):
    """Main window. The content area is rebuilt from state for each change."""

    def __init__(self, application: Gtk.Application, store: Store) -> None:
        super().__init__(application=application)
        self.store = store
        self.today = date.today()
        self.selected_date = self.today
        self.view = "day"

        self._toast_revealer: Optional[Gtk.Revealer] = None
        self._toast_timer_id: int = 0
        self._clock_timer_id: int = 0
        self._task_scroller: Optional[Gtk.ScrolledWindow] = None
        self._timeline_scroller: Optional[Gtk.ScrolledWindow] = None
        self._timeline_canvas: Optional[TimelineCanvas] = None
        self._task_stack: Optional[Gtk.Stack] = None
        self._task_page_name: str = "empty"
        self._week_scrollers: dict[str, Gtk.Adjustment] = {}
        self._nav_buttons: dict[str, Gtk.Button] = {}

        self.set_title("برنامه‌ریز — تقویم شمسی")
        self.get_style_context().add_class("main-window")
        Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
        self.set_direction(Gtk.TextDirection.RTL)
        default_w, default_h = 1400, 880
        display = Gdk.Display.get_default()
        if display is not None:
            monitor = display.get_primary_monitor() or display.get_monitor(0)
            if monitor is not None:
                workarea = monitor.get_workarea()
                if workarea.width > 0 and workarea.height > 0:
                    default_w = max(1180, min(1400, workarea.width - 60))
                    default_h = max(660, min(880, workarea.height - 70))
        self.set_default_size(default_w, default_h)
        self.set_size_request(1180, 660)
        self.set_position(Gtk.WindowPosition.CENTER)
        try:
            self.set_icon(
                GdkPixbuf.Pixbuf.new_from_file_at_size(str(ICON_PATH), 128, 128)
            )
        except Exception:
            pass

        self.overlay = Gtk.Overlay()
        self.add(self.overlay)

        root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.overlay.add(root)
        root.pack_start(self._build_sidebar(), False, False, 0)

        self.content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.content.set_hexpand(True)
        self.content.set_vexpand(True)
        root.pack_start(self.content, True, True, 0)

        self.connect("key-press-event", self._on_key_press)
        self.connect("delete-event", self._on_delete)
        self._clock_timer_id = GLib.timeout_add_seconds(30, self._on_clock_tick)

        self.rebuild()
        self.show_all()
        if self._task_stack is not None:
            self._task_stack.set_visible_child_name(self._task_page_name)

        if self.store.load_warning:
            warning = self.store.load_warning
            GLib.idle_add(self._show_startup_warning, warning)

    # ================================================================ sidebar
    def _build_sidebar(self) -> Gtk.Box:
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        sidebar.get_style_context().add_class("sidebar")
        sidebar.set_size_request(256, -1)
        sidebar.set_hexpand(False)

        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        inner.set_margin_start(20)
        inner.set_margin_end(20)
        inner.set_margin_top(22)
        inner.set_margin_bottom(18)
        sidebar.pack_start(inner, True, True, 0)

        # Brand -------------------------------------------------------------
        brand = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        try:
            logo = GdkPixbuf.Pixbuf.new_from_file_at_size(str(ICON_PATH), 42, 42)
            logo_image = Gtk.Image.new_from_pixbuf(logo)
        except Exception:
            logo_image = Gtk.Image.new_from_icon_name(
                "x-office-calendar-symbolic", Gtk.IconSize.LARGE_TOOLBAR
            )
        logo_image.set_valign(Gtk.Align.CENTER)
        brand_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        brand_text.set_valign(Gtk.Align.CENTER)
        brand_title = Gtk.Label(label="برنامه‌ریز")
        brand_title.get_style_context().add_class("brand-title")
        brand_title.set_xalign(0.0)
        brand_sub = Gtk.Label(label="برنامهٔ روزانه و هفتگی")
        brand_sub.get_style_context().add_class("brand-sub")
        brand_sub.set_xalign(0.0)
        brand_text.pack_start(brand_title, False, False, 0)
        brand_text.pack_start(brand_sub, False, False, 0)
        brand.pack_start(logo_image, False, False, 0)
        brand.pack_start(brand_text, False, False, 0)
        inner.pack_start(brand, False, False, 0)
        inner.pack_start(_vspacer(26), False, False, 0)

        # Primary navigation ------------------------------------------------
        side_label = Gtk.Label(label="برنامه")
        side_label.get_style_context().add_class("side-label")
        side_label.set_xalign(0.0)
        inner.pack_start(side_label, False, False, 0)
        inner.pack_start(_vspacer(8), False, False, 0)

        self._nav_buttons["day"] = self._make_nav_button(
            "روز", "view-list-symbolic", "نمای روز (Ctrl+1)", lambda: self._set_view("day")
        )
        self._nav_buttons["week"] = self._make_nav_button(
            "هفته", "view-grid-symbolic", "نمای هفته (Ctrl+2)", lambda: self._set_view("week")
        )
        inner.pack_start(self._nav_buttons["day"], False, False, 0)
        inner.pack_start(_vspacer(5), False, False, 0)
        inner.pack_start(self._nav_buttons["week"], False, False, 0)
        inner.pack_start(_vspacer(18), False, False, 0)

        divider = Gtk.Box()
        divider.get_style_context().add_class("sidebar-divider")
        divider.set_size_request(-1, 1)
        inner.pack_start(divider, False, False, 0)
        inner.pack_start(_vspacer(14), False, False, 0)

        # Mini calendar -----------------------------------------------------
        cal_label = Gtk.Label(label="تقویم")
        cal_label.get_style_context().add_class("side-label")
        cal_label.set_xalign(0.0)
        inner.pack_start(cal_label, False, False, 0)
        inner.pack_start(_vspacer(7), False, False, 0)
        self.mini_calendar = MiniCalendar()
        self.mini_calendar.set_size_request(216, 248)
        self.mini_calendar.connect("date-selected", self._on_calendar_date_selected)
        inner.pack_start(self.mini_calendar, False, False, 0)
        inner.pack_start(_vspacer(16), False, False, 0)

        # Week snapshot -----------------------------------------------------
        self._side_week_label = Gtk.Label(label="این هفته")
        self._side_week_label.get_style_context().add_class("side-label")
        self._side_week_label.set_xalign(0.0)
        inner.pack_start(self._side_week_label, False, False, 0)
        inner.pack_start(_vspacer(7), False, False, 0)

        snapshot = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        snapshot.get_style_context().add_class("side-week-card")
        snap_top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._side_week_count = Gtk.Label(label="هنوز کاری ثبت نشده")
        self._side_week_count.get_style_context().add_class("side-week-title")
        self._side_week_count.set_xalign(0.0)
        self._side_week_pct = Gtk.Label(label="٪۰")
        self._side_week_pct.get_style_context().add_class("nav-pill")
        snap_top.pack_start(self._side_week_count, True, True, 0)
        snap_top.pack_end(self._side_week_pct, False, False, 0)
        snapshot.pack_start(snap_top, False, False, 0)
        self._side_week_progress = Gtk.ProgressBar()
        self._side_week_progress.get_style_context().add_class("side-progress")
        self._side_week_progress.set_show_text(False)
        self._side_week_progress.set_size_request(-1, 5)
        snapshot.pack_start(self._side_week_progress, False, False, 0)
        self._side_week_sub = Gtk.Label(label="برای خودت کاری ارزشمند برنامه‌ریزی کن")
        self._side_week_sub.get_style_context().add_class("offline-sub")
        self._side_week_sub.set_xalign(0.0)
        self._side_week_sub.set_ellipsize(Pango.EllipsizeMode.END)
        snapshot.pack_start(self._side_week_sub, False, False, 0)
        inner.pack_start(snapshot, False, False, 0)

        inner.pack_end(self._build_offline_card(), False, False, 0)
        return sidebar

    def _make_nav_button(
        self, label: str, icon_name: str, tooltip: str, callback: Callable[[], None]
    ) -> Gtk.Button:
        button = _flat(Gtk.Button())
        button.get_style_context().add_class("nav-button")
        button.set_tooltip_text(tooltip)
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        icon = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.MENU)
        text = Gtk.Label(label=label)
        text.set_xalign(0.0)
        text.set_hexpand(True)
        box.pack_start(icon, False, False, 0)
        box.pack_start(text, True, True, 0)
        button.add(box)
        button.connect("clicked", lambda _b: callback())
        return button

    def _build_offline_card(self) -> Gtk.Box:
        card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        card.get_style_context().add_class("offline-card")
        icon_wrap = Gtk.Box()
        icon_wrap.get_style_context().add_class("offline-icon")
        icon_wrap.set_size_request(32, 32)
        icon_wrap.set_valign(Gtk.Align.CENTER)
        icon = Gtk.Image.new_from_icon_name("channel-secure-symbolic", Gtk.IconSize.MENU)
        icon.set_halign(Gtk.Align.CENTER)
        icon.set_valign(Gtk.Align.CENTER)
        icon_wrap.pack_start(icon, True, True, 0)
        text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        text_box.set_valign(Gtk.Align.CENTER)
        title = Gtk.Label(label="آفلاین و خصوصی")
        title.get_style_context().add_class("offline-title")
        title.set_xalign(0.0)
        sub = Gtk.Label(label="داده‌ها فقط روی همین دستگاه می‌مانند")
        sub.get_style_context().add_class("offline-sub")
        sub.set_xalign(0.0)
        sub.set_ellipsize(Pango.EllipsizeMode.END)
        text_box.pack_start(title, False, False, 0)
        text_box.pack_start(sub, False, False, 0)
        card.pack_start(icon_wrap, False, False, 0)
        card.pack_start(text_box, True, True, 0)
        card.set_tooltip_text(f"ذخیرهٔ محلی در {self.store.path}")
        return card

    def _update_sidebar(self, reset_calendar: bool = False) -> None:
        for name, button in self._nav_buttons.items():
            context = button.get_style_context()
            if name == self.view:
                context.add_class("active")
            else:
                context.remove_class("active")

        # Week snapshot for the week in view.
        start = week_start(self.selected_date)
        end = start + timedelta(days=6)
        start_iso, end_iso = start.isoformat(), end.isoformat()
        tasks = [task for task in self.store.tasks if start_iso <= task.date <= end_iso]
        total = len(tasks)
        done = completed_count(tasks)
        pct = success_percent(tasks)
        current_week = start == week_start(self.today)
        self._side_week_label.set_text("این هفته" if current_week else "هفتهٔ نمایش‌داده‌شده")
        self._side_week_count.set_text(f"{fa_num(done)} از {fa_num(total)} انجام شده" if total else "هنوز کاری ثبت نشده")
        self._side_week_pct.set_text(fa_percent(pct))
        progress_ctx = self._side_week_progress.get_style_context()
        self._side_week_progress.set_fraction(done / total if total else 0.0)
        pill_ctx = self._side_week_pct.get_style_context()
        if total and pct == 100:
            if not pill_ctx.has_class("active"):
                pill_ctx.add_class("active")
            if not progress_ctx.has_class("done"):
                progress_ctx.add_class("done")
        else:
            if pill_ctx.has_class("active"):
                pill_ctx.remove_class("active")
            if progress_ctx.has_class("done"):
                progress_ctx.remove_class("done")
        if total:
            self._side_week_sub.set_text(
                f"{format_duration(total_planned_minutes(tasks))} برنامه‌ریزی‌شده · {fa_num(total)} کار"
            )
        else:
            self._side_week_sub.set_text("برای خودت کاری ارزشمند برنامه‌ریزی کن")

        # Calendar.
        if reset_calendar:
            view_year, view_month, _ = to_jalali(self.selected_date)
        else:
            view_year, view_month = self.mini_calendar.get_view()
        self.mini_calendar.set_state(
            self.selected_date,
            view_year,
            view_month,
            group_by_date(self.store.tasks),
            today=self.today,
        )

    # ================================================================ rebuild
    def rebuild(self, preserve_scroll: bool = False, reset_calendar: bool = False) -> None:
        self.today = date.today()
        saved_day = self._capture_day_scroll() if preserve_scroll and self.view == "day" else None
        saved_week = self._capture_week_scroll() if preserve_scroll and self.view == "week" else None

        for child in list(self.content.get_children()):
            self.content.remove(child)

        self._task_scroller = None
        self._timeline_scroller = None
        self._timeline_canvas = None
        self._task_stack = None
        self._week_scrollers = {}

        if self.view == "day":
            view = self._build_day_view()
        else:
            view = self._build_week_view()
        self.content.pack_start(view, True, True, 0)
        self._update_sidebar(reset_calendar=reset_calendar)
        self.content.show_all()
        if self._task_stack is not None:
            self._task_stack.set_visible_child_name(self._task_page_name)

        if saved_day is not None:
            GLib.timeout_add(40, self._restore_day_scroll, saved_day)
        elif saved_week is not None:
            GLib.timeout_add(40, self._restore_week_scroll, saved_week)
        elif self.view == "day":
            self._schedule_timeline_scroll()

    def _capture_day_scroll(self) -> Optional[dict[str, float]]:
        state: dict[str, float] = {}
        if self._task_scroller is not None:
            state["tasks"] = self._task_scroller.get_vadjustment().get_value()
        if self._timeline_scroller is not None:
            state["timeline"] = self._timeline_scroller.get_vadjustment().get_value()
        return state or None

    def _capture_week_scroll(self) -> dict[str, float]:
        values: dict[str, float] = {}
        for iso, adjustment in self._week_scrollers.items():
            values[iso] = adjustment.get_value()
        return values

    def _restore_day_scroll(self, state: dict[str, float]) -> bool:
        if self._task_scroller is not None and "tasks" in state:
            adjustment = self._task_scroller.get_vadjustment()
            maximum = max(0.0, adjustment.get_upper() - adjustment.get_page_size())
            adjustment.set_value(min(state["tasks"], maximum))
        if self._timeline_scroller is not None and "timeline" in state:
            adjustment = self._timeline_scroller.get_vadjustment()
            maximum = max(0.0, adjustment.get_upper() - adjustment.get_page_size())
            adjustment.set_value(min(state["timeline"], maximum))
        return False

    def _restore_week_scroll(self, state: dict[str, float]) -> bool:
        for iso, value in state.items():
            adjustment = self._week_scrollers.get(iso)
            if adjustment is not None:
                maximum = max(0.0, adjustment.get_upper() - adjustment.get_page_size())
                adjustment.set_value(min(value, maximum))
        return False

    def _schedule_timeline_scroll(self) -> None:
        if self._timeline_canvas is None or self._timeline_scroller is None:
            return
        tasks = self._tasks_for(self.selected_date)
        target_minute = timeline_scroll_minute(
            tasks,
            self.selected_date,
            self.today,
            self._now_minutes(),
        )
        # Start on a clean hour line so no hour label is half-clipped at the top.
        aligned_minute = (target_minute // 60) * 60
        pixel = self._timeline_canvas.minute_to_y(aligned_minute) - self._timeline_canvas.TOP
        GLib.timeout_add(60, self._apply_timeline_scroll, pixel)

    def _apply_timeline_scroll(self, pixel: float) -> bool:
        if self._timeline_scroller is None:
            return False
        adjustment = self._timeline_scroller.get_vadjustment()
        maximum = max(0.0, adjustment.get_upper() - adjustment.get_page_size())
        adjustment.set_value(max(0.0, min(pixel, maximum)))
        return False

    @staticmethod
    def _now_minutes() -> int:
        now = datetime.now()
        return now.hour * 60 + now.minute

    def _tasks_for(self, day: date) -> list[Task]:
        return self.store.tasks_for_date(day.isoformat())

    # ================================================================= header
    def _build_header(
        self,
        eyebrow: str,
        title: str,
        *,
        is_period_today: bool,
        prev_tooltip: str,
        next_tooltip: str,
        on_prev: Callable[[], None],
        on_next: Callable[[], None],
        add_date: date,
    ) -> Gtk.Box:
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        left.set_hexpand(True)
        eyebrow_label = Gtk.Label(label=eyebrow)
        eyebrow_label.get_style_context().add_class("eyebrow")
        eyebrow_label.set_xalign(0.0)
        title_label = Gtk.Label(label=title)
        title_label.get_style_context().add_class("page-title")
        title_label.set_xalign(0.0)
        title_label.set_ellipsize(Pango.EllipsizeMode.END)
        left.pack_start(eyebrow_label, False, False, 0)
        left.pack_start(title_label, False, False, 0)
        header.pack_start(left, True, True, 0)

        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        controls.set_valign(Gtk.Align.CENTER)
        prev_button = self._nav_arrow("go-previous-symbolic", prev_tooltip, on_prev)
        today_button = _flat(Gtk.Button(label="امروز"))
        today_button.get_style_context().add_class("today-chip")
        if is_period_today:
            today_button.get_style_context().add_class("is-today")
        today_button.set_tooltip_text("رفتن به امروز (Ctrl+T)")
        today_button.connect("clicked", lambda _b: self._go_today())
        next_button = self._nav_arrow("go-next-symbolic", next_tooltip, on_next)
        controls.pack_start(prev_button, False, False, 0)
        controls.pack_start(today_button, False, False, 0)
        controls.pack_start(next_button, False, False, 0)

        add_button = self._primary_button(
            "کار جدید", "list-add-symbolic", lambda: self._open_new_task_for(add_date)
        )
        add_button.set_tooltip_text("ساخت کار جدید (Ctrl+N)")
        add_button.set_margin_start(8)
        controls.pack_start(add_button, False, False, 0)
        header.pack_end(controls, False, False, 0)
        return header

    def _nav_arrow(
        self, icon_name: str, tooltip: str, callback: Callable[[], None]
    ) -> Gtk.Button:
        button = _flat(Gtk.Button())
        button.get_style_context().add_class("nav-arrow")
        button.set_size_request(34, 34)
        image = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.MENU)
        button.add(image)
        button.set_tooltip_text(tooltip)
        button.connect("clicked", lambda _b: callback())
        return button

    def _primary_button(
        self, label: str, icon_name: Optional[str], callback: Callable[[], None]
    ) -> Gtk.Button:
        button = _flat(Gtk.Button())
        button.get_style_context().add_class("primary-button")
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        if icon_name:
            image = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.MENU)
            box.pack_start(image, False, False, 0)
        text = Gtk.Label(label=label)
        box.pack_start(text, False, False, 0)
        button.add(box)
        button.connect("clicked", lambda _b: callback())
        return button

    # =============================================================== day view
    def _build_day_view(self) -> Gtk.Box:
        day = self.selected_date
        tasks = self._tasks_for(day)
        week_number = jalali_week_number(day)

        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        wrapper.set_margin_start(28)
        wrapper.set_margin_end(28)
        wrapper.set_margin_top(22)
        wrapper.set_margin_bottom(22)

        if day == self.today:
            eyebrow = f"امروز  ·  هفتهٔ {fa_num(week_number)}"
        else:
            eyebrow = f"نمای روز  ·  هفتهٔ {fa_num(week_number)}"
        title = format_jalali_long(day)
        header = self._build_header(
            eyebrow,
            title,
            is_period_today=day == self.today,
            prev_tooltip="روز قبل (Alt+→)",
            next_tooltip="روز بعد (Alt+←)",
            on_prev=lambda: self._shift_day(-1),
            on_next=lambda: self._shift_day(1),
            add_date=day,
        )
        wrapper.pack_start(header, False, False, 0)
        wrapper.pack_start(_vspacer(15), False, False, 0)
        wrapper.pack_start(self._build_day_stats(tasks), False, False, 0)
        wrapper.pack_start(_vspacer(16), False, False, 0)

        body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16, homogeneous=True)
        body.set_vexpand(True)
        body.pack_start(self._build_task_card(tasks, day), True, True, 0)
        body.pack_start(self._build_timeline_card(tasks, day), True, True, 0)
        wrapper.pack_start(body, True, True, 0)
        return wrapper

    def _build_day_stats(self, tasks: list[Task]) -> Gtk.Box:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14, homogeneous=True)

        # Success card (dark hero) ------------------------------------------
        hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        hero.get_style_context().add_class("stat-card")
        hero.get_style_context().add_class("hero")
        hero_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        hero_text.set_valign(Gtk.Align.CENTER)
        hero_text.set_hexpand(True)
        label = Gtk.Label(label="پیشرفت روز")
        label.get_style_context().add_class("stat-label")
        label.set_xalign(0.0)
        title = Gtk.Label(label=success_phrase(tasks))
        title.get_style_context().add_class("stat-title")
        title.set_xalign(0.0)
        title.set_ellipsize(Pango.EllipsizeMode.END)
        total = len(tasks)
        done = completed_count(tasks)
        sub_text = f"{fa_num(done)} از {fa_num(total)} کار انجام شده" if total else "هنوز کاری برنامه‌ریزی نشده"
        sub = Gtk.Label(label=sub_text)
        sub.get_style_context().add_class("stat-sub")
        sub.set_xalign(0.0)
        hero_text.pack_start(label, False, False, 0)
        hero_text.pack_start(title, False, False, 0)
        hero_text.pack_start(sub, False, False, 0)
        percent = success_percent(tasks)
        ring = SuccessRing(70)
        ring.set_value(percent, complete=bool(total and percent == 100))
        hero.pack_start(hero_text, True, True, 0)
        hero.pack_start(ring, False, False, 0)
        row.pack_start(hero, True, True, 0)

        # Scheduled card ----------------------------------------------------
        scheduled = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        scheduled.get_style_context().add_class("stat-card")
        scheduled_icon = self._stat_icon("alarm-symbolic", "amber")
        scheduled_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        scheduled_text.set_valign(Gtk.Align.CENTER)
        scheduled_text.set_hexpand(True)
        s_label = Gtk.Label(label="زمان برنامه‌ریزی‌شده")
        s_label.get_style_context().add_class("stat-label")
        s_label.set_xalign(0.0)
        s_value = Gtk.Label(label=format_duration(total_planned_minutes(tasks)))
        s_value.get_style_context().add_class("stat-value")
        s_value.set_xalign(0.0)
        s_sub = Gtk.Label(
            label=(
                "هنوز چیزی برنامه‌ریزی نشده"
                if total == 0
                else f"{fa_num(total)} کار در برنامه"
            )
        )
        s_sub.get_style_context().add_class("stat-sub")
        s_sub.set_xalign(0.0)
        s_sub.set_ellipsize(Pango.EllipsizeMode.END)
        scheduled_text.pack_start(s_label, False, False, 0)
        scheduled_text.pack_start(s_value, False, False, 0)
        scheduled_text.pack_start(s_sub, False, False, 0)
        scheduled.pack_start(scheduled_icon, False, False, 0)
        scheduled.pack_start(scheduled_text, True, True, 0)
        row.pack_start(scheduled, True, True, 0)

        # Open time card ----------------------------------------------------
        open_card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        open_card.get_style_context().add_class("stat-card")
        open_icon = self._stat_icon("weather-clear-symbolic", "sage")
        open_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        open_text.set_valign(Gtk.Align.CENTER)
        open_text.set_hexpand(True)
        o_label = Gtk.Label(label="زمان آزاد")
        o_label.get_style_context().add_class("stat-label")
        o_label.set_xalign(0.0)
        o_value = Gtk.Label(label=format_duration(free_minutes(tasks)))
        o_value.get_style_context().add_class("stat-value")
        o_value.set_xalign(0.0)
        windows = len(free_intervals(tasks))
        if total == 0:
            o_sub_text = "کل روز آزاد است"
        elif windows == 1:
            o_sub_text = "۱ بازهٔ آزاد"
        else:
            o_sub_text = f"{fa_num(windows)} بازهٔ آزاد"
        o_sub = Gtk.Label(label=o_sub_text)
        o_sub.get_style_context().add_class("stat-sub")
        o_sub.set_xalign(0.0)
        o_sub.set_ellipsize(Pango.EllipsizeMode.END)
        open_text.pack_start(o_label, False, False, 0)
        open_text.pack_start(o_value, False, False, 0)
        open_text.pack_start(o_sub, False, False, 0)
        open_card.pack_start(open_icon, False, False, 0)
        open_card.pack_start(open_text, True, True, 0)
        row.pack_start(open_card, True, True, 0)
        return row

    @staticmethod
    def _stat_icon(icon_name: str, color_class: str) -> Gtk.Box:
        wrap = Gtk.Box()
        wrap.get_style_context().add_class("stat-icon-wrap")
        wrap.get_style_context().add_class(color_class)
        wrap.set_size_request(42, 42)
        wrap.set_valign(Gtk.Align.CENTER)
        image = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.LARGE_TOOLBAR)
        image.set_halign(Gtk.Align.CENTER)
        image.set_valign(Gtk.Align.CENTER)
        wrap.pack_start(image, True, True, 0)
        return wrap

    # -------------------------------------------------------------- task card
    def _build_task_card(self, tasks: list[Task], day: date) -> Gtk.Box:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.get_style_context().add_class("card")
        card.set_hexpand(True)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=9)
        header.get_style_context().add_class("card-header")
        title = Gtk.Label(label="کارها")
        title.get_style_context().add_class("card-title")
        title.set_xalign(0.0)
        count = Gtk.Label(label=f"{fa_num(len(tasks))} کار")
        count.get_style_context().add_class("count-pill")
        count.set_valign(Gtk.Align.CENTER)
        note = Gtk.Label(label="به ترتیب زمان شروع")
        note.get_style_context().add_class("sort-note")
        note.set_valign(Gtk.Align.CENTER)
        header.pack_start(title, False, False, 0)
        header.pack_start(count, False, False, 0)
        header.pack_end(note, False, False, 0)
        card.pack_start(header, False, False, 0)
        card.pack_start(self._hairline(), False, False, 0)

        stack = Gtk.Stack()
        stack.set_vexpand(True)
        stack.set_hexpand(True)
        self._task_stack = stack
        self._task_page_name = "list" if tasks else "empty"
        stack.add_named(self._build_empty_tasks(day), "empty")

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)
        scrolled.set_overlay_scrolling(True)
        scrolled.get_style_context().add_class("task-scroll")
        listbox = Gtk.ListBox()
        listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        listbox.get_style_context().add_class("task-list")
        listbox.set_margin_top(3)
        listbox.set_margin_bottom(7)
        for task in tasks:
            listbox.add(self._build_task_row(task))
        scrolled.add(listbox)
        self._task_scroller = scrolled
        stack.add_named(scrolled, "list")
        stack.set_visible_child_name(self._task_page_name)
        card.pack_start(stack, True, True, 0)
        return card

    def _hairline(self) -> Gtk.Box:
        line = Gtk.Box()
        line.get_style_context().add_class("hairline")
        line.set_size_request(-1, 1)
        return line

    def _build_empty_tasks(self, day: date) -> Gtk.Box:
        empty = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        empty.set_halign(Gtk.Align.CENTER)
        empty.set_valign(Gtk.Align.CENTER)
        empty.set_margin_start(24)
        empty.set_margin_end(24)
        empty.set_margin_top(20)
        empty.set_margin_bottom(28)

        icon_wrap = Gtk.Box()
        icon_wrap.get_style_context().add_class("empty-icon")
        icon_wrap.set_size_request(64, 64)
        icon_wrap.set_halign(Gtk.Align.CENTER)
        icon = Gtk.Image.new_from_icon_name("x-office-calendar-symbolic", Gtk.IconSize.LARGE_TOOLBAR)
        icon.set_halign(Gtk.Align.CENTER)
        icon.set_valign(Gtk.Align.CENTER)
        icon_wrap.pack_start(icon, True, True, 0)
        empty.pack_start(icon_wrap, False, False, 0)
        empty.pack_start(_vspacer(4), False, False, 0)

        title = Gtk.Label(label="روزت آزاد است")
        title.get_style_context().add_class("empty-title")
        copy = Gtk.Label(
            label="هنوز کاری برای این روز برنامه‌ریزی نشده. اولین کار را اضافه کن و روزت را شکل بده."
        )
        copy.get_style_context().add_class("empty-copy")
        copy.set_line_wrap(True)
        copy.set_justify(Gtk.Justification.CENTER)
        copy.set_max_width_chars(36)
        copy.set_halign(Gtk.Align.CENTER)
        empty.pack_start(title, False, False, 0)
        empty.pack_start(copy, False, False, 0)
        empty.pack_start(_vspacer(6), False, False, 0)

        add = _flat(Gtk.Button())
        add.get_style_context().add_class("soft-button")
        add_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        add_box.set_halign(Gtk.Align.CENTER)
        add_box.pack_start(
            Gtk.Image.new_from_icon_name("list-add-symbolic", Gtk.IconSize.MENU), False, False, 0
        )
        add_box.pack_start(Gtk.Label(label="اولین کار را برنامه‌ریزی کن"), False, False, 0)
        add.add(add_box)
        add.set_halign(Gtk.Align.CENTER)
        add.connect("clicked", lambda _b: self._open_new_task_for(day))
        empty.pack_start(add, False, False, 0)
        return empty

    def _build_task_row(self, task: Task) -> Gtk.ListBoxRow:
        row = Gtk.ListBoxRow()
        row.set_activatable(False)
        row.set_selectable(False)
        row.set_can_focus(False)

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=11)
        box.get_style_context().add_class("task-row")
        box.get_style_context().add_class(f"p{task.priority}")
        if task.is_done:
            box.get_style_context().add_class("done")
        elif task.is_missed:
            box.get_style_context().add_class("missed")

        status_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        status_box.set_valign(Gtk.Align.CENTER)

        check = Gtk.ToggleButton(label="✓")
        check.set_relief(Gtk.ReliefStyle.NONE)
        check.get_style_context().add_class("task-check")
        check.set_size_request(25, 25)
        check.set_valign(Gtk.Align.CENTER)
        check.set_active(task.is_done)
        check.set_tooltip_text(
            "برگرداندن به حالت در انتظار" if task.is_done else "علامت‌زدن به‌عنوان انجام‌شده"
        )

        miss = Gtk.ToggleButton(label="✕")
        miss.set_relief(Gtk.ReliefStyle.NONE)
        miss.get_style_context().add_class("task-check")
        miss.get_style_context().add_class("miss")
        miss.set_size_request(25, 25)
        miss.set_valign(Gtk.Align.CENTER)
        miss.set_active(task.is_missed)
        miss.set_tooltip_text(
            "برگرداندن به حالت در انتظار" if task.is_missed else "علامت‌زدن به‌عنوان انجام‌نشده"
        )

        task_id = task.id
        check.connect("clicked", lambda _b: self._set_task_status(task_id, "pending" if task.is_done else "done"))
        miss.connect("clicked", lambda _b: self._set_task_status(task_id, "pending" if task.is_missed else "missed"))
        status_box.pack_start(check, False, False, 0)
        status_box.pack_start(miss, False, False, 0)

        text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        text_box.set_valign(Gtk.Align.CENTER)
        text_box.set_hexpand(True)
        escaped = GLib.markup_escape_text(task.title)
        title = Gtk.Label()
        if task.is_done:
            title.set_markup(f"<s>{escaped}</s>")
        else:
            title.set_markup(escaped)
        title.get_style_context().add_class("task-title")
        if task.is_done:
            title.get_style_context().add_class("done")
        elif task.is_missed:
            title.get_style_context().add_class("missed")
        title.set_xalign(0.0)
        title.set_ellipsize(Pango.EllipsizeMode.END)
        title.set_hexpand(True)
        title.set_tooltip_text(task.title)
        status_text = ""
        if task.is_done:
            status_text = "   ·   انجام‌شده"
        elif task.is_missed:
            status_text = "   ·   انجام‌نشده"
        meta = Gtk.Label(
            label=f"{fa_digits(task.time_range)}   ·   {format_duration(task.duration_minutes)}{status_text}"
        )
        meta.get_style_context().add_class("task-meta")
        if task.is_missed:
            meta.get_style_context().add_class("missed")
        meta.set_xalign(0.0)
        text_box.pack_start(title, False, False, 0)
        text_box.pack_start(meta, False, False, 0)

        badge = Gtk.Label(label=f"P{task.priority} · {PRIORITY_LABELS[task.priority]}")
        badge.set_direction(Gtk.TextDirection.RTL)
        badge.get_style_context().add_class("priority-badge")
        badge.get_style_context().add_class(f"p{task.priority}")
        badge.set_valign(Gtk.Align.CENTER)
        badge.set_tooltip_text(
            f"اولویت P{task.priority} ({PRIORITY_LABELS[task.priority]})"
        )

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        actions.set_valign(Gtk.Align.CENTER)
        edit = self._row_action(
            "document-edit-symbolic",
            "ویرایش کار",
            lambda: self._open_edit_task(task_id),
        )
        delete = self._row_action(
            "user-trash-symbolic",
            "حذف کار",
            lambda: self._delete_task(task_id),
            danger=True,
        )
        actions.pack_start(edit, False, False, 0)
        actions.pack_start(delete, False, False, 0)

        box.pack_start(status_box, False, False, 0)
        box.pack_start(text_box, True, True, 0)
        box.pack_start(badge, False, False, 0)
        box.pack_start(actions, False, False, 0)
        row.add(box)
        return row

    @staticmethod
    def _row_action(
        icon_name: str,
        tooltip: str,
        callback: Callable[[], None],
        danger: bool = False,
    ) -> Gtk.Button:
        button = _flat(Gtk.Button())
        button.get_style_context().add_class("row-action")
        if danger:
            button.get_style_context().add_class("danger")
        button.set_size_request(29, 29)
        image = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.MENU)
        button.add(image)
        button.set_tooltip_text(tooltip)
        button.connect("clicked", lambda _b: callback())
        return button

    # ---------------------------------------------------------- timeline card
    def _build_timeline_card(self, tasks: list[Task], day: date) -> Gtk.Box:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.get_style_context().add_class("card")
        card.set_hexpand(True)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.get_style_context().add_class("card-header")
        title = Gtk.Label(label="خط زمان روز")
        title.get_style_context().add_class("card-title")
        title.set_xalign(0.0)
        summary = Gtk.Label(
            label=(
                f"{format_duration(occupied_minutes(tasks))} مشغول  ·  "
                f"{format_duration(free_minutes(tasks))} آزاد"
            )
        )
        summary.get_style_context().add_class("timeline-summary")
        summary.set_valign(Gtk.Align.CENTER)
        header.pack_start(title, False, False, 0)
        header.pack_end(summary, False, False, 0)
        card.pack_start(header, False, False, 0)
        card.pack_start(self._hairline(), False, False, 0)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        scroller.set_hexpand(True)
        scroller.get_style_context().add_class("timeline-scroll")
        canvas = TimelineCanvas()
        canvas.set_data(tasks, day)
        scroller.add(canvas)
        self._timeline_scroller = scroller
        self._timeline_canvas = canvas
        card.pack_start(scroller, True, True, 0)
        card.pack_start(self._hairline(), False, False, 0)

        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        footer.get_style_context().add_class("timeline-footer")
        footer.pack_start(self._legend_item("free", "آزاد"), False, False, 0)
        for priority in (1, 2, 3):
            item = self._legend_item(f"p{priority}", f"P{priority} · {PRIORITY_LABELS[priority]}")
            item.set_margin_start(13)
            footer.pack_start(item, False, False, 0)
        hint = Gtk.Label(label="نمای ۲۴ ساعته")
        hint.get_style_context().add_class("timeline-summary")
        hint.set_valign(Gtk.Align.CENTER)
        footer.pack_end(hint, False, False, 0)
        card.pack_start(footer, False, False, 0)
        return card

    @staticmethod
    def _legend_item(swatch_class: str, label: str) -> Gtk.Box:
        item = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        swatch = Gtk.Box()
        swatch.get_style_context().add_class("legend-swatch")
        swatch.get_style_context().add_class(swatch_class)
        swatch.set_size_request(8, 8)
        swatch.set_valign(Gtk.Align.CENTER)
        text = Gtk.Label(label=label)
        text.get_style_context().add_class("legend-label")
        item.pack_start(swatch, False, False, 0)
        item.pack_start(text, False, False, 0)
        return item

    # ============================================================== week view
    def _build_week_view(self) -> Gtk.Box:
        days = week_days(self.selected_date)
        start, end = days[0], days[-1]
        week_number = jalali_week_number(start)
        current_week = week_start(self.today) == start

        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        wrapper.set_margin_start(28)
        wrapper.set_margin_end(28)
        wrapper.set_margin_top(22)
        wrapper.set_margin_bottom(22)

        eyebrow = f"هفتهٔ {fa_num(week_number)}  ·  {'این هفته' if current_week else 'نمای هفته'}"
        header = self._build_header(
            eyebrow,
            format_day_range(start, end),
            is_period_today=current_week,
            prev_tooltip="هفتهٔ قبل (Alt+→)",
            next_tooltip="هفتهٔ بعد (Alt+←)",
            on_prev=lambda: self._shift_week(-1),
            on_next=lambda: self._shift_week(1),
            add_date=self.selected_date,
        )
        wrapper.pack_start(header, False, False, 0)
        wrapper.pack_start(_vspacer(15), False, False, 0)

        tasks_by_day = {day.isoformat(): self._tasks_for(day) for day in days}
        all_week_tasks = [task for day in days for task in tasks_by_day[day.isoformat()]]
        wrapper.pack_start(
            self._build_week_summary(all_week_tasks, days, tasks_by_day), False, False, 0
        )
        wrapper.pack_start(_vspacer(16), False, False, 0)

        grid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, homogeneous=True)
        grid.set_vexpand(True)
        for day in days:
            card = self._build_week_day_card(
                day, tasks_by_day[day.isoformat()], day == self.today
            )
            grid.pack_start(card, True, True, 0)
        wrapper.pack_start(grid, True, True, 0)
        return wrapper

    def _build_week_summary(
        self,
        week_tasks: list[Task],
        days: list[date],
        tasks_by_day: dict[str, list[Task]],
    ) -> Gtk.Box:
        card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        card.get_style_context().add_class("card")
        card.get_style_context().add_class("week-summary")

        total = len(week_tasks)
        done = completed_count(week_tasks)
        percent = success_percent(week_tasks)

        ring = SuccessRing(
            62,
            arc_color="#3E9476",
            complete_color="#E0A13B",
            track_color="#ECE8DF",
            track_alpha=1.0,
            text_color=INK,
        )
        ring.set_value(percent, complete=bool(total and percent == 100))
        card.pack_start(ring, False, False, 0)

        success_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        success_box.set_valign(Gtk.Align.CENTER)
        success_box.set_hexpand(True)
        success_box.set_margin_start(12)
        s_label = Gtk.Label(label="پیشرفت هفتگی")
        s_label.get_style_context().add_class("stat-label")
        s_label.set_xalign(0.0)
        s_title = Gtk.Label(label=success_phrase(week_tasks))
        s_title.get_style_context().add_class("week-phrase")
        s_title.set_xalign(0.0)
        s_sub = Gtk.Label(
            label=(
                f"{fa_num(done)} از {fa_num(total)} کار انجام شده"
                if total
                else "این هفته کاری برنامه‌ریزی نشده"
            )
        )
        s_sub.get_style_context().add_class("stat-sub")
        s_sub.set_xalign(0.0)
        s_sub.set_ellipsize(Pango.EllipsizeMode.END)
        success_box.pack_start(s_label, False, False, 0)
        success_box.pack_start(s_title, False, False, 0)
        success_box.pack_start(s_sub, False, False, 0)
        card.pack_start(success_box, True, True, 0)

        card.pack_start(self._vdivider(), False, False, 0)

        planned_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        planned_box.set_valign(Gtk.Align.CENTER)
        planned_box.set_size_request(168, -1)
        p_label = Gtk.Label(label="زمان برنامه‌ریزی‌شده")
        p_label.get_style_context().add_class("week-metric-label")
        p_label.set_xalign(0.0)
        p_value = Gtk.Label(label=format_duration(total_planned_minutes(week_tasks)))
        p_value.get_style_context().add_class("week-metric-value")
        p_value.set_xalign(0.0)
        p_sub = Gtk.Label(
            label=(
                "هنوز چیزی برنامه‌ریزی نشده"
                if total == 0
                else f"{fa_num(total)} کار در ۷ روز"
            )
        )
        p_sub.get_style_context().add_class("stat-sub")
        p_sub.set_xalign(0.0)
        p_sub.set_ellipsize(Pango.EllipsizeMode.END)
        planned_box.pack_start(p_label, False, False, 0)
        planned_box.pack_start(p_value, False, False, 0)
        planned_box.pack_start(p_sub, False, False, 0)
        card.pack_start(planned_box, False, False, 0)

        card.pack_start(self._vdivider(), False, False, 0)

        bars_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        bars_box.set_valign(Gtk.Align.CENTER)
        bars_box.set_size_request(218, -1)
        bars_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        b_label = Gtk.Label(label="پیشرفت روزانه")
        b_label.get_style_context().add_class("week-metric-label")
        b_label.set_xalign(0.0)
        b_note = Gtk.Label(label="شنبه – جمعه")
        b_note.get_style_context().add_class("sort-note")
        bars_header.pack_start(b_label, True, True, 0)
        bars_header.pack_end(b_note, False, False, 0)
        bars_box.pack_start(bars_header, False, False, 0)
        bars = WeekBars()
        today_index = days.index(self.today) if self.today in days else None
        values = []
        for day in days:
            day_tasks = tasks_by_day[day.isoformat()]
            values.append((success_percent(day_tasks), bool(day_tasks)))
        bars.set_values(values, today_index=today_index)
        bars_box.pack_start(bars, False, False, 0)
        card.pack_start(bars_box, False, False, 0)
        return card

    @staticmethod
    def _vdivider() -> Gtk.Box:
        divider = Gtk.Box()
        divider.get_style_context().add_class("v-divider")
        divider.set_size_request(1, 48)
        divider.set_valign(Gtk.Align.CENTER)
        divider.set_margin_start(18)
        divider.set_margin_end(18)
        return divider

    def _build_week_day_card(self, day: date, tasks: list[Task], is_today: bool) -> Gtk.Box:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.get_style_context().add_class("week-day-card")
        if is_today:
            card.get_style_context().add_class("today")
        card.set_hexpand(True)

        # Clickable header opens the day.
        head = _flat(Gtk.Button())
        head.get_style_context().add_class("week-day-head")
        head.set_tooltip_text(f"نمایش {format_jalali_long(day)}")
        head_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        date_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        date_box.set_hexpand(True)
        dow_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        dow = Gtk.Label(label=WEEKDAY_NAMES[jalali_weekday(day)])
        dow.get_style_context().add_class("week-dow")
        if is_today:
            dow.get_style_context().add_class("today")
        dow.set_xalign(0.0)
        dow_row.pack_start(dow, False, False, 0)
        if is_today:
            today_pill = Gtk.Label(label="امروز")
            today_pill.get_style_context().add_class("week-today-pill")
            dow_row.pack_start(today_pill, False, False, 0)
        date_box.pack_start(dow_row, False, False, 0)

        date_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        date_num = Gtk.Label(label=fa_num(to_jalali(day)[2]))
        date_num.get_style_context().add_class("week-date")
        date_num.set_xalign(0.0)
        month = Gtk.Label(label=JALALI_MONTHS[to_jalali(day)[1] - 1])
        month.get_style_context().add_class("week-month")
        month.set_valign(Gtk.Align.END)
        month.set_margin_bottom(5)
        date_row.pack_start(date_num, False, False, 0)
        date_row.pack_start(month, False, False, 0)
        date_box.pack_start(date_row, False, False, 0)
        head_box.pack_start(date_box, True, True, 0)
        arrow = Gtk.Image.new_from_icon_name("go-next-symbolic", Gtk.IconSize.MENU)
        arrow.get_style_context().add_class("week-head-arrow")
        arrow.set_valign(Gtk.Align.CENTER)
        arrow.set_opacity(0.85)
        head_box.pack_end(arrow, False, False, 0)
        head.add(head_box)
        head.connect("clicked", lambda _b: self._open_day(day))
        card.pack_start(head, False, False, 0)

        # Completion bar.
        total = len(tasks)
        done = completed_count(tasks)
        progress_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=7)
        progress_row.set_margin_start(13)
        progress_row.set_margin_end(12)
        progress_row.set_margin_top(2)
        progress_row.set_margin_bottom(8)
        progress = MiniBar()
        progress.set_valign(Gtk.Align.CENTER)
        progress.set_hexpand(True)
        all_done = bool(total and done == total)
        progress.set_value(done / total if total else 0.0, complete=all_done)
        if total == 0:
            progress_text = "بدون کار"
        elif done == total:
            progress_text = "همه انجام شد"
        else:
            progress_text = f"{fa_num(done)}/{fa_num(total)} انجام شده"
        progress_label = Gtk.Label(label=progress_text)
        progress_label.get_style_context().add_class("week-progress-label")
        progress_row.pack_start(progress, True, True, 0)
        progress_row.pack_end(progress_label, False, False, 0)
        card.pack_start(progress_row, False, False, 0)

        if tasks:
            scrolled = Gtk.ScrolledWindow()
            scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            scrolled.set_vexpand(True)
            scrolled.set_hexpand(True)
            scrolled.set_overlay_scrolling(True)
            scrolled.get_style_context().add_class("week-col-scroll")
            task_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            task_box.set_margin_start(6)
            task_box.set_margin_end(5)
            task_box.set_margin_top(3)
            task_box.set_margin_bottom(6)
            for task in tasks:
                task_box.pack_start(self._build_week_task(task), False, False, 0)
            scrolled.add(task_box)
            self._week_scrollers[day.isoformat()] = scrolled.get_vadjustment()
            card.pack_start(scrolled, True, True, 0)
        else:
            empty = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            empty.set_valign(Gtk.Align.CENTER)
            empty.set_halign(Gtk.Align.CENTER)
            empty.set_vexpand(True)
            empty.set_margin_start(8)
            empty.set_margin_end(8)
            empty.set_margin_bottom(14)
            empty_title = Gtk.Label(label="چیزی برنامه‌ریزی نشده")
            empty_title.get_style_context().add_class("week-empty-title")
            empty_copy = Gtk.Label(label="روزی آزاد")
            empty_copy.get_style_context().add_class("week-empty-copy")
            empty.pack_start(empty_title, False, False, 0)
            empty.pack_start(empty_copy, False, False, 0)
            card.pack_start(empty, True, True, 0)

        add = _flat(Gtk.Button())
        add.get_style_context().add_class("week-add-button")
        add.set_margin_start(8)
        add.set_margin_end(8)
        add.set_margin_bottom(8)
        add.set_margin_top(2)
        add_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        add_box.set_halign(Gtk.Align.CENTER)
        add_box.pack_start(
            Gtk.Image.new_from_icon_name("list-add-symbolic", Gtk.IconSize.MENU), False, False, 0
        )
        add_box.pack_start(Gtk.Label(label="افزودن کار"), False, False, 0)
        add.add(add_box)
        add.set_tooltip_text(f"افزودن کار در {format_jalali_long(day)}")
        add.connect("clicked", lambda _b: self._open_new_task_for(day))
        card.pack_end(add, False, False, 0)
        return card

    def _build_week_task(self, task: Task) -> Gtk.Box:
        wrapper = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        wrapper.get_style_context().add_class("week-task")
        wrapper.get_style_context().add_class(f"p{task.priority}")
        if task.is_done:
            wrapper.get_style_context().add_class("done")
        elif task.is_missed:
            wrapper.get_style_context().add_class("missed")

        task_id = task.id
        controls = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        controls.set_valign(Gtk.Align.START)
        controls.set_margin_top(2)

        check = Gtk.ToggleButton(label="✓")
        check.set_relief(Gtk.ReliefStyle.NONE)
        check.get_style_context().add_class("task-check")
        check.get_style_context().add_class("small")
        check.set_size_request(18, 18)
        check.set_active(task.is_done)
        check.set_tooltip_text(
            "برگرداندن به حالت در انتظار" if task.is_done else "علامت‌زدن به‌عنوان انجام‌شده"
        )
        check.connect("clicked", lambda _b: self._set_task_status(task_id, "pending" if task.is_done else "done"))

        miss = Gtk.ToggleButton(label="✕")
        miss.set_relief(Gtk.ReliefStyle.NONE)
        miss.get_style_context().add_class("task-check")
        miss.get_style_context().add_class("small")
        miss.get_style_context().add_class("miss")
        miss.set_size_request(18, 18)
        miss.set_active(task.is_missed)
        miss.set_tooltip_text(
            "برگرداندن به حالت در انتظار" if task.is_missed else "علامت‌زدن به‌عنوان انجام‌نشده"
        )
        miss.connect("clicked", lambda _b: self._set_task_status(task_id, "pending" if task.is_missed else "missed"))

        controls.pack_start(check, False, False, 0)
        controls.pack_start(miss, False, False, 0)

        body = _flat(Gtk.Button())
        body.get_style_context().add_class("week-task-body")
        body.set_hexpand(True)
        status = "انجام‌شده" if task.is_done else ("انجام‌نشده" if task.is_missed else "در انتظار")
        body.set_tooltip_text(
            f"{task.title}\n{fa_digits(task.time_range)} · اولویت P{task.priority} ({PRIORITY_LABELS[task.priority]}) · {status}\nبرای ویرایش کلیک کنید"
        )
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        time_label = Gtk.Label(label=f"{fa_digits(task.start)} – {fa_digits(task.end)}")
        time_label.get_style_context().add_class("week-task-time")
        time_label.set_xalign(0.0)
        title_label = Gtk.Label()
        escaped = GLib.markup_escape_text(task.title)
        if task.is_done:
            title_label.set_markup(f"<s>{escaped}</s>")
        else:
            title_label.set_markup(escaped)
        title_label.get_style_context().add_class("week-task-title")
        if task.is_missed:
            title_label.get_style_context().add_class("missed")
        title_label.set_xalign(0.0)
        title_label.set_line_wrap(True)
        title_label.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        title_label.set_lines(2)
        title_label.set_ellipsize(Pango.EllipsizeMode.END)
        inner.pack_start(time_label, False, False, 0)
        inner.pack_start(title_label, False, False, 0)
        body.add(inner)
        body.connect("clicked", lambda _b: self._open_edit_task(task_id))

        wrapper.pack_start(controls, False, False, 0)
        wrapper.pack_start(body, True, True, 0)
        return wrapper

    # ============================================================== actions
    def _set_view(self, view: str) -> None:
        if view == self.view:
            return
        self.view = view
        self.rebuild()

    def _shift_day(self, delta: int) -> None:
        self.selected_date = self.selected_date + timedelta(days=delta)
        self.rebuild(reset_calendar=True)

    def _shift_week(self, delta: int) -> None:
        self.selected_date = self.selected_date + timedelta(days=7 * delta)
        self.rebuild(reset_calendar=True)

    def _go_today(self) -> None:
        self.today = date.today()
        self.selected_date = self.today
        self.rebuild(reset_calendar=True)

    def _on_calendar_date_selected(self, _calendar: MiniCalendar, iso_date: str) -> None:
        try:
            self.selected_date = date.fromisoformat(iso_date)
        except ValueError:
            return
        self.rebuild(reset_calendar=True)

    def _open_day(self, day: date) -> None:
        self.selected_date = day
        self.view = "day"
        self.rebuild(reset_calendar=True)

    def _open_new_task_for(self, day: date) -> None:
        dialog = TaskDialog(self, task=None, default_date=day)
        response = dialog.run()
        data = dialog.get_result() if response == Gtk.ResponseType.OK else None
        dialog.destroy()
        if not data:
            return
        try:
            task = self.store.add_task(**data)
        except (ValidationError, StoreError) as exc:
            show_error_dialog(self, "ذخیرهٔ کار ممکن نشد", str(exc))
            return
        self.selected_date = date.fromisoformat(task.date)
        self.rebuild(reset_calendar=True)

    def _open_edit_task(self, task_id: str) -> None:
        task = self.store.get(task_id)
        if task is None:
            return
        dialog = TaskDialog(self, task=task)
        response = dialog.run()
        data = dialog.get_result() if response == Gtk.ResponseType.OK else None
        dialog.destroy()
        if not data:
            return
        try:
            updated = self.store.update_task(task_id, **data)
        except (ValidationError, StoreError) as exc:
            show_error_dialog(self, "به‌روزرسانی کار ممکن نشد", str(exc))
            return
        self.selected_date = date.fromisoformat(updated.date)
        self.rebuild(reset_calendar=True)

    def _toggle_task(self, task_id: str, completed: bool) -> None:
        try:
            self.store.set_completed(task_id, completed)
        except StoreError as exc:
            self.rebuild(preserve_scroll=True)
            show_error_dialog(self, "به‌روزرسانی کار ممکن نشد", str(exc))
            return
        self.rebuild(preserve_scroll=True)

    def _set_task_status(self, task_id: str, status: str) -> None:
        try:
            self.store.set_status(task_id, status)
        except (StoreError, ValidationError) as exc:
            self.rebuild(preserve_scroll=True)
            show_error_dialog(self, "به‌روزرسانی کار ممکن نشد", str(exc))
            return
        self.rebuild(preserve_scroll=True)

    def _delete_task(self, task_id: str) -> None:
        try:
            task = self.store.delete_task(task_id)
        except StoreError as exc:
            self.rebuild(preserve_scroll=True)
            show_error_dialog(self, "حذف کار ممکن نشد", str(exc))
            return
        self.rebuild(preserve_scroll=True)
        self._show_toast(
            "کار حذف شد.", "واگرد", lambda: self._undo_delete(task), seconds=7
        )

    def _undo_delete(self, task: Task) -> None:
        try:
            self.store.restore_task(task)
        except StoreError as exc:
            show_error_dialog(self, "بازگرداندن کار ممکن نشد", str(exc))
            return
        self.selected_date = date.fromisoformat(task.date)
        self.rebuild(reset_calendar=True)

    # ================================================================= toast
    def _show_startup_warning(self, message: str) -> bool:
        self._show_toast(message, "بستن", None, seconds=None)
        return False

    def _show_toast(
        self,
        message: str,
        action_label: Optional[str] = None,
        action_callback: Optional[Callable[[], None]] = None,
        seconds: Optional[int] = 6,
    ) -> None:
        self._cancel_toast_timer()
        if self._toast_revealer is not None:
            self.overlay.remove(self._toast_revealer)
            self._toast_revealer = None

        revealer = Gtk.Revealer()
        revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_UP)
        revealer.set_transition_duration(180)
        revealer.set_valign(Gtk.Align.END)
        revealer.set_halign(Gtk.Align.CENTER)
        revealer.set_margin_bottom(24)

        toast = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        toast.get_style_context().add_class("toast")
        label = Gtk.Label(label=message)
        label.set_line_wrap(True)
        label.set_max_width_chars(78)
        label.set_xalign(0.0)
        toast.pack_start(label, True, True, 0)
        if action_label:
            action = _flat(Gtk.Button(label=action_label))
            action.get_style_context().add_class("toast-action")

            def on_action(_button: Gtk.Button) -> None:
                self._hide_toast()
                if action_callback is not None:
                    action_callback()

            action.connect("clicked", on_action)
            toast.pack_end(action, False, False, 0)

        revealer.add(toast)
        self.overlay.add_overlay(revealer)
        revealer.show_all()
        revealer.set_reveal_child(True)
        self._toast_revealer = revealer
        if seconds:
            self._toast_timer_id = GLib.timeout_add_seconds(seconds, self._toast_timeout)

    def _cancel_toast_timer(self) -> None:
        if self._toast_timer_id:
            GLib.source_remove(self._toast_timer_id)
            self._toast_timer_id = 0

    def _hide_toast(self) -> None:
        self._cancel_toast_timer()
        if self._toast_revealer is not None:
            self._toast_revealer.set_reveal_child(False)

    def _toast_timeout(self) -> bool:
        self._toast_timer_id = 0
        self._hide_toast()
        return False

    # ============================================================ app events
    def _on_clock_tick(self) -> bool:
        new_today = date.today()
        if new_today != self.today:
            self.today = new_today
            self.rebuild(preserve_scroll=True)
        elif self._timeline_canvas is not None and self.selected_date == self.today:
            self._timeline_canvas.queue_draw()
        return True

    def _on_delete(self, _widget: Gtk.Widget, _event: Gdk.EventAny) -> bool:
        if self._clock_timer_id:
            GLib.source_remove(self._clock_timer_id)
            self._clock_timer_id = 0
        self._cancel_toast_timer()
        return False

    def _on_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        state = event.state & Gtk.accelerator_get_default_mod_mask()
        control = bool(state & Gdk.ModifierType.CONTROL_MASK)
        alt = bool(state & Gdk.ModifierType.MOD1_MASK)
        key = event.keyval

        if control and key in (Gdk.KEY_n, Gdk.KEY_N):
            self._open_new_task_for(self.selected_date)
            return True
        if control and key in (Gdk.KEY_1, Gdk.KEY_KP_1):
            self._set_view("day")
            return True
        if control and key in (Gdk.KEY_2, Gdk.KEY_KP_2):
            self._set_view("week")
            return True
        if control and key in (Gdk.KEY_t, Gdk.KEY_T):
            self._go_today()
            return True
        if alt and key == Gdk.KEY_Left:
            if self.view == "day":
                self._shift_day(1)
            else:
                self._shift_week(1)
            return True
        if alt and key == Gdk.KEY_Right:
            if self.view == "day":
                self._shift_day(-1)
            else:
                self._shift_week(-1)
            return True
        if key == Gdk.KEY_Escape and self._toast_revealer is not None:
            self._hide_toast()
            return True
        return False


class PlannerApplication(Gtk.Application):
    """Gtk.Application subclass that wires CSS, storage and the main window."""

    def __init__(self, data_dir: Optional[os.PathLike[str] | str] = None) -> None:
        allow_multiple = os.environ.get("PLANNER_ALLOW_MULTIPLE") == "1"
        flags = Gio.ApplicationFlags.NON_UNIQUE if allow_multiple else Gio.ApplicationFlags.FLAGS_NONE
        super().__init__(application_id=APP_ID, flags=flags)
        self.data_dir = data_dir
        self.window: Optional[PlannerWindow] = None
        self._css_loaded = False
        self._provider: Optional[Gtk.CssProvider] = None

    def do_startup(self) -> None:
        Gtk.Application.do_startup(self)
        Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
        settings = Gtk.Settings.get_default()
        if settings is not None:
            settings.set_property("gtk-application-prefer-dark-theme", False)
        provider = Gtk.CssProvider()
        if os.environ.get("PLANNER_DEBUG_CSS") == "1":
            provider.connect("parsing-error", self._on_css_error)
        provider.load_from_data(CSS.encode("utf-8"))
        screen = Gdk.Screen.get_default()
        if screen is not None:
            Gtk.StyleContext.add_provider_for_screen(
                screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
        self._provider = provider
        self._css_loaded = True
        self.set_accels_for_action("app.quit", ["<Primary>q"])
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_a: self.quit())
        self.add_action(quit_action)

    def _on_css_error(self, _provider: Gtk.CssProvider, section: Gtk.CssSection, error: GLib.Error) -> None:
        print(f"خطای خواندن استایل CSS: {error.message}", file=os.sys.stderr)

    def do_activate(self) -> None:
        if self.window is not None:
            self.window.deiconify()
            self.window.present()
            return
        store = Store(self.data_dir)
        self.window = PlannerWindow(self, store)
        self.window.show_all()
        if self.window._task_stack is not None:
            self.window._task_stack.set_visible_child_name(self.window._task_page_name)
        self.window.present()
