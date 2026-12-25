"""Deterministic provider responses for evaluation and seed tests."""
from unittest.mock import patch


def offline_ai():
    # Supply a fresh legal C ticket per call. Keep recommendation and scoring real.
    return patch.multiple(
        "src.common.ai_pick",
        pick=lambda game, issue, summary: {"front": [3, 9, 14, 22, 31], "back": [4, 8]},
        synthesize=lambda *args, **kwargs: None,
    )
