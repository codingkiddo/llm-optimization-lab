from dataclasses import dataclass


@dataclass(frozen=True)
class TokenUsage:

    input_tokens: int
    output_tokens: int
    cached_tokens: int | None = None

    def __post_init__(self):

        for name in ("input_tokens", "output_tokens"):
            value = getattr(self, name)

            if type(value) is not int or value < 0:
                raise ValueError(f"Invalid {name}: {value}")

        if self.cached_tokens is not None:
            if (
                type(self.cached_tokens) is not int
                or not 0 <= self.cached_tokens <= self.input_tokens
            ):
                raise ValueError("Invalid cached token count")

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    @property
    def uncached_input_tokens(self) -> int | None:

        if self.cached_tokens is None:
            return None

        return self.input_tokens - self.cached_tokens

    @property
    def cache_hit_ratio(self) -> float | None:

        if self.cached_tokens is None or self.input_tokens == 0:
            return None

        return self.cached_tokens / self.input_tokens

    def validate_reported_total(self, reported_total: int):

        if (
            type(reported_total) is not int
            or reported_total != self.total_tokens
        ):
            raise ValueError(
                f"Inconsistent total tokens: "
                f"expected={self.total_tokens}, "
                f"reported={reported_total}"
            )
