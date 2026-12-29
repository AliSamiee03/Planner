"""Design tokens: colours for Cairo drawing and the GTK stylesheet."""

from __future__ import annotations

# ------------------------------------------------------------------ palette
BG = "#F3F0E9"
SURFACE = "#FFFFFF"
SURFACE_SOFT = "#FAF8F3"
INK = "#1A2822"
INK_SOFT = "#3C4A44"
MUTED = "#74817A"
FAINT = "#9AA49E"
BORDER = "#E6E1D6"
BORDER_STRONG = "#D8D2C6"
GOLD = "#EAB35B"
GOLD_SOFT = "#FBF1DE"
CORAL = "#D96146"

SIDEBAR = "#163229"
SIDEBAR_2 = "#22443A"
SIDEBAR_3 = "#2B5044"
SIDEBAR_TEXT = "#F7F2E7"
SIDEBAR_MUTED = "#9FB8AD"
SIDEBAR_FAINT = "#6F8D81"

GREEN = "#2F8F6E"
GREEN_DARK = "#1E6A51"
GREEN_BRIGHT = "#8FD3B2"

P1 = "#D96146"
P1_LIGHT = "#FBECE7"
P1_INK = "#A33D29"
P2 = "#DF9B33"
P2_LIGHT = "#FBF2E1"
P2_INK = "#855810"
P3 = "#5089A7"
P3_LIGHT = "#EAF3F8"
P3_INK = "#2D607C"

FREE_BG = "#ECF4EE"
FREE_INK = "#5D8170"
TRACK_BG = "#F6F3ED"

PRIORITY_COLORS = {
    1: {"base": P1, "light": P1_LIGHT, "ink": P1_INK, "on": "#FFF9F5"},
    2: {"base": P2, "light": P2_LIGHT, "ink": P2_INK, "on": "#34230A"},
    3: {"base": P3, "light": P3_LIGHT, "ink": P3_INK, "on": "#F6FBFD"},
}

CSS = r"""
/* ============================================================== base */
* {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    -gtk-icon-shadow: none;
    text-shadow: none;
}
window.main-window {
    background-color: #F3F0E9;
    color: #1A2822;
}
window.task-dialog {
    background-color: #FAF8F3;
    color: #1A2822;
}
selection {
    background-color: #EAB35B;
    color: #1A2822;
}
/* ============================================================ sidebar */
.sidebar {
    background-color: #163229;
    background-image: linear-gradient(165deg, #1A3A30 0%, #122B23 70%, #10251E 100%);
}
.brand-title {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    font-size: 25px;
    font-weight: 700;
    color: #FBF6EA;
}
.brand-sub {
    font-size: 11px;
    font-weight: 700;
    color: #93AEA2;
}
.side-label {
    font-size: 11px;
    font-weight: 700;
    color: #84A397;
}
.sidebar-divider {
    background-color: rgba(255, 255, 255, 0.09);
    min-height: 1px;
}
.nav-button {
    background-color: transparent;
    background-image: none;
    border: 1px solid transparent;
    border-radius: 11px;
    padding: 10px 12px;
    box-shadow: none;
}
.nav-button:hover {
    background-color: rgba(255, 255, 255, 0.055);
}
.nav-button label {
    color: #BFD2C9;
    font-size: 13px;
    font-weight: 500;
}
.nav-button image {
    color: #9FB8AD;
}
.nav-button.active {
    background-color: #284B3F;
    border-color: rgba(255, 255, 255, 0.055);
}
.nav-button.active label {
    color: #FFF9ED;
    font-weight: 700;
}
.nav-button.active image {
    color: #F2BC64;
}
.nav-pill {
    background-color: rgba(255, 255, 255, 0.07);
    border-radius: 99px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 700;
    color: #C9D9D1;
}
.nav-pill.active {
    background-color: #EAB35B;
    color: #223027;
}
.offline-card {
    background-color: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.065);
    border-radius: 14px;
    padding: 11px 12px;
}
.offline-icon {
    background-color: rgba(234, 179, 91, 0.15);
    border-radius: 10px;
    min-width: 30px;
    min-height: 30px;
}
.offline-icon image {
    color: #EAB35B;
}
.offline-title {
    font-size: 11px;
    font-weight: 700;
    color: #E9F0EB;
}
.offline-sub {
    font-size: 11px;
    color: #8FA99E;
}
.side-week-card {
    background-color: rgba(255, 255, 255, 0.045);
    border: 1px solid rgba(255, 255, 255, 0.065);
    border-radius: 14px;
    padding: 11px 12px 12px 12px;
}
.side-week-title {
    font-size: 11.5px;
    font-weight: 700;
    color: #EDF3EF;
}
.side-progress {
    min-height: 5px;
}
.side-progress trough {
    background-color: rgba(255, 255, 255, 0.10);
    border: none;
    border-radius: 99px;
    min-height: 5px;
}
.side-progress progress {
    background-color: #EAB35B;
    background-image: none;
    border: none;
    border-radius: 99px;
    min-height: 5px;
}
.side-progress.done progress {
    background-color: #8FD3B2;
}

/* ============================================================= header */
.eyebrow {
    font-size: 11px;
    font-weight: 700;
    color: #B36A3D;
}
.page-title {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    font-size: 26px;
    font-weight: 700;
    color: #18261F;
}
.nav-arrow {
    background-color: #FFFFFF;
    background-image: none;
    border: 1px solid #E2DDD2;
    border-radius: 99px;
    padding: 0;
    min-width: 34px;
    min-height: 34px;
    box-shadow: 0 1px 2px rgba(24, 38, 31, 0.04);
}
.nav-arrow:hover {
    background-color: #F8F5EF;
    border-color: #CFC8BA;
}
.nav-arrow:active {
    background-color: #EEE9E0;
}
.nav-arrow image {
    color: #3C4C44;
}
.today-chip {
    background-color: #FFFFFF;
    background-image: none;
    border: 1px solid #E2DDD2;
    border-radius: 99px;
    padding: 0 15px;
    min-height: 34px;
    font-size: 11.5px;
    font-weight: 700;
    color: #2C453A;
    box-shadow: 0 1px 2px rgba(24, 38, 31, 0.04);
}
.today-chip:hover {
    background-color: #F8F5EF;
    border-color: #CFC8BA;
}
.today-chip label {
    color: #2C453A;
    font-weight: 700;
}
.today-chip.is-today {
    background-color: #FBF1DE;
    border-color: #ECCD98;
}
.today-chip.is-today label {
    color: #8C5A12;
}
.primary-button {
    background-color: #1C4638;
    background-image: none;
    border: 1px solid #1C4638;
    border-radius: 12px;
    padding: 9px 15px;
    box-shadow: 0 2px 5px rgba(22, 50, 41, 0.18);
}
.primary-button:hover {
    background-color: #25574A;
    border-color: #25574A;
}
.primary-button:active {
    background-color: #14382C;
    border-color: #14382C;
}
.primary-button label {
    color: #FFF9EE;
    font-size: 12.5px;
    font-weight: 700;
}
.primary-button image {
    color: #F2BC64;
}
.secondary-button {
    background-color: #FFFFFF;
    background-image: none;
    border: 1px solid #DCD6CA;
    border-radius: 11px;
    padding: 9px 15px;
    box-shadow: none;
}
.secondary-button:hover {
    background-color: #F8F5EF;
    border-color: #C9C1B3;
}
.secondary-button label {
    color: #2B3B34;
    font-size: 12.5px;
    font-weight: 700;
}
.soft-button {
    background-color: #F4F0E7;
    background-image: none;
    border: 1px solid #E7E1D5;
    border-radius: 11px;
    padding: 9px 14px;
    box-shadow: none;
}
.soft-button:hover {
    background-color: #ECE7DC;
    border-color: #D9D2C4;
}
.soft-button label {
    color: #2D4D40;
    font-size: 12px;
    font-weight: 700;
}
.soft-button image {
    color: #2D4D40;
}
.quiet-button {
    background-color: transparent;
    background-image: none;
    border: none;
    box-shadow: none;
    padding: 4px 6px;
}
.quiet-button:hover {
    background-color: transparent;
}
.quiet-button label {
    color: #4C6359;
    font-size: 11.5px;
    font-weight: 700;
}
.quiet-button:hover label {
    color: #1E3B30;
}

/* ============================================================== cards */
.card {
    background-color: #FFFFFF;
    border: 1px solid #E5E0D5;
    border-radius: 18px;
    box-shadow: 0 1px 3px rgba(24, 38, 31, 0.045);
}
.stat-card {
    background-color: #FFFFFF;
    border: 1px solid #E5E0D5;
    border-radius: 18px;
    padding: 17px 19px;
    box-shadow: 0 1px 3px rgba(24, 38, 31, 0.045);
}
.stat-card.hero {
    background-color: #1B3B30;
    background-image: linear-gradient(135deg, #1E4135 0%, #173229 100%);
    border-color: #1B3B30;
    box-shadow: 0 3px 10px rgba(22, 50, 41, 0.16);
}
.stat-label {
    font-size: 11px;
    font-weight: 700;
    color: #87938C;
}
.stat-value {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    font-size: 25px;
    font-weight: 700;
    color: #18261F;
}
.stat-sub {
    font-size: 10.5px;
    color: #7B8881;
}
.hero .stat-label {
    color: #A9C1B7;
}
.hero .stat-title {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    font-size: 19px;
    font-weight: 700;
    color: #FBF6EA;
}
.hero .stat-sub {
    color: #B3C8BE;
}
.stat-icon-wrap {
    border-radius: 12px;
    min-width: 42px;
    min-height: 42px;
}
.stat-icon-wrap.amber {
    background-color: #FBF1DF;
}
.stat-icon-wrap.amber image {
    color: #B77B24;
}
.stat-icon-wrap.sage {
    background-color: #E8F3ED;
}
.stat-icon-wrap.sage image {
    color: #2F8467;
}

/* =============================================================== tasks */
.card-header {
    padding: 16px 18px 12px 18px;
}
.card-title {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    font-size: 18px;
    font-weight: 700;
    color: #19271F;
}
.count-pill {
    background-color: #F3EFE6;
    border-radius: 99px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: 700;
    color: #647169;
}
.sort-note {
    font-size: 10px;
    color: #939D97;
}
.hairline {
    background-color: #EFECE5;
    min-height: 1px;
}
.task-list {
    background-color: transparent;
}
.task-list row {
    background-color: transparent;
    background-image: none;
    border: none;
    box-shadow: none;
    padding: 0;
    margin: 0;
}
.task-list row:hover {
    background-color: transparent;
}
.task-row {
    background-color: #FCFBF8;
    border: 1px solid #ECE8DF;
    border-radius: 13px;
    padding: 11px 12px 11px 9px;
}
.task-list row:hover .task-row {
    background-color: #F8F6F0;
    border-color: #E0DACD;
}
.task-row.p1 {
    border-right: 4px solid #D96146;
    padding-right: 9px;
}
.task-row.p2 {
    border-right: 4px solid #DF9B33;
    padding-right: 9px;
}
.task-row.p3 {
    border-right: 4px solid #5089A7;
    padding-right: 9px;
}
.task-row.done {
    background-color: #F8F7F3;
}
.task-row.missed {
    background-color: #FDF7F6;
    border-color: #F1D8D3;
}
.task-title {
    font-size: 13px;
    font-weight: 700;
    color: #1E2D26;
}
.task-title.done {
    color: #84918A;
    font-weight: 500;
}
.task-title.missed {
    color: #A35A50;
    font-weight: 600;
}
.task-meta {
    font-size: 10.5px;
    color: #77847D;
}
.task-meta.missed {
    color: #B06A62;
}
.task-check {
    background-color: #FFFFFF;
    background-image: none;
    border: 2px solid #C2CDC7;
    border-radius: 99px;
    padding: 0;
    min-width: 20px;
    min-height: 20px;
    color: transparent;
    font-size: 12px;
    font-weight: 700;
    box-shadow: none;
}
.task-check:hover {
    border-color: #2F8F6E;
    background-color: #F1F8F4;
}
.task-check label {
    color: rgba(255, 255, 255, 0);
}
.task-check:checked {
    background-color: #2F8F6E;
    border-color: #2F8F6E;
    color: #FFFFFF;
}
.task-check:checked label {
    color: #FFFFFF;
}
.task-check:checked:hover {
    background-color: #267A5D;
    border-color: #267A5D;
}
.task-check.miss {
    color: transparent;
}
.task-check.miss:hover {
    border-color: #D96146;
    background-color: #FBEEEB;
}
.task-check.miss:checked {
    background-color: #D96146;
    border-color: #D96146;
    color: #FFFFFF;
}
.task-check.miss:checked label {
    color: #FFFFFF;
}
.task-check.miss:checked:hover {
    background-color: #C4523A;
    border-color: #C4523A;
}
.task-check.small {
    min-width: 14px;
    min-height: 14px;
    font-size: 11px;
    border-width: 2px;
}
.priority-badge {
    border-radius: 99px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 700;
}
.priority-badge.p1 {
    background-color: #FBECE7;
    color: #A33D29;
}
.priority-badge.p2 {
    background-color: #FBF2E1;
    color: #855810;
}
.priority-badge.p3 {
    background-color: #EAF3F8;
    color: #2D607C;
}
.row-action {
    background-color: transparent;
    background-image: none;
    border: none;
    border-radius: 9px;
    padding: 0;
    min-width: 29px;
    min-height: 29px;
    box-shadow: none;
}
.row-action image {
    color: #A3ADA7;
}
.row-action:hover {
    background-color: #EFEBE2;
}
.row-action:hover image {
    color: #43564D;
}
.row-action.danger:hover {
    background-color: #FBEAE5;
}
.row-action.danger:hover image {
    color: #BD4A33;
}
.empty-icon {
    background-color: #F7F1E5;
    border-radius: 99px;
    min-width: 64px;
    min-height: 64px;
}
.empty-icon image {
    color: #B87A3A;
}
.empty-title {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    font-size: 17px;
    font-weight: 700;
    color: #21332A;
}
.empty-copy {
    font-size: 11.5px;
    color: #7C8882;
}

/* ============================================================ timeline */
.timeline-summary {
    font-size: 10.5px;
    color: #77857D;
}
.legend-label {
    font-size: 11px;
    font-weight: 700;
    color: #7D8982;
}
.legend-swatch {
    border-radius: 99px;
    min-width: 8px;
    min-height: 8px;
}
.legend-swatch.free {
    background-color: #DCEBE1;
    border: 1px solid #C6DDCF;
}
.legend-swatch.p1 {
    background-color: #D96146;
}
.legend-swatch.p2 {
    background-color: #DF9B33;
}
.legend-swatch.p3 {
    background-color: #5089A7;
}
.timeline-scroll {
    background-color: transparent;
    border: none;
}
.timeline-scroll viewport {
    background-color: transparent;
}
.timeline-footer {
    padding: 10px 18px 11px 18px;
}
.task-scroll {
    background-color: transparent;
    border: none;
}
.task-scroll viewport {
    background-color: transparent;
}

/* ================================================================ week */
.week-summary {
    padding: 13px 20px;
}
.week-phrase {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    font-size: 17.5px;
    font-weight: 700;
    color: #18261F;
}
.v-divider {
    background-color: #ECE8DF;
    min-width: 1px;
}
.week-metric-label {
    font-size: 11px;
    font-weight: 700;
    color: #87938C;
}
.week-metric-value {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    font-size: 22px;
    font-weight: 700;
    color: #18261F;
}
.week-day-card {
    background-color: #FFFFFF;
    border: 1px solid #E5E0D5;
    border-radius: 16px;
    box-shadow: 0 1px 3px rgba(24, 38, 31, 0.04);
}
.week-day-card.today {
    border-color: #E4BD7B;
    box-shadow: 0 2px 9px rgba(219, 163, 69, 0.16);
}
.week-day-head {
    background-color: transparent;
    background-image: none;
    border: none;
    border-radius: 15px 15px 8px 8px;
    padding: 11px 11px 5px 12px;
    box-shadow: none;
}
.week-day-head:hover {
    background-color: #FBF8F2;
}
.week-dow {
    font-size: 11px;
    font-weight: 700;
    color: #8A958F;
}
.week-dow.today {
    color: #B06B26;
}
.week-date {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    font-size: 23px;
    font-weight: 700;
    color: #1A2822;
}
.week-month {
    font-size: 10px;
    font-weight: 700;
    color: #89958E;
}
.week-today-pill {
    background-color: #EAB35B;
    color: #2B2A20;
    border-radius: 99px;
    padding: 1px 7px;
    font-size: 10px;
    font-weight: 700;
}
.week-head-arrow {
    color: #B1B9B4;
}
.week-progress {
    min-width: 24px;
    min-height: 4px;
}
.week-progress trough {
    background-color: #EEEBE4;
    border: none;
    border-radius: 99px;
    min-height: 4px;
}
.week-progress progress {
    background-color: #3E9476;
    background-image: none;
    border: none;
    border-radius: 99px;
    min-height: 4px;
}
.week-progress.done progress {
    background-color: #E0A13B;
}
.week-progress-label {
    font-size: 11px;
    font-weight: 700;
    color: #7B8881;
}
.week-col-scroll {
    background-color: transparent;
    border: none;
}
.week-col-scroll viewport {
    background-color: transparent;
}
.week-empty-title {
    font-size: 11px;
    font-weight: 700;
    color: #8A958F;
}
.week-empty-copy {
    font-size: 11px;
    color: #A1AAA5;
}
.week-task {
    border-radius: 10px;
    padding: 5px 7px 5px 5px;
}
.week-task.p1 {
    background-color: #FBEDE8;
    border-right: 3px solid #D96146;
}
.week-task.p2 {
    background-color: #FBF3E4;
    border-right: 3px solid #DF9B33;
}
.week-task.p3 {
    background-color: #ECF4F8;
    border-right: 3px solid #5089A7;
}
.week-task.done {
    background-color: #F5F4F0;
    border-right-color: #B8C2BC;
}
.week-task.missed {
    background-color: #FBEFEB;
    border-right-color: #D96146;
}
.week-task-body {
    background-color: transparent;
    background-image: none;
    border: none;
    border-radius: 6px;
    padding: 1px 3px;
    box-shadow: none;
}
.week-task-body:hover {
    background-color: rgba(255, 255, 255, 0.65);
}
.week-task-time {
    font-size: 11px;
    font-weight: 700;
    color: #8B6A3E;
}
.week-task.p2 .week-task-time {
    color: #8A621F;
}
.week-task.p3 .week-task-time {
    color: #3F7089;
}
.week-task.done .week-task-time {
    color: #96A09B;
}
.week-task.missed .week-task-time {
    color: #B06A62;
}
.week-task-title {
    font-size: 10.5px;
    font-weight: 700;
    color: #24342C;
}
.week-task.done .week-task-title {
    color: #8A9690;
    font-weight: 500;
}
.week-task.missed .week-task-title {
    color: #A35A50;
}
.week-add-button {
    background-color: #F5F2EB;
    background-image: none;
    border: 1px solid #ECE7DC;
    border-radius: 9px;
    padding: 6px 7px;
    box-shadow: none;
}
.week-add-button:hover {
    background-color: #ECE7DB;
    border-color: #DDD6C8;
}
.week-add-button label {
    color: #405D50;
    font-size: 10px;
    font-weight: 700;
}
.week-add-button image {
    color: #5C7C6C;
}

/* =============================================================== toast */
.toast {
    background-color: #1B3028;
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 13px;
    padding: 10px 12px 10px 16px;
    box-shadow: 0 7px 22px rgba(12, 25, 20, 0.28);
}
.toast label {
    color: #F6F2E8;
    font-size: 12px;
    font-weight: 500;
}
.toast-action {
    background-color: rgba(234, 179, 91, 0.14);
    background-image: none;
    border: none;
    border-radius: 8px;
    padding: 5px 11px;
    box-shadow: none;
}
.toast-action:hover {
    background-color: rgba(234, 179, 91, 0.25);
}
.toast-action label {
    color: #F2BC64;
    font-size: 11.5px;
    font-weight: 700;
}

/* ============================================================== dialog */
.dialog-body {
    padding: 22px 26px 22px 26px;
}
.dialog-icon-wrap {
    background-color: #F4EBDC;
    border-radius: 13px;
    min-width: 42px;
    min-height: 42px;
}
.dialog-icon-wrap image {
    color: #A96D2C;
}
.dialog-hint {
    font-size: 10px;
    color: #949E98;
}
.dialog-title {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    font-size: 23px;
    font-weight: 700;
    color: #19271F;
}
.dialog-sub {
    font-size: 11px;
    color: #7C8882;
}
.field-label {
    font-size: 11px;
    font-weight: 700;
    color: #7D8982;
}
.dialog-entry {
    background-color: #FFFFFF;
    background-image: none;
    border: 1px solid #DED8CC;
    border-radius: 11px;
    padding: 10px 12px;
    min-height: 22px;
    color: #1A2822;
    font-size: 13.5px;
    font-weight: 500;
    box-shadow: none;
}
.dialog-entry:focus {
    border-color: #2F7B62;
    box-shadow: 0 0 0 3px rgba(47, 123, 98, 0.13);
}
.date-button {
    background-color: #FFFFFF;
    background-image: none;
    border: 1px solid #DED8CC;
    border-radius: 11px;
    padding: 9px 12px;
    box-shadow: none;
}
.date-button:hover {
    background-color: #F8F5EF;
    border-color: #C9C2B5;
}
.date-button label {
    color: #24352D;
    font-size: 12.5px;
    font-weight: 700;
}
.date-button image {
    color: #688177;
}
.time-field {
    background-color: #FFFFFF;
    background-image: none;
    border: 1px solid #DED8CC;
    border-radius: 11px;
    padding: 2px 4px;
    min-height: 38px;
    box-shadow: none;
}
.time-field.focused {
    border-color: #2F7B62;
    box-shadow: 0 0 0 3px rgba(47, 123, 98, 0.13);
}
.time-field entry {
    background-color: transparent;
    background-image: none;
    border: none;
    box-shadow: none;
    padding: 0;
    color: #1A2822;
    font-size: 16px;
    font-weight: 700;
    min-height: 26px;
}
.time-spin-btn {
    background-color: #F6F3EC;
    background-image: none;
    border: none;
    border-radius: 8px;
    padding: 0;
    min-width: 22px;
    min-height: 22px;
    color: #4C6258;
    font-size: 14px;
    font-weight: 700;
    box-shadow: none;
}
.time-spin-btn:hover {
    background-color: #E9E4D8;
    color: #1C4638;
}
.quick-label {
    font-size: 11px;
    font-weight: 700;
    color: #7D8982;
}
.quick-time-btn {
    background-color: #F3F0E9;
    background-image: none;
    border: 1px solid #E4DED2;
    border-radius: 99px;
    padding: 3px 10px;
    min-height: 26px;
    font-size: 10.5px;
    font-weight: 700;
    color: #4C5E55;
    box-shadow: none;
}
.quick-time-btn:hover {
    background-color: #E9E4D9;
    border-color: #D6CEBE;
    color: #1C4638;
}
.from-to-label {
    font-size: 12px;
    font-weight: 700;
    color: #55655D;
}
.time-colon {
    font-family: "Nazli", "DejaVu Sans", sans-serif;
    font-size: 20px;
    font-weight: 700;
    color: #89958E;
}
.duration-chip {
    background-color: #F2EEE5;
    border-radius: 99px;
    padding: 5px 11px;
    font-size: 10.5px;
    font-weight: 700;
    color: #55655D;
}
.duration-chip.bad {
    background-color: #FBEAE5;
    color: #A63F29;
}
.priority-option {
    background-color: #FFFFFF;
    background-image: none;
    border: 1px solid #DED8CC;
    border-radius: 11px;
    padding: 9px 8px;
    box-shadow: none;
}
.priority-option:hover {
    background-color: #F8F5EF;
}
.priority-option:checked {
    background-color: #1C4638;
    border-color: #1C4638;
    box-shadow: 0 2px 5px rgba(22, 50, 41, 0.16);
}
.priority-option label {
    color: #3E4F47;
    font-size: 11.5px;
    font-weight: 700;
}
.priority-option:checked label {
    color: #FFF9EE;
}
.priority-option .p-dot {
    font-size: 11px;
}
.priority-option.p1 .p-dot {
    color: #D96146;
}
.priority-option.p2 .p-dot {
    color: #DF9B33;
}
.priority-option.p3 .p-dot {
    color: #5089A7;
}
.priority-option.prio-desc {
    font-size: 11px;
    font-weight: 500;
    color: #84908A;
}
.priority-option:checked .prio-desc {
    color: #B9CEC4;
}
.form-error {
    background-color: #FBEAE5;
    border: 1px solid #F0CDC4;
    border-radius: 10px;
    padding: 8px 11px;
    color: #9E3B27;
    font-size: 11.5px;
    font-weight: 500;
}
.dialog-footer {
    background-color: #F4F1EA;
    border-top: 1px solid #E8E3D9;
    padding: 14px 24px;
}
popover.background {
    background-color: #FFFFFF;
    border: 1px solid #DDD7CB;
    border-radius: 12px;
    padding: 8px;
    box-shadow: 0 8px 24px rgba(16, 30, 24, 0.17);
}
.jalali-cal-title {
    font-size: 14px;
    font-weight: 700;
    color: #1C4638;
}
.jalali-cal-dow {
    font-size: 11px;
    font-weight: 700;
    color: #87938C;
    padding: 3px;
}
.jalali-day-btn {
    background-color: transparent;
    background-image: none;
    border: 1px solid transparent;
    border-radius: 99px;
    box-shadow: none;
    padding: 3px;
    margin: 1px;
    min-width: 30px;
    min-height: 30px;
}
.jalali-day-btn label {
    font-size: 12px;
    font-weight: 600;
    color: #24352D;
}
.jalali-day-btn:hover {
    background-color: #F2EEE5;
}
.jalali-day-btn.today {
    border-color: #EAB35B;
}
.jalali-day-btn.today label {
    color: #B06B26;
    font-weight: 700;
}
.jalali-day-btn.selected,
.jalali-day-btn.selected:hover {
    background-color: #1C4638;
    border-color: #1C4638;
}
.jalali-day-btn.selected label {
    color: #FFF9EE;
    font-weight: 700;
}
.jalali-nav-btn {
    background-color: transparent;
    background-image: none;
    border: none;
    border-radius: 8px;
    box-shadow: none;
    padding: 4px;
    min-width: 28px;
    min-height: 28px;
}
.jalali-nav-btn:hover {
    background-color: #F2EEE5;
}
.jalali-nav-btn image {
    color: #3C5648;
}

/* =========================================================== scrollbars */
scrollbar {
    background-color: transparent;
    background-image: none;
    border: none;
    padding: 0;
    min-width: 11px;
    min-height: 11px;
}
scrollbar.vertical {
    border-left: none;
}
scrollbar.horizontal {
    border-top: none;
}
scrollbar button {
    background-color: transparent;
    background-image: none;
    border: none;
    box-shadow: none;
    padding: 0;
    margin: 0;
    min-width: 0;
    min-height: 0;
    color: transparent;
    -gtk-icon-source: none;
}
scrollbar slider {
    background-color: #D3CEC3;
    background-image: none;
    border: none;
    border-radius: 99px;
    min-width: 5px;
    min-height: 28px;
    margin: 3px;
}
scrollbar slider:hover {
    background-color: #B7B1A5;
}
scrollbar trough {
    background-color: transparent;
    background-image: none;
    border: none;
}

/* ========================================================== message box */
messagedialog {
    background-color: #FAF8F3;
}
messagedialog .dialog-action-area button {
    background-color: #1C4638;
    background-image: none;
    color: #FFF9EE;
    border: none;
    border-radius: 10px;
    padding: 8px 16px;
    box-shadow: none;
}
messagedialog .dialog-action-area button label {
    color: #FFF9EE;
    font-weight: 700;
}
tooltip {
    background-color: #1B3028;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 8px;
    padding: 4px 8px;
}
tooltip label {
    color: #F5F1E7;
    font-size: 11px;
}
"""
