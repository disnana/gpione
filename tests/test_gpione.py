import asyncio
import threading
import unittest
import unittest.mock
from gpiozero.pins.mock import MockFactory
from gpione import GPIO, Button, LED

class GPIOOneTests(unittest.TestCase):
    def setUp(self):
        self.factory = MockFactory()

    def test_polarities(self):
        for active in ("high", "low"):
            with self.subTest(active=active):
                with Button(17, active=active, debounce=None, pin_factory=self.factory) as button:
                    pin = self.factory.pin(17)
                    press = pin.drive_high if active == "high" else pin.drive_low
                    release = pin.drive_low if active == "high" else pin.drive_high
                    release()
                    self.assertFalse(button.is_pressed)
                    self.assertFalse(button.wait_for_press(0))
                    press()
                    self.assertTrue(button.wait_for_press(0))
                    release()
                    self.assertTrue(button.wait_for_release(0))

    def test_cleanup(self):
        with self.assertRaisesRegex(ValueError, "test"):
            with GPIO(pin_factory=self.factory) as gpio:
                led = gpio.LED(21)
                with led.activated():
                    self.assertEqual(led.value, 1)
                    raise ValueError("test")
        with LED(21, pin_factory=self.factory) as led:
            self.assertEqual(led.value, 0)

    def test_sync_wait(self):
        with Button(17, active="low", debounce=None, pin_factory=self.factory) as button:
            timer = threading.Timer(0.02, self.factory.pin(17).drive_low)
            timer.start()
            try:
                self.assertTrue(button.wait_for_press(1))
            finally:
                timer.join()

class AsyncTests(unittest.IsolatedAsyncioTestCase):
    async def test_wait_cancel_close(self):
        factory = MockFactory()
        with Button(17, active="low", debounce=None, pin_factory=factory) as button:
            pin = factory.pin(17)
            before = threading.active_count()
            tasks = [asyncio.create_task(button.async_wait_for_press(1)) for _ in range(64)]
            await asyncio.sleep(0)
            self.assertEqual(threading.active_count(), before)
            pin.drive_low()
            self.assertTrue(all(await asyncio.gather(*tasks)))
            pin.drive_high()
            self.assertFalse(await button.async_wait_for_press(0.01))
            task = asyncio.create_task(button.async_wait_for_press())
            await asyncio.sleep(0)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            task = asyncio.create_task(button.async_wait_for_press())
            await asyncio.sleep(0)
            button.close()
            with self.assertRaises(RuntimeError):
                await task


class CalibrationErrorTests(unittest.TestCase):
    def test_missing_profile_explains_options(self):
        import os, tempfile
        from gpione import Button, CalibrationRequired
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("XDG_CONFIG_HOME")
            os.environ["XDG_CONFIG_HOME"] = tmp
            try:
                with self.assertRaises(CalibrationRequired) as cm:
                    Button(15)
            finally:
                if old is None:
                    del os.environ["XDG_CONFIG_HOME"]
                else:
                    os.environ["XDG_CONFIG_HOME"] = old
        self.assertIn('active="low"', str(cm.exception))

    def test_pin_in_use_is_reported_clearly(self):
        from gpiozero import Button as Raw
        from gpiozero.pins.mock import MockFactory
        from gpione import calibrate, CalibrationRequired
        factory = MockFactory()
        with Raw(15, pin_factory=factory):
            with unittest.mock.patch("builtins.input", return_value=""):
                with self.assertRaises(CalibrationRequired) as cm:
                    calibrate(15, pin_factory=factory)
        self.assertIn("already in use", str(cm.exception))

    def test_no_terminal_is_reported_clearly(self):
        from gpiozero.pins.mock import MockFactory
        from gpione import calibrate, CalibrationRequired
        with unittest.mock.patch("builtins.input", side_effect=EOFError):
            with self.assertRaises(CalibrationRequired) as cm:
                calibrate(15, pin_factory=MockFactory())
        self.assertIn("No interactive terminal", str(cm.exception))
