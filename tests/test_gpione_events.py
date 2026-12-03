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
