from dataclasses import dataclass

from core.database.repositories.users import add_xp, get_user, set_level


def xp_for_level(level: int) -> int:
    """Total cumulative XP required to reach `level`. Mirrors the curve popularised
    by common Discord leveling bots so growth feels familiar: quick early levels,
    steadily longer grinds later on."""
    total = 0
    for l in range(1, level):
        total += 5 * l * l + 50 * l + 100
    return total


def level_for_xp(xp: int) -> int:
    level = 1
    while xp_for_level(level + 1) <= xp:
        level += 1
    return level


@dataclass(frozen=True)
class XpGrantResult:
    xp: int
    level: int
    leveled_up: bool
    previous_level: int


def grant_xp(guild_id: str, user_id: str, amount: int) -> XpGrantResult:
    before = get_user(guild_id, user_id)
    previous_level = before["level"] if before else 1

    updated = add_xp(guild_id, user_id, amount)
    new_level = level_for_xp(updated["xp"])

    if new_level != updated["level"]:
        set_level(guild_id, user_id, new_level)

    return XpGrantResult(
        xp=updated["xp"],
        level=new_level,
        leveled_up=new_level > previous_level,
        previous_level=previous_level,
    )


def xp_progress(xp: int, level: int) -> tuple[int, int]:
    floor = xp_for_level(level)
    ceil = xp_for_level(level + 1)
    return xp - floor, ceil - floor
