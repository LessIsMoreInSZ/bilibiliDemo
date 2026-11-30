"""Deterministic sample generation and a non-real-time motion simulator."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Channel:
    key: str
    name: str
    unit: str
    low: float
    high: float
    color: str
    decimals: int

    def alarm(self, value: float) -> bool:
        return not self.low <= value <= self.high


CHANNELS = (
    Channel("temperature", "设备温度", "°C", 20, 30, "#0d9488", 2),
    Channel("pressure", "供气压力", "MPa", 0.55, 0.70, "#3b82f6", 3),
    Channel("speed", "主轴转速", "rpm", 1350, 1500, "#8b5cf6", 0),
    Channel("vibration", "振动幅值", "mm/s", 0, 1.9, "#f59e0b", 2),
)


@dataclass(frozen=True)
class Sample:
    timestamp: str
    elapsed: float
    values: tuple[float, ...]


class DataSimulator:
    def __init__(self, seed: int = 42):
        self.random = random.Random(seed)

    def read(self, elapsed: float) -> Sample:
        t = elapsed
        noise = self.random.uniform
        values = (
            26.0 + 2.3 * math.sin(t / 9) + noise(-0.12, 0.12),
            0.625 + 0.035 * math.sin(t / 5) + noise(-0.003, 0.003),
            1420 + 38 * math.sin(t / 4) + noise(-3, 3),
            1.3 + 0.7 * math.sin(t / 7) + noise(-0.05, 0.05),
        )
        return Sample(datetime.now().astimezone().isoformat(timespec="milliseconds"), t, values)


@dataclass
class Axis:
    name: str
    lower: float
    upper: float
    position: float = 0.0
    velocity: float = 0.0
    target: float = 0.0
    enabled: bool = False
    homed: bool = False
    state: str = "未使能"
    mode: str = "idle"
    speed: float = 10.0
    acceleration: float = 100.0

    @property
    def busy(self) -> bool:
        return self.mode != "idle"


class MotionSimulator:
    """Simulates positions only; it sends NO hardware commands.

    update() is called by a GUI timer, not a servo control loop.
    stop() halts the simulation instantly and is not a physical stop model.
    """

    def __init__(self):
        self.axes = {
            "X": Axis("X", -100.0, 100.0),
            "Y": Axis("Y", -100.0, 100.0),
            "Z": Axis("Z", -25.0, 50.0),
        }
        self.connected = True
        self.locked = False

    def _ready(self, name: str, require_home: bool = True) -> Axis:
        axis = self.axes[name]
        if not self.connected:
            raise ValueError("请先连接模拟设备。")
        if self.locked:
            raise ValueError("模拟停止已锁定，请先解除锁定。")
        if not axis.enabled:
            raise ValueError(f"{name} 轴未使能。")
        if axis.busy:
            raise ValueError(f"{name} 轴正在运动，请先停止。")
        if require_home and not axis.homed:
            raise ValueError(f"{name} 轴尚未回零。")
        return axis

    def set_enabled(self, name: str, enabled: bool):
        axis = self.axes[name]
        if enabled and (not self.connected or self.locked):
            raise ValueError("设备未连接或模拟停止锁定中。")
        self.stop(name)
        axis.enabled = enabled
        if not enabled:
            axis.homed = False
        axis.state = "就绪" if enabled else "未使能"

    def set_connected(self, connected: bool):
        self.stop_all()
        for name in self.axes:
            self.set_enabled(name, False)
        self.connected = connected

    def move(self, name: str, target: float, speed: float, acceleration: float,
             mode: str = "move"):
        if mode not in ("move", "home", "jog"):
            raise ValueError("未知运动模式。")
        axis = self._ready(name, require_home=mode != "home")
        if not all(math.isfinite(v) for v in (target, speed, acceleration)):
            raise ValueError("运动参数必须为有限数值。")
        if not axis.lower <= target <= axis.upper:
            raise ValueError(f"目标超出 {name} 轴软件限位 [{axis.lower}, {axis.upper}] mm。")
        if not 0 < speed <= 100 or not 0 < acceleration <= 1000:
            raise ValueError("速度须在 (0,100] mm/s，加速度须在 (0,1000] mm/s²。")
        axis.target = target
        axis.speed = speed
        axis.acceleration = acceleration
        if mode == "home":
            axis.homed = False
        axis.mode = mode
        axis.state = {"move": "定位中", "home": "回零中", "jog": "点动中"}[mode]

    def home(self, name: str, speed: float = 10.0):
        self.move(name, 0.0, speed, 100.0, mode="home")

    def relative(self, name: str, distance: float, speed: float, acceleration: float):
        self.move(name, self.axes[name].position + distance, speed, acceleration)

    def jog(self, name: str, direction: int, speed: float, acceleration: float):
        if direction not in (-1, 1):
            raise ValueError("点动方向必须为 -1 或 1。")
        axis = self.axes[name]
        self.move(name, axis.upper if direction > 0 else axis.lower, speed, acceleration, "jog")

    def stop(self, name: str):
        axis = self.axes[name]
        if axis.mode == "home":
            axis.homed = False
        axis.target = axis.position
        axis.velocity = 0.0
        axis.mode = "idle"
        axis.state = "就绪" if axis.enabled else "未使能"

    def stop_jogs(self):
        for name, axis in self.axes.items():
            if axis.mode == "jog":
                self.stop(name)

    def stop_all(self, lock: bool = False):
        for name in self.axes:
            self.stop(name)
        if lock:
            self.locked = True
            for name in self.axes:
                self.set_enabled(name, False)

    def reset_lock(self):
        self.locked = False

    def update(self, dt: float):
        dt = max(0.0, min(dt, 0.1))
        for axis in self.axes.values():
            if not axis.busy or dt == 0:
                continue
            distance = axis.target - axis.position
            if abs(distance) < 1e-6:
                was_home = axis.mode == "home"
                axis.position = axis.target
                self.stop(axis.name)
                if was_home:
                    axis.homed = True
                continue
            desired = min(axis.speed, math.sqrt(2 * axis.acceleration * abs(distance)))
            magnitude = min(desired, abs(axis.velocity) + axis.acceleration * dt)
            axis.velocity = math.copysign(magnitude, distance)
            step = math.copysign(min(abs(distance), magnitude * dt), distance)
            axis.position = max(axis.lower, min(axis.upper, axis.position + step))
