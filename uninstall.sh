#!/usr/bin/env bash
# حذف برنامه‌ریز. کارهای ذخیره‌شده مگر با --purge حذف نمی‌شوند.
set -euo pipefail

PURGE=0
for arg in "$@"; do
    case "$arg" in
        --purge) PURGE=1 ;;
        -h|--help)
            echo "نحوهٔ استفاده: ./uninstall.sh [--purge]"
            echo "  --purge  کارهای ذخیره‌شده در پوشهٔ داده‌های برنامه‌ریز را هم حذف می‌کند"
            exit 0
            ;;
        *)
            echo "گزینهٔ ناشناخته: $arg" >&2
            echo "نحوهٔ استفاده: ./uninstall.sh [--purge]" >&2
            exit 2
            ;;
    esac
done

APP_HOME="$HOME/.local/share/planner-app"
LAUNCHER="$HOME/.local/bin/planner"
XDG_DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
APPS_DIR="$XDG_DATA/applications"
ICON_BASE="$XDG_DATA/icons/hicolor"
ICON_FILE="$ICON_BASE/scalable/apps/planner.svg"
DESKTOP_FILE="$APPS_DIR/planner.desktop"
DATA_DIR="${PLANNER_DATA_DIR:-$XDG_DATA/planner}"

rm -rf "$APP_HOME"
rm -f "$LAUNCHER" "$DESKTOP_FILE" "$ICON_FILE"

if command -v update-desktop-database >/dev/null 2>&1 && [ -d "$APPS_DIR" ]; then
    update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1 && [ -f "$ICON_BASE/index.theme" ]; then
    gtk-update-icon-cache -f -t "$ICON_BASE" >/dev/null 2>&1 || true
fi

echo "برنامه‌ریز از فهرست برنامه‌ها و فرمان‌های اجرا حذف شد."
if [ "$PURGE" -eq 1 ]; then
    rm -rf "$DATA_DIR"
    echo "کارهای ذخیره‌شده از $DATA_DIR حذف شدند."
else
    echo "کارهای ذخیره‌شدهٔ شما همچنان در این مسیر باقی مانده‌اند:"
    echo "  $DATA_DIR/tasks.json"
    echo "برای حذف آن‌ها نیز ./uninstall.sh --purge را اجرا کنید."
fi
