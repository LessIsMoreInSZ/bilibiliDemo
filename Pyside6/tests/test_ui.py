import csv
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app.application import MainWindow, configure_app


APP = QApplication.instance() or QApplication([])
configure_app(APP)


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.window = MainWindow()
        self.window.show()
        QTest.qWait(30)

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        APP.processEvents()

    def wait_worker(self):
        for _ in range(100):
            APP.processEvents()
            if self.window.dashboard.worker is None:
                return
            QTest.qWait(10)
        self.fail("Worker did not stop")

    def test_navigation_changes_page(self):
        self.window.nav_buttons[1].click()
        self.assertEqual(self.window.pages.currentIndex(), 1)
        self.window.nav_buttons[0].click()
        self.assertEqual(self.window.pages.currentIndex(), 0)

    def test_acquisition_stop_export_and_clear(self):
        page = self.window.dashboard
        page.interval.setCurrentIndex(0)
        page.start_button.click()
        QTest.qWait(450)
        self.assertGreaterEqual(len(page.records), 2)
        page.stop_button.click()
        self.wait_worker()
        count = len(page.records)
        QTest.qWait(150)
        self.assertEqual(len(page.records), count)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            self.assertEqual(page.export_to(path), count)
            with path.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.reader(stream))
            self.assertEqual(len(rows), count + 1)
            self.assertEqual(len(rows[0]), 6)
        page.clear_button.click()
        self.assertFalse(page.records)
        self.assertFalse(page.export_button.isEnabled())

    def test_jog_release_and_page_change_stop_motion(self):
        self.window.switch_page(1)
        page = self.window.motion
        page.enable_check.click()
        page.home_button.click()
        QTest.qWait(80)
        self.assertTrue(page.model.axes["X"].homed)
        page.jog_plus.pressed.emit()
        QTest.qWait(100)
        self.assertGreater(page.model.axes["X"].position, 0)
        page.jog_plus.released.emit()
        self.assertFalse(page.model.axes["X"].busy)
        page.target_spin.setValue(30)
        page.move_button.click()
        self.assertTrue(page.model.axes["X"].busy)
        self.window.switch_page(0)
        self.assertFalse(page.model.axes["X"].busy)

    def test_stop_lock_requires_reenable_and_home(self):
        self.window.switch_page(1)
        page = self.window.motion
        page.enable_check.click()
        page.home_button.click()
        QTest.qWait(80)
        page.stop_all_button.click()
        self.assertTrue(page.model.locked)
        self.assertFalse(page.enable_check.isEnabled())
        page.reset_button.click()
        self.assertFalse(page.model.locked)
        self.assertFalse(page.model.axes["X"].enabled)
        self.assertFalse(page.move_button.isEnabled())

    def test_closing_active_acquisition_finishes_thread(self):
        page = self.window.dashboard
        page.start_button.click()
        QTest.qWait(80)
        worker = page.worker
        self.window.close()
        self.assertFalse(worker.isRunning())


if __name__ == "__main__":
    unittest.main()
