import logging
from pathlib import Path
from typing import Any, Mapping, Sequence


class ChatLogger:
    """Log model usage and the context sources supplied for each response."""

    def __init__(self) -> None:
        self._logger = logging.getLogger("ollama_chat")
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False

        # Add one file handler, avoiding duplicate log lines if reused.
        if not self._logger.handlers:
            log_file = Path(__file__).with_name("chat.log")
            handler = logging.FileHandler(log_file, encoding="utf-8")
            handler.setFormatter(logging.Formatter(
                "%(asctime)s %(levelname)s %(message)s"
            ))
            self._logger.addHandler(handler)

    def log_request(
        self,
        model: str,
        options: Mapping[str, Any],
        history_messages: int,
    ) -> None:
        """Record model settings and how many earlier messages were supplied."""
        self._logger.info(
            "request model=%s num_ctx=%s num_predict=%s "
            "history_messages=%d",
            model,
            options.get("num_ctx"),
            options.get("num_predict"),
            history_messages,
        )

    def log_response(self, stage: str, response: Mapping[str, Any]) -> None:
        """Record token counts and timings returned by Ollama, when available."""
        self._logger.info(
            "%s prompt_tokens=%s output_tokens=%s total_duration_ns=%s "
            "prompt_eval_duration_ns=%s eval_duration_ns=%s",
            stage,
            response.get("prompt_eval_count"),
            response.get("eval_count"),
            response.get("total_duration"),
            response.get("prompt_eval_duration"),
            response.get("eval_duration"),
        )

    def log_tool_calls(
        self,
        tool_calls: Sequence[Mapping[str, Any]],
    ) -> None:
        """Record which tools the model requested, without their arguments."""
        names = []
        for call in tool_calls:
            function = call.get("function", {})
            names.append(function.get("name", "unknown"))

        self._logger.info("tool_calls=%s", names or "none")

    def log_context_sources(self, sources: Sequence[str]) -> None:
        """Record source categories supplied to the model, not their contents."""
        self._logger.info("answer_context_sources=%s", list(sources))