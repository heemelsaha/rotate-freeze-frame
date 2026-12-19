"""Second Look: how fast passing windows close after a ball screen.

The modules live in the internal ``rotate`` package, whose file fingerprints are part of the
saved evidence. Every ``second_look.x`` import returns that same module object.
"""

import importlib
import importlib.util
import sys
from importlib.abc import Loader, MetaPathFinder
from importlib.machinery import ModuleSpec
from types import CodeType, ModuleType

import rotate

__version__ = rotate.__version__


class _Shared(Loader):
    """Load an internal module once and share it under its public name."""

    def __init__(self, spec: ModuleSpec):
        self.spec = spec

    def create_module(self, spec: ModuleSpec) -> ModuleType:
        return importlib.import_module(self.spec.name)

    def exec_module(self, module: ModuleType) -> None:
        module.__spec__ = self.spec

    def get_code(self, name: str) -> CodeType | None:
        """Let ``python -m second_look.x`` run the internal module with plain errors."""
        if hasattr(importlib.import_module(self.spec.name), "main"):
            call = f"run({self.spec.name.removeprefix('rotate.')!r})"
            source = f"from second_look.commands import run\nraise SystemExit({call})\n"
            return compile(source, str(self.spec.origin), "exec")
        code: CodeType | None = self.spec.loader.get_code(self.spec.name)  # type: ignore[union-attr]
        return code


class _Finder(MetaPathFinder):
    def find_spec(self, name: str, path: object = None, target: object = None) -> ModuleSpec | None:
        if not name.startswith(__name__ + "."):
            return None
        if name in {__name__ + ".commands", __name__ + ".tracking"}:
            return None
        real = importlib.util.find_spec("rotate" + name[len(__name__) :])
        if real is None:
            return None
        spec = ModuleSpec(name, _Shared(real), origin=real.origin)
        spec.submodule_search_locations = real.submodule_search_locations
        spec.has_location = real.has_location
        return spec


sys.meta_path.insert(0, _Finder())


def __getattr__(name: str) -> object:
    return getattr(rotate, name)
