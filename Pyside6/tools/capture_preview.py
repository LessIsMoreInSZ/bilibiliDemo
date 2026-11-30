"""Generate reproducible, offscreen screenshots with actual Qt widgets."""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app.application import MainWindow, configure_app

app = QApplication([])
configure_app(app)
window = MainWindow()
window.resize(1440, 1000)
window.show()
window.dashboard.interval.setCurrentIndex(0)
window.dashboard.start_acquisition()
QTest.qWait(3200)
destination = Path(__file__).resolve().parents[1] / "docs" / "images"
destination.mkdir(parents=True, exist_ok=True)
if not window.grab().save(str(destination / "dashboard.png")):
    raise RuntimeError("Dashboard screenshot failed")
window.dashboard.stop_acquisition()
window.switch_page(1)
motion = window.motion
for name in motion.model.axes:
    motion.model.set_enabled(name, True)
    motion.model.home(name)
motion.model.update(0.02)
motion.model.move("X", 25, 30, 100)
motion.model.move("Y", -15, 30, 100)
motion.model.move("Z", 8, 20, 100)
QTest.qWait(1400)
motion.refresh()
if not window.grab().save(str(destination / "motion.png")):
    raise RuntimeError("Motion screenshot failed")
window.close()
app.processEvents()
print(destination)
