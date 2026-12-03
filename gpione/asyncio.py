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
    async def run(self, timeout=None):
        """Wait until the session is closed; return False on timeout."""
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        item = (loop, future)
        with self._waiters_lock:
            if self._closed.is_set():
                return True
            self._close_waiters.append(item)
        try:
            return await asyncio.wait_for(future, timeout)
        except asyncio.TimeoutError:
            return False
        finally:
            with self._waiters_lock:
                if item in self._close_waiters:
                    self._close_waiters.remove(item)
