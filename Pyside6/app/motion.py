from __future__ import annotations

import time
from datetime import datetime

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QGridLayout, QHBoxLayout,
    QHeaderView, QLabel, QPlainTextEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from .core.models import MotionSimulator
from .widgets import Card, StageView


def spin(minimum: float, maximum: float, value: float, suffix: str) -> QDoubleSpinBox:
    widget = QDoubleSpinBox()
    widget.setDecimals(3)
    widget.setRange(minimum, maximum)
    widget.setValue(value)
    widget.setSuffix(suffix)
    widget.setKeyboardTracking(False)
    return widget


class MotionPage(QWidget):
    def __init__(self):
        super().__init__()
        self.model = MotionSimulator()
        self._last_tick = time.monotonic()
        self._last_modes = {name: axis.mode for name, axis in self.model.axes.items()}
        self.jog_axis: str | None = None
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)
        title = QLabel("运动控制")
        title.setObjectName("PageTitle")
        root.addWidget(title)
        subtitle = QLabel("XYZ 三轴仿真 · 使能 / 回零 / 定位 / 按住点动 · 软件限位")
        subtitle.setObjectName("Muted")
        root.addWidget(subtitle)
        notice = QLabel("模拟模式：所有位置由软件生成，不连接 PLC、伺服或运动卡；停止按钮仅作用于模拟器。")
        notice.setWordWrap(True)
        notice.setObjectName("Notice")
        root.addWidget(notice)

        toolbar = Card()
        row = QHBoxLayout()
        self.connection_label = QLabel("● 模拟设备已连接")
        self.connection_label.setObjectName("Status")
        row.addWidget(self.connection_label)
        row.addStretch()
        self.connection_button = QPushButton("断开模拟设备")
        self.stop_all_button = QPushButton("停止并锁定（模拟）")
        self.stop_all_button.setObjectName("Danger")
        self.reset_button = QPushButton("解除锁定")
        for button in (self.connection_button, self.stop_all_button, self.reset_button):
            row.addWidget(button)
        toolbar.content.addLayout(row)
        root.addWidget(toolbar)

        status_row = QHBoxLayout()
        status_row.setSpacing(16)
        axes_card = Card()
        axes_title = QLabel("轴状态 / 实时位置")
        axes_title.setObjectName("SectionTitle")
        axes_card.content.addWidget(axes_title)
        self.axes_table = QTableWidget(3, 7)
        self.axes_table.setHorizontalHeaderLabels(
            ["轴", "位置 / mm", "速度 / mm/s", "状态", "使能", "回零", "软件限位 / mm"]
        )
        self.axes_table.verticalHeader().hide()
        self.axes_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.axes_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.axes_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.axes_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.axes_table.setMinimumHeight(132)
        for r in range(3):
            for c in range(7):
                self.axes_table.setItem(r, c, QTableWidgetItem())
            self.axes_table.setRowHeight(r, 30)
        axes_card.content.addWidget(self.axes_table)
        status_row.addWidget(axes_card, 3)
        root.addLayout(status_row)

        middle = QHBoxLayout()
        middle.setSpacing(16)
        command_card = Card()
        heading = QLabel("单轴操作")
        heading.setObjectName("SectionTitle")
        command_card.content.addWidget(heading)
        form = QGridLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(10)
        self.axis_combo = QComboBox()
        self.axis_combo.addItems(list(self.model.axes))
        self.enable_check = QCheckBox("使能当前轴")
        selector = QHBoxLayout()
        selector.addWidget(self.axis_combo)
        selector.addWidget(self.enable_check)
        form.addWidget(QLabel("操作轴"), 0, 0)
        form.addLayout(selector, 0, 1, 1, 3)
        self.target_spin = spin(-100, 100, 20, " mm")
        self.step_spin = spin(0.001, 50, 1, " mm")
        self.speed_spin = spin(0.001, 100, 15, " mm/s")
        self.accel_spin = spin(0.001, 1000, 100, " mm/s²")
        form.addWidget(QLabel("目标"), 1, 0)
        form.addWidget(self.target_spin, 1, 1)
        form.addWidget(QLabel("速度"), 1, 2)
        form.addWidget(self.speed_spin, 1, 3)
        form.addWidget(QLabel("步长"), 2, 0)
        form.addWidget(self.step_spin, 2, 1)
        form.addWidget(QLabel("加速度"), 2, 2)
        form.addWidget(self.accel_spin, 2, 3)
        command_card.content.addLayout(form)
        grid = QGridLayout()
        self.home_button = QPushButton("回零")
        self.move_button = QPushButton("绝对定位")
        self.move_button.setObjectName("Primary")
        self.minus_button = QPushButton("相对 −")
        self.plus_button = QPushButton("相对 +")
        self.jog_minus = QPushButton("按住点动 −")
        self.jog_plus = QPushButton("按住点动 +")
        self.stop_axis_button = QPushButton("停止当前轴")
        for button, r, c in (
            (self.home_button, 0, 0), (self.move_button, 0, 1),
            (self.minus_button, 1, 0), (self.plus_button, 1, 1),
            (self.jog_minus, 2, 0), (self.jog_plus, 2, 1),
        ):
            grid.addWidget(button, r, c)
        grid.addWidget(self.stop_axis_button, 3, 0, 1, 2)
        command_card.content.addLayout(grid)
        command_card.content.addStretch()
        middle.addWidget(command_card, 3)

        position_card = Card()
        stage_title = QLabel("平台位置 / XY")
        stage_title.setObjectName("SectionTitle")
        position_card.content.addWidget(stage_title)
        self.stage = StageView(self.model)
        position_card.content.addWidget(self.stage, 1)
        self.position_label = QLabel()
        self.position_label.setObjectName("Position")
        self.position_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        position_card.content.addWidget(self.position_label)
        self.feedback = QLabel("先使能，再回零；回零完成后可定位或按住点动。")
        self.feedback.setWordWrap(True)
        self.feedback.setObjectName("Muted")
        position_card.content.addWidget(self.feedback)
        middle.addWidget(position_card, 2)
        root.addLayout(middle, 3)

        log_card = Card()
        log_title = QLabel("运动事件")
        log_title.setObjectName("SectionTitle")
        log_card.content.addWidget(log_title)
        self.events = QPlainTextEdit()
        self.events.setReadOnly(True)
        self.events.setMaximumBlockCount(100)
        self.events.setMinimumHeight(65)
        self.events.setMaximumHeight(100)
        log_card.content.addWidget(self.events)
        log_card.content.addStretch(1)
        status_row.addWidget(log_card, 2)

        self.axis_combo.currentTextChanged.connect(self.axis_changed)
        self.axes_table.cellClicked.connect(lambda row, column: self.axis_combo.setCurrentIndex(row))
        self.enable_check.toggled.connect(self.toggle_enable)
        self.connection_button.clicked.connect(self.toggle_connection)
        self.stop_all_button.clicked.connect(self.lock_stop)
        self.reset_button.clicked.connect(self.reset_lock)
        self.home_button.clicked.connect(self.home_axis)
        self.move_button.clicked.connect(self.move_axis)
        self.minus_button.clicked.connect(lambda: self.relative_axis(-1))
        self.plus_button.clicked.connect(lambda: self.relative_axis(1))
        self.jog_minus.pressed.connect(lambda: self.start_jog(-1))
        self.jog_plus.pressed.connect(lambda: self.start_jog(1))
        self.jog_minus.released.connect(self.stop_jog)
        self.jog_plus.released.connect(self.stop_jog)
        self.stop_axis_button.clicked.connect(self.stop_axis)
        self.timer = QTimer(self)
        self.timer.setInterval(20)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.axis_changed()
        self.log("模拟器就绪；此页面不发送真实设备命令。")

    @property
    def axis_name(self) -> str:
        return self.axis_combo.currentText()

    def log(self, text: str):
        self.events.appendPlainText(f"{datetime.now():%H:%M:%S}  {text}")
        self.feedback.setText(text)

    def execute(self, action, text: str):
        try:
            action()
        except (ValueError, KeyError) as exc:
            self.log(f"操作被拒绝：{exc}")
        else:
            self.log(text)
        self.refresh()

    def axis_changed(self, *_):
        self.stop_jog()
        axis = self.model.axes[self.axis_name]
        self.target_spin.setRange(axis.lower, axis.upper)
        self.axes_table.selectRow(self.axis_combo.currentIndex())
        self.refresh()

    def toggle_enable(self, enabled: bool):
        name = self.axis_name
        self.execute(lambda: self.model.set_enabled(name, enabled),
                     f"{name} 轴{'已使能' if enabled else '已关闭使能'}。")

    def toggle_connection(self):
        self.stop_jog()
        connected = not self.model.connected
        self.model.set_connected(connected)
        self.log("模拟设备已连接，请重新使能和回零。" if connected else "模拟设备已断开，所有轴已停止。")
        self.refresh()

    def home_axis(self):
        name = self.axis_name
        self.execute(lambda: self.model.home(name, min(self.speed_spin.value(), 10)),
                     f"{name} 轴开始模拟回零（目标 0 mm）。")

    def move_axis(self):
        name, target = self.axis_name, self.target_spin.value()
        self.execute(lambda: self.model.move(name, target, self.speed_spin.value(),
                                           self.accel_spin.value()), f"{name} 轴定位至 {target:.3f} mm。")

    def relative_axis(self, direction: int):
        name, distance = self.axis_name, direction * self.step_spin.value()
        self.execute(lambda: self.model.relative(name, distance, self.speed_spin.value(),
                                                self.accel_spin.value()),
                     f"{name} 轴相对移动 {distance:+.3f} mm。")

    def start_jog(self, direction: int):
        name = self.axis_name
        try:
            self.model.jog(name, direction, self.speed_spin.value(), self.accel_spin.value())
        except ValueError as exc:
            self.log(f"点动被拒绝：{exc}")
        else:
            self.jog_axis = name
            self.log(f"{name} 轴开始{'正向' if direction > 0 else '负向'}点动，松开停止。")
        self.refresh()

    def stop_jog(self):
        if self.jog_axis is not None:
            name = self.jog_axis
            self.model.stop(name)
            self.jog_axis = None
            self.log(f"{name} 轴点动已停止。")
            self.refresh()

    def stop_axis(self):
        self.stop_jog()
        self.model.stop(self.axis_name)
        self.log(f"{self.axis_name} 轴已停止（模拟瞬停）。")
        self.refresh()

    def lock_stop(self):
        self.stop_jog()
        self.model.stop_all(lock=True)
        self.log("模拟停止已锁定；全部轴停止并关闭使能。解除后须重新使能、回零。")
        self.refresh()

    def reset_lock(self):
        self.model.reset_lock()
        self.log("锁定已解除；请重新使能和回零。")
        self.refresh()

    def leave_page(self):
        self.stop_jog()
        if any(axis.busy for axis in self.model.axes.values()):
            self.model.stop_all()
            self.log("离开运动页，已停止所有模拟运动。")
            self.refresh()

    def tick(self):
        now = time.monotonic()
        self.model.update(now - self._last_tick)
        self._last_tick = now
        for name, axis in self.model.axes.items():
            if self._last_modes[name] != "idle" and axis.mode == "idle":
                self.log(f"{name} 轴动作结束，位置 {axis.position:.3f} mm。")
            self._last_modes[name] = axis.mode
        self.refresh()

    def refresh(self):
        for r, axis in enumerate(self.model.axes.values()):
            values = (
                axis.name, f"{axis.position:.3f}", f"{axis.velocity:+.3f}", axis.state,
                "ON" if axis.enabled else "OFF", "已回零" if axis.homed else "未回零",
                f"{axis.lower:g} ～ {axis.upper:g}",
            )
            for c, value in enumerate(values):
                self.axes_table.item(r, c).setText(value)
            self.axes_table.item(r, 3).setForeground(QColor("#0f766e" if axis.enabled else "#94a3b8"))
        axis = self.model.axes[self.axis_name]
        available = self.model.connected and not self.model.locked
        self.enable_check.blockSignals(True)
        self.enable_check.setChecked(axis.enabled)
        self.enable_check.setEnabled(available)
        self.enable_check.blockSignals(False)
        ready = available and axis.enabled and not axis.busy
        self.home_button.setEnabled(ready)
        for button in (self.move_button, self.minus_button, self.plus_button):
            button.setEnabled(ready and axis.homed)
        # Keep a held jog button enabled so its release always reaches stop_jog().
        for button in (self.jog_minus, self.jog_plus):
            button.setEnabled(available and axis.enabled and axis.homed and
                              (not axis.busy or self.jog_axis == self.axis_name))
        self.stop_axis_button.setEnabled(available and axis.enabled)
        self.reset_button.setEnabled(self.model.locked)
        self.stop_all_button.setEnabled(self.model.connected and not self.model.locked)
        self.connection_button.setText("断开模拟设备" if self.model.connected else "连接模拟设备")
        self.connection_label.setText(
            "● 模拟停止锁定" if self.model.locked else
            ("● 模拟设备已连接" if self.model.connected else "○ 模拟设备已断开")
        )
        self.position_label.setText("   ".join(
            f"{name}  {a.position: .3f}" for name, a in self.model.axes.items()
        ) + "  mm")
        self.stage.update()
