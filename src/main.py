"""
学时达标分析工具 - 主窗口与应用入口
"""
import sys
import os
from datetime import date

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFileDialog, QFrame, QGraphicsDropShadowEffect,
    QProgressBar, QSizePolicy,
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QFont, QColor, QIcon

from calendar_widget import CalendarWidget
from excel_handler import process_workbook, save_workbook

# ── Google-style color palette ──────────────────────────────────────
PRIMARY = "#4285F4"
PRIMARY_DARK = "#3367D6"
PRIMARY_LIGHT = "#E8F0FE"
GREEN = "#34A853"
GREEN_LIGHT = "#E6F4EA"
YELLOW = "#FBBC05"
YELLOW_LIGHT = "#FEF7E0"
RED = "#EA4335"
RED_LIGHT = "#FCE8E6"
BG = "#F8F9FA"
SURFACE = "#FFFFFF"
TEXT_PRIMARY = "#202124"
TEXT_SECONDARY = "#5F6368"
BORDER = "#DADCE0"


APP_STYLE = f"""
    QMainWindow {{
        background-color: {BG};
    }}
    QLabel {{
        font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
    }}
    QPushButton {{
        font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
    }}
    QProgressBar {{
        border: none;
        border-radius: 4px;
        background-color: #E8EAED;
        text-align: center;
        font-size: 11px;
        color: {TEXT_SECONDARY};
        max-height: 8px;
    }}
    QProgressBar::chunk {{
        border-radius: 4px;
        background-color: {PRIMARY};
    }}
"""


def _card_shadow() -> QGraphicsDropShadowEffect:
    shadow = QGraphicsDropShadowEffect()
    shadow.setBlurRadius(18)
    shadow.setOffset(0, 2)
    shadow.setColor(QColor(0, 0, 0, 30))
    return shadow


# ── Drop area widget ────────────────────────────────────────────────

class DropArea(QFrame):
    """可拖放 Excel 文件的区域，也可点击选择文件。"""

    file_dropped = pyqtSignal(str)

    _NORMAL_STYLE = f"""
        DropArea {{
            background-color: {SURFACE};
            border: 2px dashed {BORDER};
            border-radius: 12px;
        }}
    """
    _HOVER_STYLE = f"""
        DropArea {{
            background-color: {PRIMARY_LIGHT};
            border: 2px solid {PRIMARY};
            border-radius: 12px;
        }}
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setMinimumHeight(130)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet(self._NORMAL_STYLE)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        icon_label = QLabel("📂")
        icon_label.setFont(QFont("Segoe UI Emoji", 28))
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        text_label = QLabel("将 Excel 文件拖放到这里")
        text_label.setFont(QFont("Microsoft YaHei", 12))
        text_label.setStyleSheet(f"color: {TEXT_PRIMARY}; border: none;")
        text_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(text_label)

        sub_label = QLabel("或点击此处选择文件")
        sub_label.setFont(QFont("Microsoft YaHei", 10))
        sub_label.setStyleSheet(f"color: {TEXT_SECONDARY}; border: none;")
        sub_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(sub_label)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                path = url.toLocalFile()
                if path.lower().endswith((".xlsx", ".xls")):
                    event.acceptProposedAction()
                    self.setStyleSheet(self._HOVER_STYLE)
                    return

    def dragLeaveEvent(self, event):
        self.setStyleSheet(self._NORMAL_STYLE)

    def dropEvent(self, event):
        self.setStyleSheet(self._NORMAL_STYLE)
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith((".xlsx", ".xls")):
                self.file_dropped.emit(path)
                return

    def mousePressEvent(self, event):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 Excel 文件", "",
            "Excel 文件 (*.xlsx);;所有文件 (*)"
        )
        if path:
            self.file_dropped.emit(path)


# ── Worker thread ───────────────────────────────────────────────────

class ProcessWorker(QThread):
    progress = pyqtSignal(int)
    finished = pyqtSignal(object, dict)
    error = pyqtSignal(str)

    def __init__(self, file_path: str, query_date: date):
        super().__init__()
        self.file_path = file_path
        self.query_date = query_date

    def run(self):
        try:
            wb, summary = process_workbook(
                self.file_path, self.query_date, self.progress.emit
            )
            self.finished.emit(wb, summary)
        except Exception as e:
            self.error.emit(str(e))


# ── Main window ─────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("学时达标分析工具")
        self.setMinimumSize(500, 740)
        self.resize(520, 780)
        self._wb = None
        self._file_path = None
        self._worker = None
        self._init_ui()

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(28, 20, 28, 20)
        root.setSpacing(14)

        # Title
        title = QLabel("学时达标分析工具")
        title.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(f"color: {PRIMARY};")
        root.addWidget(title)

        subtitle = QLabel("自动判断员工学习时长是否达标")
        subtitle.setFont(QFont("Microsoft YaHei", 10))
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet(f"color: {TEXT_SECONDARY};")
        root.addWidget(subtitle)

        root.addSpacing(4)

        # Calendar card
        cal_card = QFrame()
        cal_card.setStyleSheet(f"""
            QFrame {{
                background-color: {SURFACE};
                border-radius: 12px;
                border: 1px solid {BORDER};
            }}
        """)
        cal_card.setGraphicsEffect(_card_shadow())
        cal_layout = QVBoxLayout(cal_card)
        cal_layout.setContentsMargins(12, 8, 12, 8)

        cal_title = QLabel("查询截止日期")
        cal_title.setFont(QFont("Microsoft YaHei", 11, QFont.Bold))
        cal_title.setStyleSheet(f"color: {TEXT_PRIMARY}; border: none;")
        cal_layout.addWidget(cal_title)

        self._calendar = CalendarWidget()
        self._calendar.date_changed.connect(self._on_date_changed)
        cal_layout.addWidget(self._calendar)

        self._date_display = QLabel(
            f"已选日期：{self._calendar.selected_date.strftime('%Y-%m-%d')}"
        )
        self._date_display.setFont(QFont("Microsoft YaHei", 10))
        self._date_display.setAlignment(Qt.AlignCenter)
        self._date_display.setStyleSheet(
            f"color: {PRIMARY}; font-weight: bold; border: none;"
        )
        cal_layout.addWidget(self._date_display)
        root.addWidget(cal_card)

        # Drop area
        self._drop = DropArea()
        self._drop.file_dropped.connect(self._on_file)
        self._drop.setGraphicsEffect(_card_shadow())
        root.addWidget(self._drop)

        # File info
        self._file_label = QLabel("")
        self._file_label.setFont(QFont("Microsoft YaHei", 9))
        self._file_label.setStyleSheet(f"color: {TEXT_SECONDARY};")
        self._file_label.setAlignment(Qt.AlignCenter)
        self._file_label.setVisible(False)
        root.addWidget(self._file_label)

        # Progress bar
        self._progress = QProgressBar()
        self._progress.setVisible(False)
        self._progress.setTextVisible(False)
        self._progress.setFixedHeight(6)
        root.addWidget(self._progress)

        # Status
        self._status = QLabel("")
        self._status.setFont(QFont("Microsoft YaHei", 11))
        self._status.setAlignment(Qt.AlignCenter)
        self._status.setVisible(False)
        root.addWidget(self._status)

        # Summary
        self._summary = QLabel("")
        self._summary.setFont(QFont("Microsoft YaHei", 10))
        self._summary.setAlignment(Qt.AlignCenter)
        self._summary.setWordWrap(True)
        self._summary.setVisible(False)
        root.addWidget(self._summary)

        # Export button
        self._export_btn = QPushButton("  导出报告  ")
        self._export_btn.setFont(QFont("Microsoft YaHei", 13, QFont.Bold))
        self._export_btn.setMinimumHeight(48)
        self._export_btn.setCursor(Qt.PointingHandCursor)
        self._export_btn.setEnabled(False)
        self._export_btn.clicked.connect(self._on_export)
        self._update_export_btn_style()
        root.addWidget(self._export_btn)

        root.addStretch()

    # ── Slots ────────────────────────────────────────────────────────

    def _on_date_changed(self, d: date):
        self._date_display.setText(f"已选日期：{d.strftime('%Y-%m-%d')}")

    def _on_file(self, path: str):
        self._file_path = path
        name = os.path.basename(path)
        self._file_label.setText(f"文件：{name}")
        self._file_label.setVisible(True)
        self._set_status("正在解析...", PRIMARY)
        self._summary.setVisible(False)
        self._progress.setValue(0)
        self._progress.setVisible(True)
        self._export_btn.setEnabled(False)
        self._update_export_btn_style()
        self._wb = None

        self._worker = ProcessWorker(path, self._calendar.selected_date)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_done)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_progress(self, value: int):
        self._progress.setValue(value)

    def _on_done(self, wb, summary: dict):
        self._wb = wb
        self._progress.setValue(100)
        self._progress.setVisible(False)

        self._set_status("解析完成 ✓", GREEN)
        total = summary.get("总计", 0)
        passed = summary.get("通过", 0)
        failed = summary.get("未通过", 0)
        na = summary.get("不适用", 0)

        parts = []
        parts.append(f'<span style="color:{GREEN}; font-weight:bold;">通过 {passed}人</span>')
        parts.append(f'<span style="color:{RED}; font-weight:bold;">未通过 {failed}人</span>')
        if na > 0:
            parts.append(f'<span style="color:{YELLOW}; font-weight:bold;">不适用 {na}人</span>')
        parts.append(f'<span style="color:{TEXT_SECONDARY};">共 {total}人</span>')

        self._summary.setText("  |  ".join(parts))
        self._summary.setVisible(True)
        self._export_btn.setEnabled(True)
        self._update_export_btn_style()

    def _on_error(self, msg: str):
        self._progress.setVisible(False)
        self._set_status(f"解析失败：{msg}", RED)

    def _on_export(self):
        if self._wb is None:
            return

        default_name = ""
        if self._file_path:
            base = os.path.splitext(os.path.basename(self._file_path))[0]
            default_name = f"{base}_达标分析结果.xlsx"

        path, _ = QFileDialog.getSaveFileName(
            self, "保存报告", default_name,
            "Excel 文件 (*.xlsx)"
        )
        if not path:
            return

        try:
            save_workbook(self._wb, path)
            self._set_status(f"报告已导出 ✓", GREEN)
        except Exception as e:
            self._set_status(f"导出失败：{e}", RED)

    # ── Helpers ──────────────────────────────────────────────────────

    def _set_status(self, text: str, color: str):
        self._status.setText(text)
        self._status.setStyleSheet(f"color: {color}; font-weight: bold;")
        self._status.setVisible(True)

    def _update_export_btn_style(self):
        if self._export_btn.isEnabled():
            self._export_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {PRIMARY};
                    color: white;
                    border: none;
                    border-radius: 10px;
                    padding: 8px 32px;
                }}
                QPushButton:hover {{
                    background-color: {PRIMARY_DARK};
                }}
                QPushButton:pressed {{
                    background-color: #2A56C6;
                }}
            """)
        else:
            self._export_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {BORDER};
                    color: {TEXT_SECONDARY};
                    border: none;
                    border-radius: 10px;
                    padding: 8px 32px;
                }}
            """)


# ── Entry point ─────────────────────────────────────────────────────

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)

    font = QFont("Microsoft YaHei", 10)
    font.setStyleStrategy(QFont.PreferAntialias)
    app.setFont(font)

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
