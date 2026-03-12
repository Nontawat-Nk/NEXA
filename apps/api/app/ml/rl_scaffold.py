from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ReinforcementLearningScaffold:
    enabled: bool = False
    notes: str = "Reserved for future research only. RL is not part of the production decision path."
