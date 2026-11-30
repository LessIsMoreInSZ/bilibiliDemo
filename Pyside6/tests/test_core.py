import math
import unittest
from datetime import datetime

from app.core.models import CHANNELS, DataSimulator, MotionSimulator


class DataTests(unittest.TestCase):
    def test_samples_have_finite_channel_values_and_timezone(self):
        sample = DataSimulator().read(5)
        self.assertEqual(len(sample.values), len(CHANNELS))
        self.assertTrue(all(math.isfinite(v) for v in sample.values))
        self.assertIsNotNone(datetime.fromisoformat(sample.timestamp).utcoffset())

    def test_seeded_simulator_is_reproducible(self):
        self.assertEqual(DataSimulator(1).read(1).values, DataSimulator(1).read(1).values)

    def test_thresholds_include_boundaries(self):
        for channel in CHANNELS:
            self.assertFalse(channel.alarm(channel.low))
            self.assertFalse(channel.alarm(channel.high))
            self.assertTrue(channel.alarm(channel.high + 1))


class MotionTests(unittest.TestCase):
    def setUp(self):
        self.model = MotionSimulator()

    def ready(self, name="X"):
        self.model.set_enabled(name, True)
        self.model.home(name)
        self.model.update(0.02)
        self.assertTrue(self.model.axes[name].homed)

    def finish(self, name="X"):
        for _ in range(5000):
            self.model.update(0.02)
            if not self.model.axes[name].busy:
                return
        self.fail("Simulated axis did not settle")

    def test_motion_requires_enable_and_home(self):
        with self.assertRaises(ValueError):
            self.model.move("X", 10, 10, 100)
        self.model.set_enabled("X", True)
        with self.assertRaises(ValueError):
            self.model.move("X", 10, 10, 100)

    def test_absolute_relative_and_direction(self):
        self.ready()
        self.model.move("X", 8, 10, 100)
        self.finish()
        self.assertAlmostEqual(self.model.axes["X"].position, 8)
        self.model.relative("X", -10, 10, 100)
        self.finish()
        self.assertAlmostEqual(self.model.axes["X"].position, -2)

    def test_limits_and_invalid_parameters_are_rejected(self):
        self.ready()
        for target, speed, accel in ((101, 10, 100), (0, 0, 100), (0, 10, 0),
                                     (math.nan, 10, 100), (0, math.inf, 100)):
            with self.assertRaises(ValueError):
                self.model.move("X", target, speed, accel)

    def test_busy_axis_rejects_conflicting_command(self):
        self.ready()
        self.model.move("X", 50, 10, 100)
        with self.assertRaises(ValueError):
            self.model.home("X")

    def test_jog_stops_and_never_exceeds_limit(self):
        self.ready("Z")
        self.model.jog("Z", 1, 100, 1000)
        self.finish("Z")
        self.assertEqual(self.model.axes["Z"].position, 50)
        self.model.jog("Z", -1, 10, 100)
        self.model.update(0.1)
        self.model.stop_jogs()
        position = self.model.axes["Z"].position
        self.model.update(0.1)
        self.assertEqual(self.model.axes["Z"].position, position)

    def test_disconnect_and_lock_invalidate_enable_and_home(self):
        self.ready()
        self.model.stop_all(lock=True)
        self.assertFalse(self.model.axes["X"].enabled)
        self.assertFalse(self.model.axes["X"].homed)
        with self.assertRaises(ValueError):
            self.model.set_enabled("X", True)
        self.model.reset_lock()
        self.ready()
        self.model.set_connected(False)
        with self.assertRaises(ValueError):
            self.model.set_enabled("X", True)
        self.assertFalse(self.model.axes["X"].homed)

    def test_interrupted_homing_does_not_mark_homed(self):
        self.ready()
        self.model.move("X", 10, 10, 100)
        self.finish()
        self.model.home("X")
        self.model.update(0.02)
        self.model.stop("X")
        self.assertFalse(self.model.axes["X"].homed)


if __name__ == "__main__":
    unittest.main()
