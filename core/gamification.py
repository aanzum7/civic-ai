"""Independent per-page progress, XP, and positive nudges (never mixed across pages)."""

from __future__ import annotations

from dataclasses import dataclass

from core.models import UserState


@dataclass(frozen=True)
class ModuleProgress:
    """Isolated progress and XP metrics for a single module page."""

    module_name: str
    done: int
    total: int
    ratio: float
    pct: int
    xp: int
    badge_label: str
    nudge: str


def compute_letters_progress(state: UserState) -> ModuleProgress:
    """Separate progress & XP calculation strictly for Letter & Form Guide (M1)."""
    total = len(state.m1_action_steps)
    valid = {s.step_number for s in state.m1_action_steps}
    done = len(valid.intersection(state.m1_completed_steps))
    ratio = (done / total) if total else 0.0
    pct = int(round(ratio * 100))
    xp = (20 if total > 0 else 0) + (done * 25)

    if total == 0:
        badge = "Ready to Scan"
        nudge = "Upload a letter or try the sample letter (+20 XP)."
    elif done == total:
        badge = "Letter Mastered"
        nudge = "All steps done! Tap Clear to scan a new letter."
    else:
        rem = total - done
        badge = "In Progress"
        nudge = f"{rem} step{'s' if rem != 1 else ''} left (+{rem * 25} XP)."

    return ModuleProgress(
        module_name="Letters",
        done=done,
        total=total,
        ratio=ratio,
        pct=pct,
        xp=xp,
        badge_label=badge,
        nudge=nudge,
    )


def compute_cues_progress(state: UserState) -> ModuleProgress:
    """Separate progress & XP calculation strictly for Cultural Cues (M2)."""
    city = state.context.current_city.strip() or "City"
    total = len(state.m2_norms)
    valid = {n.id for n in state.m2_norms}
    done = len(valid.intersection(state.m2_learned_ids))
    ratio = (done / total) if total else 0.0
    pct = int(round(ratio * 100))
    xp = done * 20

    if total == 0:
        badge = "Not Loaded"
        nudge = f"Load Top 5 cues for {city} (+100 XP available)."
    elif done == total:
        badge = f"{city} Pro"
        nudge = f"All {total} {city} cues mastered!"
    else:
        rem = total - done
        badge = "Learning"
        nudge = f"Learn {rem} more cue{'s' if rem != 1 else ''} (+{rem * 20} XP)."

    return ModuleProgress(
        module_name="Cultural Cues",
        done=done,
        total=total,
        ratio=ratio,
        pct=pct,
        xp=xp,
        badge_label=badge,
        nudge=nudge,
    )


def compute_food_progress(state: UserState) -> ModuleProgress:
    """Separate progress & XP calculation strictly for Safe Food Advice (M3)."""
    total = len(state.m3_dishes)
    valid = {d.id for d in state.m3_dishes}
    done = len(valid.intersection(state.m3_tried_ids))
    favs = len(state.m3_favorites)
    ratio = (done / total) if total else 0.0
    pct = int(round(ratio * 100))
    xp = (done * 15) + (min(favs, 5) * 10)

    if total == 0:
        badge = "Ready to Cook"
        nudge = "Find Top 5 local-ingredient home dishes (+75 XP available)."
    elif done == total:
        badge = "Home Chef"
        nudge = f"Tried all {total} dishes! Tap Regenerate for fresh ideas."
    else:
        rem = total - done
        badge = "Cooking"
        nudge = f"Try {rem} more dish{'es' if rem != 1 else ''} (+{rem * 15} XP) or ⭐ save favorites."

    return ModuleProgress(
        module_name="Safe Food",
        done=done,
        total=total,
        ratio=ratio,
        pct=pct,
        xp=xp,
        badge_label=badge,
        nudge=nudge,
    )
