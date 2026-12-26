import json
import os
from typing import Any, Callable, Dict, Optional

class ContextCache:
    def __init__(self, cache_path: str, force_regenerate: bool) -> None:
        self.cache_path = cache_path
        self.force_regenerate = force_regenerate
        self.entries: Dict[str, Dict[str, Any]] = dict()
        self._load()

    def _load(self) -> None:
        if self.force_regenerate or not os.path.exists(self.cache_path):
            self.entries = dict()
            return

        with open(self.cache_path, "r") as f:
            raw = json.load(f)

        self.entries = raw["entries"]

    def save(self) -> None:
        parent = os.path.dirname(self.cache_path)
        if parent:
            os.makedirs(parent, exist_ok=True)

        payload = {"entries": self.entries}
        with open(self.cache_path, "w") as f:
            json.dump(payload, f, indent=4, ensure_ascii=False)

    def get_or_compute(
        self,
        key: str,
        version: Any,
        compute_fn: Callable[[], Any],
        force: Optional[bool] = None,
    ) -> Any:
        should_force = self.force_regenerate if force is None else force
        entry: Dict[str, Any] = self.entries.get(key, dict())

        if (
            not should_force
            and "version" in entry
            and "value" in entry
            and entry["version"] == version
        ):
            return entry["value"]

        value = compute_fn()
        self.entries[key] = {
            "version": version,
            "value": value,
        }
        return value

    def to_context(self) -> Dict[str, Any]:
        return {key: entry["value"] for key, entry in self.entries.items()}