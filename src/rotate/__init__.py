"""ROTATE competition toolkit."""


__version__ = "0.3.1rc1"


def __getattr__(name: str) -> object:
    if name == "ExposureAudit":
        from .screens.exposure import ExposureAudit

        return ExposureAudit
    if name == "TimingAudit":
        from .screens.film import TimingAudit

        return TimingAudit
    raise AttributeError(name)
