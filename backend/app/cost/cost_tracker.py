from dataclasses import dataclass


def _extract_total_tokens(usage: dict | None) -> int:
    if not usage:
        return 0

    for key in ("total_tokens", "totalTokenCount"):
        value = usage.get(key)
        if isinstance(value, int):
            return value

    input_tokens = usage.get("prompt_tokens") or usage.get("input_tokens") or usage.get("inputTokenCount") or 0
    output_tokens = (
        usage.get("completion_tokens")
        or usage.get("output_tokens")
        or usage.get("outputTokenCount")
        or 0
    )
    return int(input_tokens) + int(output_tokens)


@dataclass
class CostTracker:
    llm_calls: int = 0
    tool_calls: int = 0
    estimated_tokens: int = 0
    execution_time_ms: int = 0

    @classmethod
    def from_dict(cls, payload: dict | None) -> "CostTracker":
        if not payload:
            return cls()
        return cls(
            llm_calls=int(payload.get("llm_calls", 0)),
            tool_calls=int(payload.get("tool_calls", 0)),
            estimated_tokens=int(payload.get("estimated_tokens", 0)),
            execution_time_ms=int(payload.get("execution_time_ms", 0)),
        )

    def record_llm_call(self, usage: dict | None = None) -> None:
        self.llm_calls += 1
        self.estimated_tokens += _extract_total_tokens(usage)

    def add_tool_call(self, count: int = 1) -> None:
        self.tool_calls += count

    def set_execution_time_ms(self, elapsed_ms: int) -> None:
        self.execution_time_ms = max(0, int(elapsed_ms))

    def to_dict(self) -> dict[str, int]:
        return {
            "llm_calls": self.llm_calls,
            "tool_calls": self.tool_calls,
            "estimated_tokens": self.estimated_tokens,
            "execution_time_ms": self.execution_time_ms,
        }
