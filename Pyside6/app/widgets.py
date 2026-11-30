from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from .core.models import Channel


class Card(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.content = QVBoxLayout(self)
        self.content.setContentsMargins(20, 16, 20, 16)
        self.content.setSpacing(12)


class KpiCard(Card):
    def __init__(self, channel: Channel):
        super().__init__()
        self.channel = channel
        title = QLabel(channel.name)
        title.setObjectName("Muted")
        self.value_label = QLabel("—")
        self.value_label.setObjectName("KpiValue")
        self.value_label.setStyleSheet(f"color: {channel.color};")
        self.detail = QLabel(f"{channel.low:g}–{channel.high:g} {channel.unit} · 等待采集")
        self.detail.setObjectName("Muted")
        self.content.addWidget(title)
        self.content.addWidget(self.value_label)
        self.content.addWidget(self.detail)

    def set_value(self, value: float):
        self.value_label.setText(f"{value:.{self.channel.decimals}f} {self.channel.unit}")
        alarm = self.channel.alarm(value)
        self.detail.setText("● 超出演示阈值" if alarm else "● 在演示阈值内")
        self.detail.setStyleSheet(f"color: {'#b45309' if alarm else '#0f766e'};")

    def clear_value(self):
        self.value_label.setText("—")
        self.detail.setText(f"{self.channel.low:g}–{self.channel.high:g} {self.channel.unit} · 等待采集")
        self.detail.setStyleSheet("")


class TrendPlot(QWidget):
    """One unit per chart. Bounded, custom-painted history needs no chart package."""

    def __init__(self, channel: Channel):
        super().__init__()
        self.channel = channel
        self.points: list[tuple[float, float]] = []
        self.setMinimumHeight(205)

    def set_data(self, channel: Channel, points: list[tuple[float, float]]):
        self.channel = channel
        self.points = points[-180:]
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.rect()).adjusted(65, 16, -20, -32)
        if area.width() < 10 or area.height() < 10:
            return
        low, high = self.channel.low, self.channel.high
        values = [v for _, v in self.points]
        if values:
            low, high = min(low, min(values)), max(high, max(values))
        margin = max((high - low) * 0.15, 0.01)
        low, high = low - margin, high + margin
        for i in range(5):
            y = area.top() + area.height() * i / 4
            p.setPen(QPen(QColor("#e7edf3"), 1))
            p.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
            value = high - (high - low) * i / 4
            p.setPen(QColor("#718096"))
            p.drawText(QRectF(0, y - 10, 57, 20), Qt.AlignmentFlag.AlignRight |
                       Qt.AlignmentFlag.AlignVCenter, f"{value:.{self.channel.decimals}f}")
        if not self.points:
            p.setPen(QColor("#8795a7"))
            p.drawText(area, Qt.AlignmentFlag.AlignCenter, "点击「开始采集」查看实时趋势")
            return
        start, end = self.points[0][0], self.points[-1][0]
        span = max(end - start, 0.1)
        for i in range(5):
            x = area.left() + area.width() * i / 4
            p.setPen(QColor("#8795a7"))
            p.drawText(QRectF(x - 25, area.bottom() + 8, 50, 20),
                       Qt.AlignmentFlag.AlignCenter, f"{start + span * i / 4:.1f}s")
        coords = [
            QPointF(area.left() + (t - start) / span * area.width(),
                    area.bottom() - (v - low) / (high - low) * area.height())
            for t, v in self.points
        ]
        path = QPainterPath(coords[0])
        for point in coords[1:]:
            path.lineTo(point)
        fill = QPainterPath(path)
        fill.lineTo(coords[-1].x(), area.bottom())
        fill.lineTo(coords[0].x(), area.bottom())
        fill.closeSubpath()
        gradient = QLinearGradient(area.topLeft(), area.bottomLeft())
        top, bottom = QColor(self.channel.color), QColor(self.channel.color)
        top.setAlpha(48)
        bottom.setAlpha(3)
        gradient.setColorAt(0, top)
        gradient.setColorAt(1, bottom)
        p.fillPath(fill, gradient)
        p.setPen(QPen(QColor(self.channel.color), 2.3))
        p.drawPath(path)
        p.setBrush(QColor(self.channel.color))
        p.drawEllipse(coords[-1], 3.5, 3.5)


class StageView(QWidget):
    def __init__(self, model):
        super().__init__()
        self.model = model
        self.setMinimumSize(230, 185)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = max(30.0, min(self.width() - 60, self.height() - 42))
        area = QRectF((self.width() - side) / 2, 12, side, side)
        p.fillRect(area, QColor("#f5f9fc"))
        p.setPen(QPen(QColor("#dbe5ef"), 1))
        for i in range(5):
            ratio = i / 4
            x, y = area.left() + side * ratio, area.top() + side * ratio
            p.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
            p.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
        x_axis, y_axis = self.model.axes["X"], self.model.axes["Y"]
        x = area.left() + (x_axis.position - x_axis.lower) / (x_axis.upper - x_axis.lower) * side
        y = area.bottom() - (y_axis.position - y_axis.lower) / (y_axis.upper - y_axis.lower) * side
        p.setPen(QPen(QColor("#0d9488"), 1, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
        p.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
        p.setBrush(QColor("#0d9488"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(x, y), 6, 6)
        p.setPen(QColor("#64748b"))
        p.drawText(QRectF(0, area.bottom() + 5, self.width(), 23),
                   Qt.AlignmentFlag.AlignCenter, "XY 模拟位置 / 软件限位 ±100 mm")
