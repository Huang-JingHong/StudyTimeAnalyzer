"""
学时达标计算器 - 自定义日历控件
支持翻月、翻年、日期选择，带最小日期约束。
"""
import calendar
from datetime import date

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QSizePolicy,
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

PRIMARY = "#4285F4"
PRIMARY_LIGHT = "#E8F0FE"
TEXT_PRIMARY = "#202124"
TEXT_SECONDARY = "#5F6368"
TEXT_DISABLED = "#BDC1C6"
SURFACE = "#FFFFFF"
BORDER = "#DADCE0"
TODAY_BORDER = "#4285F4"

DAY_NAMES = ["日", "一", "二", "三", "四", "五", "六"]

NAV_BTN_STYLE = f"""
    QPushButton {{
        background: transparent;
        border: 1px solid {BORDER};
        border-radius: 16px;
        color: {TEXT_PRIMARY};
        font-size: 16px;
        font-weight: bold;
        min-width: 32px;
        min-height: 32px;
        max-width: 32px;
        max-height: 32px;
    }}
    QPushButton:hover {{
        background-color: {PRIMARY_LIGHT};
        border-color: {PRIMARY};
        color: {PRIMARY};
    }}
    QPushButton:pressed {{
        background-color: {PRIMARY};
        color: white;
    }}
    QPushButton:disabled {{
        color: {TEXT_DISABLED};
        border-color: {BORDER};
    }}
"""

MONTH_LABEL_STYLE = f"""
    QLabel {{
        color: {TEXT_PRIMARY};
        font-size: 15px;
        font-weight: bold;
        font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
    }}
"""

DAY_HEADER_STYLE = f"""
    QLabel {{
        color: {TEXT_SECONDARY};
        font-size: 12px;
        font-weight: bold;
        font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
        padding: 4px 0;
    }}
"""


def _day_btn_style(is_selected: bool, is_today: bool, is_enabled: bool) -> str:
    if not is_enabled:
        return f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {TEXT_DISABLED};
                font-size: 13px;
                border-radius: 18px;
                min-width: 36px; min-height: 36px;
                max-width: 36px; max-height: 36px;
            }}
        """
    if is_selected:
        return f"""
            QPushButton {{
                background-color: {PRIMARY};
                color: white;
                border: none;
                border-radius: 18px;
                font-size: 13px;
                font-weight: bold;
                min-width: 36px; min-height: 36px;
                max-width: 36px; max-height: 36px;
            }}
        """
    if is_today:
        return f"""
            QPushButton {{
                background: transparent;
                border: 2px solid {TODAY_BORDER};
                color: {PRIMARY};
                font-size: 13px;
                font-weight: bold;
                border-radius: 18px;
                min-width: 36px; min-height: 36px;
                max-width: 36px; max-height: 36px;
            }}
            QPushButton:hover {{
                background-color: {PRIMARY_LIGHT};
            }}
        """
    return f"""
        QPushButton {{
            background: transparent;
            border: none;
            color: {TEXT_PRIMARY};
            font-size: 13px;
            border-radius: 18px;
            min-width: 36px; min-height: 36px;
            max-width: 36px; max-height: 36px;
        }}
        QPushButton:hover {{
            background-color: {PRIMARY_LIGHT};
        }}
    """


class CalendarWidget(QWidget):
    """自定义日历控件，支持翻月/翻年导航和最小日期限制。"""

    date_changed = pyqtSignal(object)  # emits datetime.date

    def __init__(self, parent=None):
        super().__init__(parent)
        today = date.today()
        self._min_date = date(2026, 1, 1)
        self._selected = max(today, self._min_date)
        self._view_year = self._selected.year
        self._view_month = self._selected.month
        self._day_buttons: list[QPushButton] = []
        self._init_ui()
        self._refresh()

    @property
    def selected_date(self) -> date:
        return self._selected

    @selected_date.setter
    def selected_date(self, d: date):
        if d < self._min_date:
            d = self._min_date
        self._selected = d
        self._view_year = d.year
        self._view_month = d.month
        self._refresh()
        self.date_changed.emit(d)

    def set_min_date(self, d: date):
        self._min_date = d
        if self._selected < d:
            self._selected = d
        self._refresh()

    # ── UI construction ──────────────────────────────────────────────

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 8)
        root.setSpacing(4)

        nav = QHBoxLayout()
        nav.setSpacing(6)
        self._btn_py = self._nav_btn("«")
        self._btn_pm = self._nav_btn("‹")
        self._lbl_month = QLabel()
        self._lbl_month.setAlignment(Qt.AlignCenter)
        self._lbl_month.setStyleSheet(MONTH_LABEL_STYLE)
        self._btn_nm = self._nav_btn("›")
        self._btn_ny = self._nav_btn("»")

        nav.addWidget(self._btn_py)
        nav.addWidget(self._btn_pm)
        nav.addStretch()
        nav.addWidget(self._lbl_month)
        nav.addStretch()
        nav.addWidget(self._btn_nm)
        nav.addWidget(self._btn_ny)
        root.addLayout(nav)

        self._btn_py.clicked.connect(lambda: self._navigate(-12))
        self._btn_pm.clicked.connect(lambda: self._navigate(-1))
        self._btn_nm.clicked.connect(lambda: self._navigate(1))
        self._btn_ny.clicked.connect(lambda: self._navigate(12))

        hdr = QHBoxLayout()
        hdr.setSpacing(0)
        for name in DAY_NAMES:
            lbl = QLabel(name)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet(DAY_HEADER_STYLE)
            lbl.setFixedWidth(40)
            hdr.addWidget(lbl)
        root.addLayout(hdr)

        self._grid = QGridLayout()
        self._grid.setSpacing(2)
        for r in range(6):
            for c in range(7):
                btn = QPushButton("")
                btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
                btn.setFixedSize(36, 36)
                btn.setCursor(Qt.PointingHandCursor)
                btn.clicked.connect(self._make_day_click(r, c))
                self._grid.addWidget(btn, r, c, Qt.AlignCenter)
                self._day_buttons.append(btn)
        root.addLayout(self._grid)

    def _nav_btn(self, text: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setStyleSheet(NAV_BTN_STYLE)
        btn.setCursor(Qt.PointingHandCursor)
        return btn

    def _make_day_click(self, row: int, col: int):
        def handler():
            idx = row * 7 + col
            btn = self._day_buttons[idx]
            txt = btn.text()
            if txt and btn.isEnabled():
                day = int(txt)
                new_date = date(self._view_year, self._view_month, day)
                if new_date >= self._min_date:
                    self._selected = new_date
                    self._refresh()
                    self.date_changed.emit(new_date)
        return handler

    # ── Navigation ───────────────────────────────────────────────────

    def _navigate(self, delta_months: int):
        m = self._view_year * 12 + (self._view_month - 1) + delta_months
        self._view_year = m // 12
        self._view_month = m % 12 + 1
        self._refresh()

    # ── Refresh display ──────────────────────────────────────────────

    def _refresh(self):
        y, m = self._view_year, self._view_month
        self._lbl_month.setText(f"{y}年 {m}月")

        can_go_back = date(y, m, 1) > date(self._min_date.year, self._min_date.month, 1)
        self._btn_py.setEnabled(y - 1 >= self._min_date.year or (y - 1 == self._min_date.year - 1 and False) or can_go_back)
        self._btn_pm.setEnabled(can_go_back)

        first_weekday, total_days = calendar.monthrange(y, m)
        offset = (first_weekday + 1) % 7  # Monday=0 → Sunday first column
        today = date.today()

        for idx, btn in enumerate(self._day_buttons):
            day = idx - offset + 1
            if 1 <= day <= total_days:
                btn.setText(str(day))
                btn.setVisible(True)
                current = date(y, m, day)
                enabled = current >= self._min_date
                btn.setEnabled(enabled)
                is_sel = current == self._selected
                is_today = current == today
                btn.setStyleSheet(_day_btn_style(is_sel, is_today, enabled))
            else:
                btn.setText("")
                btn.setEnabled(False)
                btn.setVisible(True)
                btn.setStyleSheet(_day_btn_style(False, False, False))
