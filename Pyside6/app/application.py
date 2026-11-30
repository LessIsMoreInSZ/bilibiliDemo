from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget,
)

from .dashboard import DashboardPage
from .motion import MotionPage


STYLE = """
QWidget { color: #24354b; font-size: 13px; }
QMainWindow, QWidget#Workspace { background: #f1f5f9; }
QFrame#Sidebar { background: #112238; border: none; }
QLabel#Brand { color: #f8fafc; font-size: 24px; font-weight: 700; }
QLabel#BrandSub { color: #91a7c2; font-size: 12px; }
QLabel#SidebarSmall { color: #8ea4bf; font-size: 12px; }
QLabel#SidebarPill { color: #5eead4; background: #193a48; padding: 9px; border-radius: 6px; }
QPushButton#Nav { background: transparent; color: #b5c7dd; border: none;
    text-align: left; padding: 14px 12px; border-radius: 7px; font-size: 14px; }
QPushButton#Nav:hover { background: #1c344f; }
QPushButton#Nav:checked { background: #0f766e; color: white; font-weight: 600; }
QFrame#Card { background: white; border: 1px solid #e1e8f0; border-radius: 10px; }
QLabel#PageTitle { font-size: 27px; font-weight: 700; color: #172b42; }
QLabel#SectionTitle { font-size: 14px; font-weight: 600; color: #23374e; }
QLabel#Muted { color: #748299; font-size: 12px; }
QLabel#KpiValue { font-size: 26px; font-weight: 700; }
QLabel#Status { font-weight: 600; color: #0f766e; }
QLabel#Notice { color: #11665f; background: #def3ee; border: 1px solid #c0e7df;
    padding: 10px 14px; border-radius: 7px; font-size: 12px; }
QLabel#Position { color: #0f766e; font-size: 15px; font-weight: 600; }
QPushButton { background: white; color: #344861; border: 1px solid #d5dfeb;
    border-radius: 6px; padding: 8px 13px; min-height: 19px; }
QPushButton:hover { background: #edf7f6; border-color: #6ab9b0; }
QPushButton:pressed { background: #d2eeea; }
QPushButton:disabled { color: #a5afbc; border-color: #e5eaf0; background: #f5f7fa; }
QPushButton#Primary { background: #0f766e; color: white; border-color: #0f766e; }
QPushButton#Primary:hover { background: #0d9488; }
QPushButton#Primary:disabled { background: #a6c9c3; border-color: #a6c9c3; }
QPushButton#Danger { color: #b93838; background: #fff4f4; border-color: #f1c8c8; }
QPushButton#Danger:hover { background: #ffe3e3; }
QPushButton#Danger:disabled { color: #bba4a4; background: #faf6f6; border-color: #e8dddd; }
QComboBox, QDoubleSpinBox { background: white; border: 1px solid #d5dfeb;
    padding: 6px 9px; border-radius: 5px; min-height: 20px; }
QComboBox QAbstractItemView { background: white; selection-background-color: #d4eee9; }
QPlainTextEdit { border: none; background: #f8fafc; color: #52647b;
    border-radius: 5px; padding: 7px; font-size: 12px; }
QTableWidget { background: white; border: none; gridline-color: #edf1f6;
    selection-background-color: #e0f2ef; selection-color: #0f766e; }
QTableWidget::item { padding: 5px; }
QHeaderView::section { background: #f4f7fa; color: #718198; border: none;
    border-bottom: 1px solid #e4ebf2; padding: 7px 3px; font-size: 12px; }
QCheckBox { spacing: 7px; }
QToolTip { background: #172b42; color: white; border: none; padding: 5px; }
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PCBase Lab · PySide6 跨平台上位机")
        self.resize(1440, 1000)
        self.setMinimumSize(1100, 780)
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(218)
        nav_layout = QVBoxLayout(sidebar)
        nav_layout.setContentsMargins(20, 32, 20, 24)
        nav_layout.setSpacing(12)
        brand = QLabel("PCBase LAB")
        brand.setObjectName("Brand")
        nav_layout.addWidget(brand)
        sub = QLabel("CROSS-PLATFORM HMI")
        sub.setObjectName("BrandSub")
        nav_layout.addWidget(sub)
        nav_layout.addSpacing(35)
        nav_hint = QLabel("工作空间")
        nav_hint.setObjectName("SidebarSmall")
        nav_layout.addWidget(nav_hint)
        self.nav_buttons = []
        group = QButtonGroup(self)
        for index, text in enumerate(("01   数据采集与看板", "02   运动控制")):
            button = QPushButton(text)
            button.setObjectName("Nav")
            button.setCheckable(True)
            group.addButton(button, index)
            nav_layout.addWidget(button)
            self.nav_buttons.append(button)
        nav_layout.addStretch()
        pill = QLabel("●  模拟模式 / DEMO")
        pill.setObjectName("SidebarPill")
        nav_layout.addWidget(pill)
        hint = QLabel("内置模拟设备，无需硬件\nQt Widgets · PySide6\nWindows / Linux / macOS")
        hint.setObjectName("SidebarSmall")
        nav_layout.addWidget(hint)
        layout.addWidget(sidebar)
        workspace = QWidget()
        workspace.setObjectName("Workspace")
        right = QVBoxLayout(workspace)
        right.setContentsMargins(26, 22, 26, 16)
        right.setSpacing(14)
        top = QHBoxLayout()
        breadcrumb = QLabel("设备控制工作台  /  DEMO 01")
        breadcrumb.setObjectName("Muted")
        top.addWidget(breadcrumb)
        top.addStretch()
        self.mode_badge = QLabel("LOCAL SIMULATOR  ·  v0.1.0")
        self.mode_badge.setObjectName("Muted")
        top.addWidget(self.mode_badge)
        right.addLayout(top)
        self.pages = QStackedWidget()
        self.dashboard = DashboardPage()
        self.motion = MotionPage()
        for page in (self.dashboard, self.motion):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
            scroll.setWidget(page)
            self.pages.addWidget(scroll)
        right.addWidget(self.pages, 1)
        footer = QLabel("采集任务在后台线程运行；运动页面仅作功能仿真，不作为实时控制器。")
        footer.setObjectName("Muted")
        right.addWidget(footer)
        layout.addWidget(workspace, 1)
        self.setCentralWidget(central)
        group.idClicked.connect(self.switch_page)
        self.nav_buttons[0].setChecked(True)
        app = QApplication.instance()
        if app is not None:
            app.applicationStateChanged.connect(self.application_state_changed)

    def switch_page(self, index: int):
        if index != 1:
            self.motion.leave_page()
        self.pages.setCurrentIndex(index)
        self.nav_buttons[index].setChecked(True)

    def application_state_changed(self, state):
        if state != Qt.ApplicationState.ApplicationActive:
            self.motion.stop_jog()

    def closeEvent(self, event):
        self.motion.leave_page()
        self.motion.model.stop_all()
        if not self.dashboard.shutdown():
            QMessageBox.warning(self, "正在退出", "采集线程尚未退出，请稍后重试。")
            event.ignore()
            return
        self.motion.timer.stop()
        event.accept()


def configure_app(app: QApplication):
    app.setApplicationName("PCBase Control Workbench")
    app.setOrganizationName("PCBaseLab")
    families = set(QFontDatabase.families())
    # Qt's offscreen Windows backend may not enumerate installed fonts.
    # Register system files only when enumeration is empty; normal desktops
    # retain their native font database and no font is redistributed.
    if not families and sys.platform == "win32":
        font_dir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        for filename in ("msyh.ttc", "msyhbd.ttc", "segoeui.ttf"):
            path = font_dir / filename
            if path.is_file():
                QFontDatabase.addApplicationFont(str(path))
        families = set(QFontDatabase.families())
    family = next((name for name in ("Microsoft YaHei UI", "Microsoft YaHei",
                                    "PingFang SC", "Noto Sans CJK SC", "Segoe UI")
                   if name in families), app.font().family())
    app.setFont(QFont(family, 10))
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)


def main() -> int:
    app = QApplication(sys.argv)
    configure_app(app)
    window = MainWindow()
    window.show()
    return app.exec()
