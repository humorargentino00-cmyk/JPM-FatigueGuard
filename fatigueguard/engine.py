"""Local, deterministic heuristic fatigue indicators; not a medical assessment.

Time is monotonic seconds, EAR/MAR are ratios and positive pitch is degrees down.
No images or personally identifying data are accepted or persisted here.
"""
from collections import deque
from dataclasses import dataclass
from enum import Enum
import math
from statistics import median


class State(str, Enum):
    NORMAL = "Normal"
    PREVENTIVE = "Preventivo"
    FATIGUE = "Fatiga elevada"
    DROWSY = "Somnolencia elevada"
    UNRELIABLE = "Sin señal fiable"


@dataclass(frozen=True)
class Sample:
    timestamp: float
    ear: float
    mar: float
    pitch: float
    reliable: bool = True


@dataclass
class Config:
    sensitivity: str = "normal"
    eye_baseline: float = .28
    mouth_baseline: float = .12
    pitch_baseline: float = 0.

    def __post_init__(self):
        if self.sensitivity not in ("low", "normal", "high"):
            raise ValueError("Sensitivity must be low, normal or high")
        if not all(math.isfinite(v) for v in (self.eye_baseline, self.mouth_baseline, self.pitch_baseline)):
            raise ValueError("Baselines must be finite")
        if not .05 <= self.eye_baseline <= 1 or not 0 <= self.mouth_baseline <= 2:
            raise ValueError("Invalid calibration baselines")


@dataclass(frozen=True)
class Result:
    state: State
    blink_count: int
    yawn_count: int
    nod_count: int
    perclos: float
    closed_seconds: float
    reason: str
    # Internal one-shot event, never part of the public status/MCP payload.
    prolonged_eye_closure_event: bool = False


def valid(s):
    return (s.reliable and all(math.isfinite(x) for x in (s.timestamp, s.ear, s.mar, s.pitch))
            and 0 < s.ear <= 1 and 0 <= s.mar <= 2 and abs(s.pitch) <= 90)


class Calibration:
    """Collect eyes-open, mouth-resting and neutral-head samples, in memory."""
    def __init__(self):
        self.samples = []

    def add(self, sample):
        if valid(sample) and (not self.samples or sample.timestamp > self.samples[-1].timestamp):
            self.samples.append(sample)

    def finish(self, sensitivity="normal"):
        if len(self.samples) < 30 or self.samples[-1].timestamp - self.samples[0].timestamp < 5:
            raise ValueError("Calibration needs 30 reliable samples over at least 5 seconds")
        # A closed-eye or yawning calibration would invalidate every later threshold.
        eyes = median(s.ear for s in self.samples)
        mouth = median(s.mar for s in self.samples)
        if eyes < .12 or mouth > .55:
            raise ValueError("Repeat calibration with eyes open and mouth relaxed")
        return Config(sensitivity, eyes, mouth, median(s.pitch for s in self.samples))


class Engine:
    WINDOW = 60.
    MAX_GAP = .75
    RECOVERY = 5.

    def __init__(self, config=None):
        self.config = config or Config()
        self.reset()

    def reset(self):
        self.last = None
        self.eye_start = self.mouth_start = self.nod_start = None
        self.mouth_reported = self.nod_reported = False
        self.eye_prolonged_reported = False
        self.blinks = deque()
        self.yawns = deque()
        self.nods = deque()
        self.intervals = deque()
        self.state = State.UNRELIABLE
        self.lower_since = None

    def _break_signal(self):
        self.eye_start = self.mouth_start = self.nod_start = None
        self.mouth_reported = self.nod_reported = False
        self.eye_prolonged_reported = False
        self.last = None
        # No conclusions may survive an unobserved interval as current evidence.
        self.intervals.clear()
        self.blinks.clear()
        self.yawns.clear()
        self.nods.clear()
        self.state = State.UNRELIABLE
        self.lower_since = None

    def _result(self, perclos=0., closed=0., reason="Señal insuficiente", eye_event=False):
        return Result(self.state, len(self.blinks), len(self.yawns), len(self.nods),
                      perclos, closed, reason, eye_event)

    def update(self, sample):
        if not valid(sample):
            self._break_signal()
            return self._result()
        t = sample.timestamp
        if self.last is not None:
            dt = t - self.last.timestamp
            if dt <= 0:
                raise ValueError("Sample timestamps must strictly increase")
            if dt > self.MAX_GAP:
                self._break_signal()
        factor = {"low": .8, "normal": 1., "high": 1.2}[self.config.sensitivity]
        eye_threshold = self.config.eye_baseline * (.68 + (factor - 1) * .15)
        is_closed = sample.ear < eye_threshold
        if self.last is not None:
            self.intervals.append((self.last.timestamp, t, self.last.ear < eye_threshold))
        if is_closed:
            if self.eye_start is None:
                self.eye_start = t
        elif self.eye_start is not None:
            duration = t - self.eye_start
            if .06 <= duration <= .8:
                self.blinks.append(t)
            self.eye_start = None
            self.eye_prolonged_reported = False
        closed = 0. if self.eye_start is None else t - self.eye_start
        # One event for each observed closure crossing this same core threshold.
        # State recovery intentionally has hysteresis; event rearming does not
        # require the display state to fall after the user reopens their eyes.
        prolonged_closure = closed >= 2 / factor
        eye_event = prolonged_closure and not self.eye_prolonged_reported
        if eye_event:
            self.eye_prolonged_reported = True
        yawning = sample.mar > max(.50, self.config.mouth_baseline * 2.5) / factor
        if yawning:
            if self.mouth_start is None:
                self.mouth_start = t
            if t - self.mouth_start >= 1.5 / factor and not self.mouth_reported:
                self.yawns.append(t)
                self.mouth_reported = True
        else:
            self.mouth_start = None
            self.mouth_reported = False
        nodding = sample.pitch - self.config.pitch_baseline > 18 / factor
        if nodding:
            if self.nod_start is None:
                self.nod_start = t
            if t - self.nod_start >= .7 / factor and not self.nod_reported:
                self.nods.append(t)
                self.nod_reported = True
        else:
            self.nod_start = None
            self.nod_reported = False
        cutoff = t - self.WINDOW
        for q in (self.blinks, self.yawns, self.nods):
            while q and q[0] < cutoff:
                q.popleft()
        while self.intervals and self.intervals[0][1] <= cutoff:
            self.intervals.popleft()
        observed = sum(end - max(start, cutoff) for start, end, _ in self.intervals)
        eye_time = sum(end - max(start, cutoff) for start, end, shut in self.intervals if shut)
        perclos = eye_time / observed if observed else 0.
        # PERCLOS needs a minimum observation period; a single blink is not fatigue.
        sustained = observed >= 20
        target, reason = State.NORMAL, "Monitoreo activo"
        if prolonged_closure or (len(self.nods) >= 2 and len(self.yawns) >= 2):
            target, reason = State.DROWSY, "Cierre prolongado de ojos o señales repetidas; interrumpí y descansá"
        elif closed >= 1 / factor or len(self.yawns) >= 3 or len(self.nods) >= 2 or (sustained and perclos >= .25 / factor):
            target, reason = State.FATIGUE, "Indicadores elevados; hacé una pausa"
        elif len(self.yawns) >= 1 or len(self.nods) >= 1 or (sustained and perclos >= .12 / factor):
            target, reason = State.PREVENTIVE, "Señales iniciales; se recomienda una pausa visual"
        order = {State.UNRELIABLE: -1, State.NORMAL: 0, State.PREVENTIVE: 1, State.FATIGUE: 2, State.DROWSY: 3}
        if order[target] >= order[self.state]:
            self.state = target
            self.lower_since = None
        else:
            if self.lower_since is None:
                self.lower_since = t
            if t - self.lower_since >= self.RECOVERY:
                self.state = target
                self.lower_since = None
            else:
                reason = "Recuperación de señal; esperando estabilidad"
        self.last = sample
        return self._result(perclos, closed, reason, eye_event)
