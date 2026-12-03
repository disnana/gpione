# GPIOOne (GPIONe)

From Zero to One.

Experimental semantic GPIO API built on the existing gpiozero fork.
Run from the repository root with gpiozero dependencies installed.

Calibrate a normally-open button once with `python -m gpione calibrate 15`.
Use BCM numbering. Only connect GPIO inputs to supported 3.3 V logic or GND.
Calibration is interactive, not guaranteed automatic detection. Recalibrate after wiring changes.
Profiles currently use local BCM pin numbers only.

```python
from gpione import GPIO
with GPIO() as gpio:
    button = gpio.Button(15)
    led = gpio.LED(21)
    while True:
        button.wait_for_press()
        with led.activated():
            button.wait_for_release()
```

For asyncio use `from gpione.asyncio import GPIO`, `async with GPIO()` and await button waits.
No polling or per-wait thread. LED methods are immediate synchronous operations.
Context exit attempts to turn off LEDs and releases devices. This does not guarantee a safe physical output after pin release, power loss or SIGKILL.
This prototype is not a safety-certified controller.

Button and GPIO expose bounded on/once/off/emit event dispatch. See [Japanese documentation](docs/ja/README.md) for detailed examples. Install in an isolated virtual environment using pip install . (the alpha bundles upstream gpiozero modules; do not mix installations).

Roadmap: edge versus level wait APIs,
board-specific profiles, concurrent shutdown hardening, adaptive debounce,
hardware tests, event shutdown hardening and packaging validation.
Upstream BSD-3-Clause license retained.

## Event API

```python
with GPIO() as gpio:
    button = gpio.Button(15, active="high")
    @button.on("press")
    def pressed(event):
        print(event.data)
    gpio.run()
```

Handlers use lazy per-source workers and bounded queues (256 entries). emit returns false on overflow; dropped_events exposes drops. Coroutine handlers registered inside a running loop are scheduled on that loop and may overlap. Running handlers are not guaranteed to finish or cancel on close. Not yet a stable release.
