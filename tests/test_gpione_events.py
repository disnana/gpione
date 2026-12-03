import asyncio
import time
import threading
import unittest
from gpione.events import EventBus

class EventTests(unittest.TestCase):
    def test_order_and_once(self):
        bus = EventBus(self)
        done = threading.Event()
        values = []
        try:
            @bus.once("test")
            def once(event):
                values.append("once")
            @bus.on("test")
            def handler(event):
                values.append(event.data["value"])
                if event.data["value"] == 2:
                    done.set()
            bus.emit("test", value=1)
            bus.emit("test", value=2)
            self.assertTrue(done.wait(2))
            self.assertEqual(values, ["once", 1, 2])
        finally:
            bus.close()


class EventBusBehaviourTests(unittest.TestCase):
    def test_no_handler_means_no_thread_and_no_event(self):
        bus = EventBus(self)
        try:
            self.assertTrue(bus.emit("nothing", value=1))
            self.assertIsNone(bus._thread)
        finally:
            bus.close()

    def test_off_removes_handler(self):
        bus = EventBus(self)
        calls = []
        done = threading.Event()
        def a(event):
            calls.append("a")
        def b(event):
            calls.append("b")
            done.set()
        try:
            bus.on("e", a)
            bus.on("e", b)
            bus.off("e", a)
            bus.emit("e")
            self.assertTrue(done.wait(2))
            self.assertEqual(calls, ["b"])
        finally:
            bus.close()

    def test_handler_error_does_not_stop_dispatch(self):
        bus = EventBus(self)
        done = threading.Event()
        def bad(event):
            raise ValueError("boom")
        try:
            bus.on("e", bad)
            bus.on("e", lambda event: done.set())
            with self.assertLogs("gpione.events", "ERROR"):
                bus.emit("e")
                self.assertTrue(done.wait(2))
                for _ in range(100):
                    if bus.errors:
                        break
                    time.sleep(0.01)
            self.assertEqual(bus.errors, 1)
        finally:
            bus.close()

    def test_overload_counts_dropped_events(self):
        bus = EventBus(self, capacity=1, overflow="drop_new")
        release = threading.Event()
        started = threading.Event()
        def slow(event):
            started.set()
            release.wait(2)
        try:
            bus.on("e", slow)
            bus.emit("e")
            self.assertTrue(started.wait(2))
            self.assertTrue(bus.emit("e"))   # fills the queue
            self.assertFalse(bus.emit("e"))  # dropped
            self.assertEqual(bus.dropped, 1)
        finally:
            release.set()
            bus.close()

    def test_async_handler_runs_on_registering_loop(self):
        bus = EventBus(self)
        async def main():
            loop = asyncio.get_running_loop()
            seen = loop.create_future()
            async def handler(event):
                seen.set_result(asyncio.get_running_loop() is loop)
            bus.on("e", handler)
            bus.emit("e")
            return await asyncio.wait_for(seen, 2)
        try:
            self.assertTrue(asyncio.run(main()))
        finally:
            bus.close()

    def test_async_session_run_returns_on_close(self):
        from gpione.asyncio import GPIO
        async def main():
            gpio = GPIO()
            asyncio.get_running_loop().call_later(0.05, gpio.close)
            return await asyncio.wait_for(gpio.run(), 2)
        self.assertTrue(asyncio.run(main()))


class AwaitableResultTests(unittest.TestCase):
    def test_sync_handler_returning_awaitable_reuses_one_loop(self):
        bus = EventBus(self)
        loops = []
        done = threading.Event()
        async def work():
            loops.append(asyncio.get_running_loop())
            if len(loops) == 2:
                done.set()
        try:
            bus.on("e", lambda event: work())
            bus.emit("e")
            bus.emit("e")
            self.assertTrue(done.wait(2))
            self.assertIs(loops[0], loops[1])
        finally:
            bus.close()


class OverflowPolicyTests(unittest.TestCase):
    def test_drop_oldest_keeps_newest_event(self):
        bus = EventBus(self, capacity=1)
        release = threading.Event()
        started = threading.Event()
        seen = []
        done = threading.Event()
        def handler(event):
            seen.append(event.data["n"])
            if event.data["n"] == 0:
                started.set()
                release.wait(2)
            if event.data["n"] == 2:
                done.set()
        try:
            bus.on("e", handler)
            bus.emit("e", n=0)
            self.assertTrue(started.wait(2))
            bus.emit("e", n=1)
            with self.assertLogs("gpione.events", "WARNING"):
                self.assertTrue(bus.emit("e", n=2))  # evicts n=1
            release.set()
            self.assertTrue(done.wait(2))
            self.assertEqual(seen, [0, 2])
            self.assertEqual(bus.dropped, 1)
        finally:
            release.set()
            bus.close()

    def test_invalid_policy(self):
        with self.assertRaises(ValueError):
            EventBus(self, overflow="nope")

    def test_async_task_limit(self):
        bus = EventBus(self, max_async_tasks=1)
        async def main():
            gate = asyncio.Event()
            ran = []
            async def handler(event):
                ran.append(event.data["n"])
                await gate.wait()
            bus.on("e", handler)
            bus.emit("e", n=1)
            bus.emit("e", n=2)
            for _ in range(100):
                await asyncio.sleep(0.01)
                if bus.dropped:
                    break
            gate.set()
            await asyncio.sleep(0.05)
            return ran
        try:
            self.assertEqual(asyncio.run(main()), [1])
            self.assertEqual(bus.dropped, 1)
        finally:
            bus.close()
