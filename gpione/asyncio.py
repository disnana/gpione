import asyncio
from .core import GPIO as SyncGPIO, Button as SyncButton

class Button(SyncButton):
    async def wait_for_press(self, timeout=None):
        return await self.async_wait_for_press(timeout)
    async def wait_for_release(self, timeout=None):
        return await self.async_wait_for_release(timeout)

class GPIO(SyncGPIO):
    def Button(self, pin, **kwargs):
        return self._register(Button, pin, **kwargs)
    async def run(self):
        await asyncio.Future()
