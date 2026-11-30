from __future__ import annotations

from collections import deque
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QMessageBox,
    QPlainTextEdit, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .core.models import CHANNELS, Sample
from .services import AcquisitionWorker, export_csv
from .widgets import Card, KpiCard, TrendPlot


class DashboardPage(QWidget):
    def __init__(self):
        super().__init__()
        self.records: deque[Sample] = deque(maxlen=20_000)
        self.history: deque[Sample] = deque(maxlen=180)
        self.worker: AcquisitionWorker | None = None
        self.running = False
        self.total_count = 0
        self.last_alarm: tuple[bool, ...] | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)
        title = QLabel("数据采集与看板")
        title.setObjectName("PageTitle")
        root.addWidget(title)
        subtitle = QLabel("4 路模拟信号 · 后台采集 · 实时趋势 · CSV 数据导出")
        subtitle.setObjectName("Muted")
        root.addWidget(subtitle)

        toolbar = Card()
        row = QHBoxLayout()
        self.state_label = QLabel("● 采集已停止")
        self.state_label.setObjectName("Status")
        row.addWidget(self.state_label)
        row.addStretch()
        row.addWidget(QLabel("采样间隔"))
        self.interval = QComboBox()
        for interval in (100, 250, 500, 1000):
            self.interval.addItem(f"{interval} ms", interval)
        self.interval.setCurrentIndex(1)
        row.addWidget(self.interval)
        self.start_button = QPushButton("开始采集")
        self.start_button.setObjectName("Primary")
        self.stop_button = QPushButton("停止采集")
        self.clear_button = QPushButton("清空数据")
        self.export_button = QPushButton("导出 CSV")
        for button in (self.start_button, self.stop_button, self.clear_button, self.export_button):
            row.addWidget(button)
        toolbar.content.addLayout(row)
        root.addWidget(toolbar)

        kpis = QHBoxLayout()
        kpis.setSpacing(14)
        self.kpis = [KpiCard(channel) for channel in CHANNELS]
        for card in self.kpis:
            kpis.addWidget(card, 1)
        root.addLayout(kpis)

        plot_card = Card()
        plot_header = QHBoxLayout()
        plot_title = QLabel("实时趋势")
        plot_title.setObjectName("SectionTitle")
        plot_header.addWidget(plot_title)
        plot_header.addStretch()
        self.channel_combo = QComboBox()
        self.channel_combo.setMinimumWidth(170)
        for channel in CHANNELS:
            self.channel_combo.addItem(f"{channel.name} / {channel.unit}")
        plot_header.addWidget(self.channel_combo)
        plot_card.content.addLayout(plot_header)
        self.plot = TrendPlot(CHANNELS[0])
        plot_card.content.addWidget(self.plot, 1)
        self.summary = QLabel("累计 0 帧 · 缓存 0 / 20000 帧 · 趋势保留最近 180 点")
        self.summary.setObjectName("Muted")
        plot_card.content.addWidget(self.summary)
        root.addWidget(plot_card, 3)

        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        channels_card = Card()
        channels_title = QLabel("通道状态")
        channels_title.setObjectName("SectionTitle")
        channels_card.content.addWidget(channels_title)
        self.table = QTableWidget(4, 5)
        self.table.setHorizontalHeaderLabels(["通道", "当前值", "单位", "演示阈值", "状态"])
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setMinimumHeight(158)
        for r, channel in enumerate(CHANNELS):
            for c, value in enumerate((channel.name, "—", channel.unit,
                                       f"{channel.low:g}–{channel.high:g}", "等待")):
                self.table.setItem(r, c, QTableWidgetItem(value))
            self.table.setRowHeight(r, 29)
        channels_card.content.addWidget(self.table)
        bottom.addWidget(channels_card, 3)
        events_card = Card()
        events_title = QLabel("采集事件")
        events_title.setObjectName("SectionTitle")
        events_card.content.addWidget(events_title)
        self.events = QPlainTextEdit()
        self.events.setReadOnly(True)
        self.events.setMaximumBlockCount(100)
        self.events.setMinimumHeight(150)
        events_card.content.addWidget(self.events)
        bottom.addWidget(events_card, 2)
        root.addLayout(bottom, 2)
        self.start_button.clicked.connect(self.start_acquisition)
        self.stop_button.clicked.connect(self.stop_acquisition)
        self.clear_button.clicked.connect(self.clear_data)
        self.export_button.clicked.connect(self.choose_export)
        self.channel_combo.currentIndexChanged.connect(self.refresh_plot)
        self.log("模拟采集器就绪；点击开始采集。")
        self.sync_buttons()

    def log(self, text: str):
        self.events.appendPlainText(f"{datetime.now():%H:%M:%S}  {text}")

    def sync_buttons(self):
        self.start_button.setEnabled(self.worker is None)
        self.stop_button.setEnabled(self.running)
        self.interval.setEnabled(self.worker is None)
        self.clear_button.setEnabled(self.worker is None)
        self.export_button.setEnabled(bool(self.records))

    @Slot()
    def start_acquisition(self):
        if self.worker is not None:
            return
        interval = self.interval.currentData()
        offset = self.records[-1].elapsed + interval / 1000 if self.records else 0.0
        worker = AcquisitionWorker(interval, offset, self)
        worker.sample_ready.connect(self.consume_sample)
        worker.failed.connect(self.on_error)
        worker.finished.connect(self.worker_finished)
        worker.finished.connect(worker.deleteLater)
        self.worker = worker
        self.running = True
        self.state_label.setText("● 正在采集")
        self.state_label.setStyleSheet("color: #0f766e;")
        self.log(f"开始采集，间隔 {interval} ms。")
        self.sync_buttons()
        worker.start()

    @Slot()
    def stop_acquisition(self):
        if self.worker is None:
            return
        self.running = False
        self.worker.stop()
        self.state_label.setText("● 正在停止…")
        self.sync_buttons()

    @Slot()
    def worker_finished(self):
        self.running = False
        self.worker = None
        self.state_label.setText("● 采集已停止")
        self.state_label.setStyleSheet("")
        self.log("采集线程已退出，数据保留。")
        self.sync_buttons()

    @Slot(str)
    def on_error(self, message: str):
        self.log(f"采集错误：{message}")
        self.stop_acquisition()

    @Slot(object)
    def consume_sample(self, sample: Sample):
        if not self.running:
            return
        self.records.append(sample)
        self.history.append(sample)
        self.total_count += 1
        alarms = tuple(channel.alarm(value) for channel, value in zip(CHANNELS, sample.values))
        for row, (channel, value, alarm) in enumerate(zip(CHANNELS, sample.values, alarms)):
            self.kpis[row].set_value(value)
            self.table.item(row, 1).setText(f"{value:.{channel.decimals}f}")
            self.table.item(row, 4).setText("超阈值" if alarm else "正常")
            self.table.item(row, 4).setForeground(QColor("#b45309" if alarm else "#0f766e"))
            previous = self.last_alarm[row] if self.last_alarm is not None else False
            if alarm != previous:
                self.log(f"{channel.name}：{'超出阈值' if alarm else '恢复正常'}。")
        self.last_alarm = alarms
        self.summary.setText(
            f"累计 {self.total_count} 帧 · 缓存 {len(self.records)} / 20000 帧 · "
            f"采集时间 {sample.elapsed:.1f} s · 趋势最近 180 点"
        )
        self.export_button.setEnabled(True)
        self.refresh_plot()

    @Slot()
    def refresh_plot(self, *_):
        index = self.channel_combo.currentIndex()
        self.plot.set_data(CHANNELS[index], [(s.elapsed, s.values[index]) for s in self.history])

    @Slot()
    def clear_data(self):
        if self.worker is not None:
            return
        self.records.clear()
        self.history.clear()
        self.total_count = 0
        self.last_alarm = None
        for row, kpi in enumerate(self.kpis):
            kpi.clear_value()
            self.table.item(row, 1).setText("—")
            self.table.item(row, 4).setText("等待")
            self.table.item(row, 4).setForeground(QColor("#64748b"))
        self.summary.setText("累计 0 帧 · 缓存 0 / 20000 帧 · 趋势保留最近 180 点")
        self.refresh_plot()
        self.sync_buttons()
        self.log("已清空内存缓存与趋势。")

    def export_to(self, path: str | Path) -> int:
        snapshot = tuple(self.records)
        count = export_csv(path, snapshot)
        self.log(f"已导出 {count} 帧：{Path(path).name}")
        return count

    @Slot()
    def choose_export(self):
        filename = f"acquisition_{datetime.now():%Y%m%d_%H%M%S}.csv"
        path, _ = QFileDialog.getSaveFileName(self, "导出采集数据", filename, "CSV 文件 (*.csv)")
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            count = self.export_to(path)
        except OSError as exc:
            self.log(f"导出失败：{exc}")
            QMessageBox.warning(self, "导出失败", str(exc))
        else:
            QMessageBox.information(self, "导出完成", f"已导出 {count} 帧。\n{path}")

    def shutdown(self) -> bool:
        self.running = False
        if self.worker is not None:
            self.worker.stop()
            return self.worker.wait(2000)
        return True
