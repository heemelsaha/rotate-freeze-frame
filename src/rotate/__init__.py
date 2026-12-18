"""ROTATE competition toolkit."""


__version__ = "0.2.0"


def __getattr__(name: str) -> object:
    if name == "TimingAudit":
        from .screens.film import TimingAudit

        return TimingAudit
    raise AttributeError(name)
