"""Report mock backend measurements; not hardware latency."""
import asyncio
import json
import statistics
import threading
import time
import tracemalloc
from gpiozero.pins.mock import MockFactory
from gpione import Button

async def main():
    factory = MockFactory()
    with Button(17, active="low", debounce=None, pin_factory=factory) as button:
        pin = factory.pin(17)
        samples = []
        tracemalloc.start()
        start = time.process_time()
        wall = time.perf_counter()
        await button.async_wait_for_press(0.5)
        idle_cpu = time.process_time() - start
        idle_wall = time.perf_counter() - wall
        before = threading.active_count()
        start = time.perf_counter()
        for _ in range(1000):
            task = asyncio.create_task(button.async_wait_for_press(1))
            await asyncio.sleep(0)
            tick = time.perf_counter_ns()
            pin.drive_low()
            assert await task
            samples.append((time.perf_counter_ns() - tick) / 1000)
            pin.drive_high()
        elapsed = time.perf_counter() - start
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        report = dict(idle_cpu_seconds=idle_cpu, idle_wall_seconds=idle_wall,
                      cycles_per_second=1000 / elapsed,
                      latency_p50_us=statistics.median(samples),
                      latency_p99_us=sorted(samples)[989],
                      peak_traced_bytes=peak,
                      thread_delta=threading.active_count()-before)
        print(json.dumps(report, indent=2))
        assert report["thread_delta"] == 0

if __name__ == "__main__":
    asyncio.run(main())
