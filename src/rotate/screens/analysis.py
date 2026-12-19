"""One entry point for pre-pass forecasts and retrospective film analysis."""

from dataclasses import dataclass
from typing import Any

from numpy.typing import ArrayLike

from rotate.screens.film import Row, Screen
from rotate.screens.outlet import inspect
from rotate.screens.reliability import forecast
from rotate.screens.resilience import analyze as resilience
from rotate.screens.unthrown import review


@dataclass(frozen=True)
class Analysis:
    clip: Screen

    def forecast(self) -> Row:
        """Use only the prefix ending at first confirmation."""
        return forecast(self.clip)

    def passing_windows(self) -> list[Row]:
        """Retrospective. Requires at least eight frames before release."""
        result: list[Row] = review(self.clip)["windows"]
        return result

    def last_outlet(self) -> Row:
        return inspect(self.clip)

    def offensive_resilience(self, frames: int = 15) -> Row:
        return resilience(self.clip, frames)

    def next_interruption(self) -> Row:
        """Score the next ten frames from the five-interval landmark."""
        from rotate.screens.interruption import forecast

        return forecast(self.clip)

    def interruption_stability(self, errors_ft: ArrayLike, seed: int = 20419) -> Row:
        """Check repeatability using frame-by-role tracking error radii."""
        from rotate.screens.stability import assess

        return assess(self.clip, errors_ft, seed)

    def movement_checks(self) -> Row | None:
        """Return None unless the first expiry leaves no outlet."""
        result: Row | None = self.offensive_resilience().get("movement")
        return result


def analyze(clip: Screen | dict[str, Any]) -> Analysis:
    """Accept one ten-role clip or a validated Screen."""
    return Analysis(Screen.model_validate(clip))
