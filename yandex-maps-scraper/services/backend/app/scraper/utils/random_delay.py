from __future__ import annotations

import random


def random_delay_ms(min_ms: int, max_ms: int) -> int:
    return random.randint(min_ms, max_ms)

