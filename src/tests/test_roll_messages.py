from unittest.mock import AsyncMock

import pytest

from core.helper import send_message
from core.roll import Roll, RolledDice
from core.roll_view import get_roll_text


@pytest.mark.asyncio
@pytest.mark.parametrize("sides,values", [(6, [1, 6, 3, 4, 5, 1]), (20, [20, 1, 12])])
async def test_long_roll_keeps_each_die_and_total_intact(sides, values):
    ctx = AsyncMock()
    ctx.author.nick = "Alice"
    dice = RolledDice(sides, values * (600 // len(values)))
    dice.results[0].is_active = False
    roll = Roll(f"600d{sides}")
    roll.add_rolled_dice_sum(dice)
    text = await get_roll_text(ctx, roll, roll.dice_expression, "")
    assert len(text) > 2000

    await send_message(ctx, text)

    parts = [call.args[0] for call in ctx.send.await_args_list]
    assert all(0 < len(part) <= 2000 for part in parts)
    assert parts[0].startswith("Alice rolled")
    assert parts[-1].endswith(f"= **{roll.total_roll}**")
    # Each continuation is a complete quoted list, including Markdown markers.
    lines = [line for part in parts for line in part.splitlines() if line.startswith("> ")]
    assert len(lines) > 1
    assert all(line.endswith(" ]") for line in lines)
    results = [line.split("[ ", 1)[1][:-2] for line in lines]
    assert ", ".join(results) == text.split("[ ", 1)[1].split(" ]", 1)[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("length", [1999, 2000, 2001, 4001])
async def test_unbroken_message_boundaries(length):
    ctx = AsyncMock()
    text = "x" * length
    await send_message(ctx, text)
    parts = [call.args[0] for call in ctx.send.await_args_list]
    assert "".join(parts) == text
    assert len(parts) == (length + 1999) // 2000
    assert all(0 < len(part) <= 2000 for part in parts)


@pytest.mark.asyncio
async def test_summary_moves_to_next_message_as_a_whole():
    ctx = AsyncMock()
    line = "> 496d6 => [ " + ", ".join(["6!"] * 496) + " ]"
    summary = "2976 = **2976**"
    await send_message(ctx, line + "\n" + summary)
    assert [call.args[0] for call in ctx.send.await_args_list] == [line, summary]
