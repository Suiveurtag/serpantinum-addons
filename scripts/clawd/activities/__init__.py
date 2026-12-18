"""Clawd's long idle activities, drawn by code instead of ASCII frames: each module adds its strips to STRIPS, in manifest order.
sprites.py turns them into PNG strips like the other specials; js/acts.mjs plays them in sequence."""
from .kit import PALETTE, Strip
from . import cook, game, garden, paint, guitar, gym, tower, knit, movie, stars, zen, sweep, tree, snowman  # noqa: F401 (importing them draws them)

STRIPS = Strip.all
