"""Integration tests: real Linux GPIO character device, simulated electrical lines."""
import asyncio
import os
from pathlib import Path
import unittest
from gpiozero.pins.lgpio import LGPIOFactory
from gpione import GPIO

class SimFactory(LGPIOFactory):
    def _get_revision(self):
        # Only board metadata is simulated here. All GPIO I/O uses lgpio.
        return 0xa02082

@unittest.skipUnless(os.environ.get("GPIONE_SIM_CHIP"), "requires gpio-sim")
class KernelTests(unittest.IsolatedAsyncioTestCase):
    async def test_edges_and_output(self):
        factory = SimFactory(chip=int(os.environ["GPIONE_SIM_CHIP"]))
        base = Path(os.environ["GPIONE_SIM_SYSFS"])
        pull = base / "sim_gpio17" / "pull"
        value = base / "sim_gpio21" / "value"
        try:
            for active in ("low", "high"):
                with self.subTest(active=active):
                    with GPIO(pin_factory=factory) as gpio:
                        button = gpio.Button(17, active=active, debounce=None)
                        led = gpio.LED(21)
                        released = "pull-up" if active == "low" else "pull-down"
                        pressed = "pull-down" if active == "low" else "pull-up"
                        pull.write_text(released)
                        self.assertTrue(await button.async_wait_for_release(2))
                        waiter = asyncio.create_task(button.async_wait_for_press(2))
                        await asyncio.sleep(0)
                        pull.write_text(pressed)
                        self.assertTrue(await waiter)
                        with led.activated():
                            self.assertEqual(value.read_text().strip(), "1")
                        self.assertEqual(value.read_text().strip(), "0")
                        waiter = asyncio.create_task(button.async_wait_for_release(2))
                        await asyncio.sleep(0)
                        pull.write_text(released)
                        self.assertTrue(await waiter)
        finally:
            factory.close()
