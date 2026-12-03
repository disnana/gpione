"""Bounded, lazy, ordered event dispatcher for synchronous and asyncio handlers."""
import asyncio
import inspect
import logging
import time
from dataclasses import dataclass
from queue import Queue, Full
from threading import RLock, Thread, current_thread
from types import MappingProxyType

@dataclass(frozen=True, slots=True)
class GPIOEvent:
    name: str
    source: object
    timestamp_ns: int
    sequence: int
    data: object

class EventBus:
    def __init__(self, source, capacity=256):
        self.source = source
        self._lock = RLock()
        self._handlers = {}
        self._queue = Queue(capacity)
        self._thread = None
        self._closed = False
        self._sequence = 0
        self.dropped = 0
        self.errors = 0

    def on(self, name, handler=None, *, once=False):
        def register(fn):
            if not callable(fn):
                raise TypeError("handler must be callable")
            with self._lock:
                if self._closed:
                    raise RuntimeError("Event bus closed")
                self._handlers.setdefault(name, []).append((fn, once))
            return fn
        return register if handler is None else register(handler)

    def once(self, name, handler=None):
        return self.on(name, handler, once=True)

    def off(self, name, handler):
        with self._lock:
            self._handlers[name] = [(fn, once) for fn, once in self._handlers.get(name, []) if fn is not handler]

    def emit(self, name, **data):
        with self._lock:
            if self._closed:
                return False
            handlers = tuple(self._handlers.get(name, ()))
            if not handlers:
                return True
            self._sequence += 1
            event = GPIOEvent(name, self.source, time.monotonic_ns(), self._sequence, MappingProxyType(data))
            try:
                self._queue.put_nowait((event, handlers))
            except Full:
                self.dropped += 1
                return False
            self._handlers[name] = [(fn, once) for fn, once in handlers if not once]
            if self._thread is None:
                self._thread = Thread(target=self._dispatch, daemon=True, name="gpione-events")
                self._thread.start()
            return True

    def _dispatch(self):
        while True:
            item = self._queue.get()
            if item is None:
                return
            event, handlers = item
            for fn, _ in handlers:
                with self._lock:
                    if self._closed:
                        return
                try:
                    result = fn(event)
                    if inspect.isawaitable(result):
                        asyncio.run(self._await_result(result))
                except Exception:
                    with self._lock:
                        self.errors += 1
                    logging.getLogger(__name__).exception("GPIO event handler failed")

    @staticmethod
    async def _await_result(result):
        await result

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._handlers.clear()
            while not self._queue.empty():
                try:
                    self._queue.get_nowait()
                except Exception:
                    break
            self._queue.put_nowait(None)
            thread = self._thread
        if thread is not None and thread is not current_thread():
            thread.join(timeout=1)
