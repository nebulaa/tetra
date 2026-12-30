"""A second model that steps in when the first one hangs or fails.

It is asked only after the first has had its chance, and what the first one said is
never mixed with it. A message the first model declined is not passed on: that is an
answer, not a failure. A model that just failed is left alone for a few minutes, so
one outage costs one wait and not one for every message.
"""

from __future__ import annotations

import asyncio
import math
import time
from typing import AsyncIterator

from .providers import AIDeclined, AIError, Provider

# How long the first model may take before the second is asked, unless the caller says otherwise.
PATIENCE = 45.0
REST = 300.0

# Model -> (when to try it again, how long it was given). Shared, because the Workshop builds its own provider.
_resting: dict[str, tuple[float, float]] = {}


def forget() -> None:
    """Try every model again, after a change of settings or a successful test."""
    _resting.clear()


class FallbackProvider:
    def __init__(self, first: Provider, second: Provider, name: str) -> None:
        self.first, self.second = first, second
        self._name = name
        self._answered = first

    @property
    def model(self) -> str:
        """The model that answered last."""
        return self._answered.model

    def resting(self, patience: float | None = None) -> bool:
        """A model that was too slow for a quick question may still have time for a longer one."""
        until, given = _resting.get(self._name, (0.0, 0.0))
        return time.monotonic() < until and (patience or PATIENCE) <= given

    def _rest(self, given: float) -> None:
        _resting[self._name] = (time.monotonic() + REST, given)

    async def close(self) -> None:
        await self.first.close()
        await self.second.close()

    async def list_models(self) -> list[str]:
        return await self.first.list_models()

    async def chat(self, system: str, messages: list[dict], schema: dict | None = None, timeout: float | None = None) -> str:
        patience = timeout or PATIENCE
        problem = ""
        if not self.resting(patience):
            try:
                reply = await asyncio.wait_for(self.first.chat(system, messages, schema, timeout), patience)
                self._answered = self.first
                return reply
            except AIDeclined:
                raise
            except asyncio.TimeoutError:
                self._rest(patience)
                problem = "The model took too long."
            except AIError as exc:
                self._rest(math.inf)
                problem = str(exc)
        try:
            reply = await self.second.chat(system, messages, schema, timeout)
        except AIDeclined:
            raise
        except AIError as exc:
            raise _both(problem, exc) from exc
        self._answered = self.second
        return reply

    async def stream(self, system: str, messages: list[dict]) -> AsyncIterator[str]:
        """Only a reply that has not begun can move to the second model. One that breaks off stays broken off."""
        problem = ""
        if not self.resting():
            reply = self.first.stream(system, messages)
            try:
                begun = await asyncio.wait_for(_next(reply), PATIENCE)
            except AIDeclined:
                raise
            except asyncio.TimeoutError:
                self._rest(PATIENCE)
                problem = "The model took too long."
            except AIError as exc:
                self._rest(math.inf)
                problem = str(exc)
            else:
                self._answered = self.first
                yield begun
                async for text in reply:
                    yield text
                return
        reply = self.second.stream(system, messages)
        try:
            begun = await _next(reply)
        except AIDeclined:
            raise
        except AIError as exc:
            raise _both(problem, exc) from exc
        self._answered = self.second
        yield begun
        async for text in reply:
            yield text


async def _next(reply: AsyncIterator[str]) -> str:
    return await anext(reply, "")


def _both(problem: str, second: AIError) -> AIError:
    return AIError(f"{problem or 'The model is not answering.'} The fallback model failed too: {second}")
