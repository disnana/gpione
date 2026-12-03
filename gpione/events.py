"""Bounded, lazy, ordered event dispatcher for synchronous and asyncio handlers."""
import asyncio
import inspect
import logging
import time
from dataclasses import dataclass
from queue import Queue, Full, Empty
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
    def __init__(self, source, capacity=256, *, overflow="drop_oldest", max_async_tasks=64):
        if overflow not in ("drop_oldest", "drop_new"):
            raise ValueError("overflow must be 'drop_oldest' or 'drop_new'")
        self.source = source
        self._overflow = overflow
        self._max_async_tasks = max_async_tasks
        self._async_tasks = 0
        self._warned = False
        self._lock = RLock()
        self._handlers = {}
        self._queue = Queue(capacity)
        self._thread = None
        self._closed = False
        self._sequence = 0
        self.dropped = 0
        self.errors = 0
        self._loop = None

    def on(self, name, handler=None, *, once=False):
        def register(fn):
            if not callable(fn):
                raise TypeError("handler must be callable")
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None
            with self._lock:
                if self._closed:
                    raise RuntimeError("Event bus closed")
                self._handlers.setdefault(name, []).append((fn, once, loop))
            return fn
        return register if handler is None else register(handler)

    def once(self, name, handler=None):
        return self.on(name, handler, once=True)

    def off(self, name, handler):
        with self._lock:
            self._handlers[name] = [(fn, once, loop) for fn, once, loop in self._handlers.get(name, []) if fn is not handler]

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
                if not self._warned:
                    self._warned = True
                    logging.getLogger(__name__).warning(
                        "GPIO event queue full; dropping events (policy: %s). "
                        "A handler is too slow.", self._overflow)
                if self._overflow == "drop_new":
                    return False
                # drop_oldest: keep the newest state so handlers converge on it
                try:
                    self._queue.get_nowait()
                    self._queue.put_nowait((event, handlers))
                except (Empty, Full):
                    return False
            self._handlers[name] = [(fn, once, loop) for fn, once, loop in handlers if not once]
            if self._thread is None:
                self._thread = Thread(target=self._dispatch, daemon=True, name="gpione-events")
                self._thread.start()
            return True

    def _dispatch(self):
        worker_loop = None  # created lazily, reused for awaitable results
        try:
            worker_loop = self._dispatch_loop(worker_loop)
        finally:
            if worker_loop is not None:
                worker_loop.close()

    def _dispatch_loop(self, worker_loop):
        while True:
            item = self._queue.get()
            if item is None:
                return worker_loop
            event, handlers = item
            for fn, _, loop in handlers:
                with self._lock:
                    if self._closed:
                        return worker_loop
                try:
                    if loop is not None and inspect.iscoroutinefunction(fn):
                        if not loop.is_closed():
                            loop.call_soon_threadsafe(self._schedule, loop, fn, event)
                    else:
                        result = fn(event)
                        if inspect.isawaitable(result):
                            if worker_loop is None:
                                worker_loop = asyncio.new_event_loop()
                            worker_loop.run_until_complete(self._await_result(result))
                except Exception:
                    with self._lock:
                        self.errors += 1
                    logging.getLogger(__name__).exception("GPIO event handler failed")

    def _schedule(self, loop, fn, event):
        with self._lock:
            if self._closed:
                return
        if self._async_tasks >= self._max_async_tasks:
            self.dropped += 1
            return
        self._async_tasks += 1
        task = loop.create_task(fn(event))
        task.add_done_callback(self._task_done)

    def _task_done(self, task):
        with self._lock:
            self._async_tasks -= 1
        if not task.cancelled() and task.exception() is not None:
            with self._lock:
                self.errors += 1
            logging.getLogger(__name__).error('Async GPIO handler failed: %s', task.exception())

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
