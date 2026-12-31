"""Langfuse v5 (OTEL-native) and OpenTelemetry observability with structured logging."""

from contextlib import contextmanager
import logging
import time
from typing import Any, Dict, Generator, Optional

from backend.app.config import get_settings

logger = logging.getLogger("cargomind.observability")


class ObservabilityService:
    def __init__(self) -> None:
        settings = get_settings()
        self.langfuse_enabled = bool(settings.langfuse_public_key and settings.langfuse_secret_key)
        self.otel_enabled = bool(settings.otel_enabled)
        self._langfuse = None

        if self.langfuse_enabled:
            try:
                from langfuse import Langfuse

                self._langfuse = Langfuse(
                    public_key=settings.langfuse_public_key,
                    secret_key=settings.langfuse_secret_key,
                    base_url=settings.langfuse_host,
                )
                logger.info(
                    "Langfuse v5 OTEL client initialized (base_url=%s).",
                    settings.langfuse_host,
                )
            except Exception as exc:
                self.langfuse_enabled = False
                logger.warning("Failed to initialize Langfuse client: %s", exc)
        else:
            logger.info("Langfuse disabled (LANGFUSE_PUBLIC_KEY or LANGFUSE_SECRET_KEY not set).")

    @contextmanager
    def trace_request(
        self,
        name: str,
        metadata: Optional[Dict[str, Any]] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        trace_input: Any = None,
    ) -> Generator[Dict[str, Any], None, None]:
        t0 = time.perf_counter()
        ctx: Dict[str, Any] = {
            "name": name,
            "metadata": dict(metadata or {}),
            "output": None,
            "duration_ms": 0.0,
            "trace_id": None,
        }

        if self._langfuse is None:
            try:
                yield ctx
            finally:
                ctx["duration_ms"] = round((time.perf_counter() - t0) * 1000, 2)
            return

        span_cm = None
        span = None
        try:
            span_cm = self._langfuse.start_as_current_observation(
                as_type="span",
                name=name,
                input=trace_input,
                metadata={
                    **ctx["metadata"],
                    **({"user_id": user_id} if user_id else {}),
                    **({"session_id": session_id} if session_id else {}),
                },
            )
            span = span_cm.__enter__()
            ctx["trace_id"] = getattr(span, "trace_id", None)
            logger.info(
                "langfuse_trace_started name=%s trace_id=%s user_id=%s session_id=%s",
                name,
                ctx["trace_id"],
                user_id,
                session_id,
            )
        except Exception as exc:
            logger.warning("Failed to start Langfuse observation '%s': %s", name, exc)
            span_cm = None
            span = None

        err_info: Optional[BaseException] = None
        try:
            yield ctx
        except Exception as exc:
            err_info = exc
            if span is not None:
                try:
                    span.update(
                        level="ERROR",
                        status_message=str(exc),
                        metadata={**ctx["metadata"], "error": str(exc)},
                    )
                except Exception as inner:
                    logger.warning("Failed to update Langfuse error span: %s", inner)
            logger.exception("traced_request_failed name=%s trace_id=%s", name, ctx["trace_id"])
            raise
        finally:
            ctx["duration_ms"] = round((time.perf_counter() - t0) * 1000, 2)
            if span is not None:
                try:
                    span.update(
                        output=ctx.get("output"),
                        metadata={**ctx["metadata"], "duration_ms": ctx["duration_ms"]},
                    )
                except Exception as exc:
                    logger.warning("Failed to update Langfuse span '%s': %s", ctx["trace_id"], exc)
            if span_cm is not None:
                try:
                    span_cm.__exit__(
                        type(err_info) if err_info else None,
                        err_info,
                        err_info.__traceback__ if err_info else None,
                    )
                except Exception as exc:
                    logger.warning("Failed to close Langfuse span '%s': %s", ctx["trace_id"], exc)
            try:
                self._langfuse.flush()
                logger.info(
                    "langfuse_trace_flushed name=%s trace_id=%s duration_ms=%s",
                    name,
                    ctx["trace_id"],
                    ctx["duration_ms"],
                )
            except Exception as exc:
                logger.warning("Failed to flush Langfuse trace '%s': %s", ctx["trace_id"], exc)

    @contextmanager
    def child_span(
        self,
        name: str,
        *,
        as_type: str = "span",
        span_input: Any = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        """Create a nested child span/generation inside the current Langfuse v5 trace."""
        t0 = time.perf_counter()
        ctx: Dict[str, Any] = {
            "name": name,
            "output": None,
            "usage_details": None,
            "model": None,
            "metadata": dict(metadata or {}),
            "duration_ms": 0.0,
        }
        if self._langfuse is None:
            try:
                yield ctx
            finally:
                ctx["duration_ms"] = round((time.perf_counter() - t0) * 1000, 2)
            return

        cm = None
        obs = None
        try:
            kwargs: Dict[str, Any] = {
                "as_type": as_type,
                "name": name,
                "input": span_input,
                "metadata": ctx["metadata"],
            }
            cm = self._langfuse.start_as_current_observation(**kwargs)
            obs = cm.__enter__()
        except Exception as exc:
            logger.warning("Failed to start child span '%s': %s", name, exc)
            cm = None
            obs = None

        err_info: Optional[BaseException] = None
        try:
            yield ctx
        except Exception as exc:
            err_info = exc
            if obs is not None:
                try:
                    obs.update(level="ERROR", status_message=str(exc))
                except Exception:
                    pass
            raise
        finally:
            ctx["duration_ms"] = round((time.perf_counter() - t0) * 1000, 2)
            if obs is not None:
                try:
                    upd: Dict[str, Any] = {
                        "output": ctx.get("output"),
                        "metadata": {**ctx["metadata"], "duration_ms": ctx["duration_ms"]},
                    }
                    if ctx.get("model"):
                        upd["model"] = ctx["model"]
                    if ctx.get("usage_details"):
                        upd["usage_details"] = ctx["usage_details"]
                    obs.update(**upd)
                except Exception as exc:
                    logger.warning("Failed to update child span '%s': %s", name, exc)
            if cm is not None:
                try:
                    cm.__exit__(
                        type(err_info) if err_info else None,
                        err_info,
                        err_info.__traceback__ if err_info else None,
                    )
                except Exception:
                    pass

    def status(self) -> Dict[str, Any]:
        return {
            "langfuse_enabled": self.langfuse_enabled,
            "otel_enabled": self.otel_enabled,
        }


observability = ObservabilityService()
