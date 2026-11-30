"""Background sample acquisition; GUI widgets are never touched here."""
from __future__ import annotations

import csv
import threading
import time
from collections.abc import Iterable
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from .core.models import CHANNELS, DataSimulator, Sample


class AcquisitionWorker(QThread):
    sample_ready = Signal(object)
    failed = Signal(str)

    def __init__(self, interval_ms: int, offset: float = 0.0, parent=None):
        super().__init__(parent)
        self.interval = interval_ms / 1000.0
        self.offset = offset
        self._stop_event = threading.Event()

    def stop(self):
        self._stop_event.set()

    def run(self):
        simulator = DataSimulator()
        started = time.monotonic()
        deadline = started
        try:
            while not self._stop_event.is_set():
                now = time.monotonic()
                self.sample_ready.emit(simulator.read(self.offset + now - started))
                deadline += self.interval
                delay = max(0.0, deadline - time.monotonic())
                if delay == 0:
                    deadline = time.monotonic()
                if self._stop_event.wait(delay):
                    break
        except Exception as exc:
            self.failed.emit(str(exc))


def export_csv(path: str | Path, samples: Iterable[Sample]) -> int:
    """UTF-8 BOM permits common spreadsheet tools to display Chinese correctly."""
    count = 0
    with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["时间", "采集累计时间_s"] + [f"{c.name}_{c.unit}" for c in CHANNELS])
        for sample in samples:
            writer.writerow([sample.timestamp, f"{sample.elapsed:.3f}", *sample.values])
            count += 1
    return count
