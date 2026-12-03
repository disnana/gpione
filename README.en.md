# GPIOOne (GPIONe)

**From Zero to One.**

A simple, safe, event-driven GPIO library for Python, built on [gpiozero](https://gpiozero.readthedocs.io/). Alpha (0.1.0a1): not yet validated on hardware, and not a safety-certified controller. Documentation is primarily in Japanese: <https://disnana.github.io/gpione/>. See also [README.md](README.md) (Japanese).

## Install

Python 3.10+. Not on PyPI yet. Depends on `gpiozero>=2.0`.

```bash
pip install git+https://github.com/disnana/gpione.git@feat/gpione-core
```

## Usage

Calibrate a normally-open button once (BCM numbering): `gpione calibrate 15`. Or skip calibration with `active="low"` (wired to GND) / `active="high"` (wired to 3.3 V).

```python
from gpione import GPIO

with GPIO() as gpio:
    button = gpio.Button(15)
    led = gpio.LED(21)

    @button.on("press")
    def pressed(event):
        led.on()

    @button.on("release")
    def released(event):
        led.off()

    gpio.run()
```

```python
with GPIO() as gpio:
    button = gpio.Button(15)
    led = gpio.LED(21)
    while True:
        button.wait_for_press()
        with led.activated():
            button.wait_for_release()
```

For asyncio use `from gpione.asyncio import GPIO`, `async with GPIO()`, and await the button waits (async handlers are supported).

## Design notes

- No polling and no per-wait thread. Handlers use one lazily started worker; with no handlers registered, no event object or thread is created.
- The event queue is bounded (256). On overflow the oldest event is dropped so handlers converge on the latest state (`EventBus(overflow="drop_new")` drops the newest instead); `dropped_events` counts drops. Async handlers run at most 64 at a time.
- Context exit turns LEDs off and releases devices. This does not guarantee a safe physical output after pin release, power loss or SIGKILL.
- Only connect GPIO inputs to 3.3 V logic or GND.

Roadmap: edge versus level waits, adaptive debounce, PWM/motors (on request), hardware tests, PyPI release.

BSD-3-Clause, inherited from gpiozero.
