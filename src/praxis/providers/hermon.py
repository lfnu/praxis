"""Optional local, text-only Hermon harness. No server, keys or fallback."""

from __future__ import annotations

import asyncio
import hashlib
import importlib.util
import os
import threading
from pathlib import Path

from .base import ProviderError, StreamTiming

SDK_HASH = "60c9a93bd9c6285aef56e15df0515b12f9c21e14fb46cf1ae6ec2669cc748e80"
MODEL = "qwen3:0.6b"


def local_sdk(source: Path):
    # The SDK is supplied by the operator. Never look it up on a model's
    # search path, fetch it, or accept a different version implicitly.
    try:
        if hashlib.sha256(source.read_bytes()).hexdigest() != SDK_HASH:
            raise ProviderError("Hermon SDK digest mismatch")
        spec = importlib.util.spec_from_file_location("hermon_local", source)
        if not spec or not spec.loader:
            raise ProviderError("invalid Hermon SDK path")
        sdk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sdk)
        return sdk
    except OSError:
        raise ProviderError("Hermon SDK unavailable") from None


class HermonProvider:
    supports_images = False
    supports_audio_in = False
    name = "hermon:" + MODEL

    def __init__(self, sdk, gateway):
        self.sdk = sdk
        self.gateway = gateway
        self.timing = StreamTiming()

    def discover(self):
        try:
            return self.gateway.discover(model=MODEL, locality="local", modality="text")
        except self.sdk.GatewayError as exc:
            raise ProviderError(f"Hermon discovery failed ({exc.code})") from None

    async def stream(self, messages, *, images=(), tools=(), max_tokens=128):
        if images or tools or type(max_tokens) is not int or max_tokens < 1:
            raise ProviderError("Hermon requires bounded text without tools or images")
        timing = self.timing = StreamTiming()
        cancel = threading.Event()
        loop = asyncio.get_running_loop()
        events = asyncio.Queue()
        payload = [{"role": m.role, "content": m.content} for m in messages]

        def emit(delta):
            loop.call_soon_threadsafe(events.put_nowait, delta)

        def produce():
            try:
                _, metadata = self.gateway.generate(
                    payload, max_tokens=min(256, max_tokens), timeout=25, cancel=cancel, on_delta=emit
                )
                return metadata["metrics"]["usage"]
            finally:
                emit(None)

        worker = asyncio.create_task(asyncio.to_thread(produce))
        try:
            while (delta := await events.get()) is not None:
                timing.mark_token()
                yield delta
            usage = await asyncio.shield(worker)
            timing.input_tokens = usage["inputTokens"]
            timing.output_tokens = usage["outputTokens"]
        except self.sdk.GatewayError as exc:
            raise ProviderError(f"Hermon inference failed ({exc.code})") from None
        finally:
            cancel.set()
            # The SDK reaps its child even on a consumer stopping early.
            await asyncio.gather(worker, return_exceptions=True)
            timing.mark_done()


def create(model, config):
    if model != MODEL:
        raise ProviderError("only hermon:qwen3:0.6b is qualified for fixture text")
    try:
        sdk = local_sdk(Path(os.environ["PRAXIS_HERMON_SDK"]).resolve())
        return HermonProvider(sdk, sdk.Gateway(os.environ["PRAXIS_HERMON_PROVIDER"], os.environ["PRAXIS_HERMON_MODEL"]))
    except KeyError:
        raise ProviderError("configure PRAXIS_HERMON_SDK, PRAXIS_HERMON_PROVIDER and PRAXIS_HERMON_MODEL") from None
