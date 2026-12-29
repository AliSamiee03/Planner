"""Command line entry point for ``python3 -m planner``."""

from __future__ import annotations

import argparse
import os
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="planner",
        description="برنامه‌ریز — برنامه‌ریز روزانه و هفتگی، خصوصی و کاملاً آفلاین.",
    )
    parser.add_argument(
        "--data-dir",
        metavar="PATH",
        help="ذخیرهٔ کارها در مسیر PATH به‌جای ~/.local/share/planner پیش‌فرض",
    )
    parser.add_argument(
        "--version", action="store_true", help="چاپ نسخه و خروج"
    )
    args = parser.parse_args(argv)

    from . import APP_VERSION
    from .jalali import fa_digits

    if args.version:
        print(f"برنامه‌ریز {fa_digits(APP_VERSION)}")
        return 0

    if args.data_dir:
        os.environ["PLANNER_DATA_DIR"] = os.path.abspath(os.path.expanduser(args.data_dir))

    try:
        import gi

        gi.require_version("Gtk", "3.0")
        gi.require_version("Gdk", "3.0")
        from gi.repository import Gdk, GLib, Gtk

        Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
    except (ImportError, ValueError) as exc:
        print(
            "برنامه‌ریز به پسوندهای GTK 3 پایتون نیاز دارد.\n"
            "در لینوکس مینت یا اوبونتو با این دستور نصبشان کنید:\n"
            "  sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0\n"
            f"جزئیات خطا: {exc}",
            file=sys.stderr,
        )
        return 1

    GLib.set_prgname("planner")
    GLib.set_application_name("برنامه‌ریز")
    try:
        Gdk.set_program_class("Planner")
    except Exception:
        pass

    from .app import PlannerApplication

    app = PlannerApplication()
    return app.run([sys.argv[0]])


if __name__ == "__main__":
    raise SystemExit(main())
