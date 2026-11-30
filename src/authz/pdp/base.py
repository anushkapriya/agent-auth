from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Decision:
    allow: bool
    reasons: tuple[str, ...]
    eval_ns: int | None = None  # OPA's own eval time, if reported
    # True when the policy neither allows nor denies outright but wants the user to confirm
    # (allow is then False). Only packages with an `ask` set return it.
    ask: bool = False


class PDP(Protocol):
    name: str

    def decide(self, input: dict) -> Decision: ...
