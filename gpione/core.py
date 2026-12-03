import asyncio
import json
import os
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from threading import Condition, Event, RLock
from gpiozero import Button as RawButton, LED as RawLED, GPIOPinInUse
from .events import EventBus

class _EventSource:
    def on(self, name, handler=None):
        return self._bus.on(name, handler)
    def once(self, name, handler=None):
        return self._bus.once(name, handler)
    def off(self, name, handler):
        self._bus.off(name, handler)
    def emit(self, name, **data):
        return self._bus.emit(name, **data)
    @property
    def dropped_events(self):
        return self._bus.dropped

class CalibrationRequired(RuntimeError):
    pass

def _profile(pin):
    root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return root / "gpione" / ("gpio-" + str(int(pin)) + ".json")

_HINT = ("Press the button during calibration (python -m gpione calibrate {pin}), "
         "or pass active=\"low\" (wired to GND) / active=\"high\" (wired to 3.3V) explicitly.")

def calibrate(pin, *, pin_factory=None):
    """Interactive calibration for a normally-open button wired to GND or 3.3V.

    Needs one human press. If the pin is already in use or no terminal is
    available, raise CalibrationRequired asking for a press or an explicit
    ``active`` instead of failing with a low-level error.
    """
    try:
        return _calibrate(pin, pin_factory)
    except GPIOPinInUse as exc:
        raise CalibrationRequired("GPIO%s is already in use, so it cannot be probed. %s"
                                  % (pin, _HINT.format(pin=pin))) from exc
    except EOFError as exc:
        raise CalibrationRequired("No interactive terminal for calibration. "
                                  + _HINT.format(pin=pin)) from exc

def _calibrate(pin, pin_factory):
    input("Press and HOLD the button, then press Enter: ")
    readings = []
    for pull in (True, False):
        with RawButton(pin, pull_up=pull, pin_factory=pin_factory) as probe:
            readings.append(bool(probe.pin.state))
    if readings[0] != readings[1]:
        raise CalibrationRequired("Ambiguous held state")
    active = "high" if readings[0] else "low"
    with RawButton(pin, pull_up=active == "low", pin_factory=pin_factory) as probe:
        if not probe.is_pressed:
            raise CalibrationRequired("Button must remain held")
        input("Release the button, then press Enter: ")
        if probe.is_pressed:
            raise CalibrationRequired("Release was not detected")
        input("Press again, then press Enter: ")
        if not probe.is_pressed:
            raise CalibrationRequired("Press was not detected")
        input("Release again, then press Enter: ")
        if probe.is_pressed:
            raise CalibrationRequired("Release was not detected")
    if pin_factory is not None:
        return active
    path = _profile(pin)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"active": active}))
    tmp.replace(path)
    return active

class Button(_EventSource):
    def __init__(self, pin, *, active="auto", debounce=0.02, pin_factory=None):
        if active == "auto":
            if pin_factory is not None:
                raise CalibrationRequired("Specify active for custom pin factories")
            try:
                active = json.loads(_profile(pin).read_text())["active"]
            except (OSError, ValueError, KeyError) as exc:
                raise CalibrationRequired("No calibration for GPIO%s. %s" % (pin, _HINT.format(pin=pin))) from exc
        if active not in ("high", "low"):
            raise ValueError("active must be high, low or auto")
        self.pin = pin
        self._bus = EventBus(self)
        self._condition = Condition()
        self._closed = False
        self._waiters = []
        self._raw = RawButton(pin, pull_up=active == "low", bounce_time=debounce, pin_factory=pin_factory)
        self._state = bool(self._raw.is_pressed)
        self._raw.when_pressed = self._update
        self._raw.when_released = self._update
        self._update()

    @property
    def is_pressed(self):
        with self._condition:
            if self._closed:
                raise RuntimeError("Button closed")
            return self._state

    @property
    def value(self):
        return int(self.is_pressed)

    def _update(self):
        with self._condition:
            if self._closed:
                return
            state = bool(self._raw.is_pressed)
            if state == self._state:
                return
            self._state = state
            self._condition.notify_all()
            for target, loop, future in tuple(self._waiters):
                if target == self._state:
                    self._waiters.remove((target, loop, future))
                    if not loop.is_closed():
                        loop.call_soon_threadsafe(self._finish, future, True)
            self.emit("press" if state else "release", value=int(state))
            self.emit("change", value=int(state))

    @staticmethod
    def _finish(future, result):
        if not future.done():
            future.set_result(result)

    def _wait(self, target, timeout):
        with self._condition:
            ok = self._condition.wait_for(lambda: self._closed or self._state == target, timeout)
            if self._closed:
                raise RuntimeError("Button closed")
            return ok

    def wait_for_press(self, timeout=None):
        return self._wait(True, timeout)

    def wait_for_release(self, timeout=None):
        return self._wait(False, timeout)

    async def _async_wait(self, target, timeout):
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        item = (target, loop, future)
        with self._condition:
            if self._closed:
                raise RuntimeError("Button closed")
            if self._state == target:
                return True
            self._waiters.append(item)
        try:
            result = await asyncio.wait_for(future, timeout)
            if result is None:
                raise RuntimeError("Button closed")
            return result
        except asyncio.TimeoutError:
            return False
        finally:
            with self._condition:
                if item in self._waiters:
                    self._waiters.remove(item)

    async def async_wait_for_press(self, timeout=None):
        return await self._async_wait(True, timeout)

    async def async_wait_for_release(self, timeout=None):
        return await self._async_wait(False, timeout)

    def close(self):
        with self._condition:
            if self._closed:
                return
            self._closed = True
            self._condition.notify_all()
            for _, loop, future in self._waiters:
                if not loop.is_closed():
                    loop.call_soon_threadsafe(self._finish, future, None)
            self._waiters.clear()
        try:
            self._bus.close()
        finally:
            self._raw.close()

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

class _Activation:
    def __init__(self, led):
        self.led = led
    def __enter__(self):
        self.led.on()
        return self.led
    def __exit__(self, *exc):
        self.led.off()
    async def __aenter__(self):
        return self.__enter__()
    async def __aexit__(self, *exc):
        self.__exit__(*exc)

class LED:
    def __init__(self, pin, *, active_high=True, pin_factory=None):
        self._raw = RawLED(pin, active_high=active_high, initial_value=False, pin_factory=pin_factory)
        self._lock = RLock()
    def on(self):
        with self._lock:
            self._raw.on()
    def off(self):
        with self._lock:
            if not self._raw.closed:
                self._raw.off()
    @property
    def value(self):
        return self._raw.value
    def activated(self):
        return _Activation(self)
    def close(self):
        with self._lock:
            if not self._raw.closed:
                try:
                    self.off()
                finally:
                    self._raw.close()
    def __del__(self):
        try:
            self.close()
        except Exception:
            pass
    def __enter__(self):
        return self
    def __exit__(self, *exc):
        self.close()

class GPIO(_EventSource):
    def __init__(self, *, pin_factory=None):
        self._bus = EventBus(self)
        self._stack = ExitStack()
        self._pin_factory = pin_factory
        self._active = False
        self._closed = Event()
        self._close_waiters = []
        self._waiters_lock = RLock()
    def __enter__(self):
        if self._active or self._closed.is_set():
            raise RuntimeError("Session cannot be reused")
        self._active = True
        return self
    def _register(self, cls, pin, **kwargs):
        if not self._active:
            raise RuntimeError("Use GPIO within a context")
        return self._stack.enter_context(cls(pin, pin_factory=self._pin_factory, **kwargs))
    def Button(self, pin, **kwargs):
        return self._register(Button, pin, **kwargs)
    def LED(self, pin, **kwargs):
        return self._register(LED, pin, **kwargs)
    def close(self):
        self._active = False
        try:
            self._bus.close()
            self._stack.close()
        finally:
            self._closed.set()
            with self._waiters_lock:
                waiters, self._close_waiters = self._close_waiters, []
            for loop, future in waiters:
                if not loop.is_closed():
                    loop.call_soon_threadsafe(Button._finish, future, True)
    def run(self, timeout=None):
        return self._closed.wait(timeout)
    def __del__(self):
        try:
            self.close()
        except Exception:
            pass
    def __exit__(self, *exc):
        self.close()
    async def __aenter__(self):
        return self.__enter__()
    async def __aexit__(self, *exc):
        self.close()
