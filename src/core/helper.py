import re
import json
from plugin_manager import get_plugins_commands


def format_commands(source):
    """Formats commands from the source (config or plugins) for displaying in the help message."""
    help_text = ""
    for category, category_commands in source:
        help_text += f" - {category.capitalize()} \n"
        for command_name, command_info in category_commands.items():
            alias = command_info.get("alias")
            description = command_info.get("description", "No description available")
            help_text += f"  - {command_name.replace('_', ' ').capitalize()}: `{alias}` - {description}\n"
    return help_text


def format_plugin_commands():
    """Gets the commands from the plugins."""
    help_text = ""
    for plugin in get_plugins_commands():
        with open(plugin) as f:
            plugin_config = json.load(f)
            help_text += format_commands(plugin_config.items())

    return help_text

async def clean_dex(value):
    negative = True if "-" in value else False
    return int(re.sub('[^0-9]', '', value)), negative


DISCORD_MESSAGE_LIMIT = 2000


def _split_roll_message(message):
    """Keep roll lines together and split oversized lists between dice."""
    while len(message) > DISCORD_MESSAGE_LIMIT:
        newline = message.rfind("\n", 0, DISCORD_MESSAGE_LIMIT + 1)
        start = newline + 1
        if message.startswith("> ", start):
            # Reserve room for the closing bracket, then reopen the quote.
            comma = message.rfind(", ", start, DISCORD_MESSAGE_LIMIT)
            if comma != -1:
                yield message[:comma] + " ]"
                message = "> [ " + message[comma + 2:]
                continue

        if newline > 0:
            yield message[:newline]
            message = message[newline + 1:]
        else:
            # A single long line without a dice separator.
            yield message[:DISCORD_MESSAGE_LIMIT]
            message = message[DISCORD_MESSAGE_LIMIT:]

    if message:
        yield message


async def send_message(ctx, message):
    """Send a roll to its original Discord destination in order."""
    for part in _split_roll_message(message):
        await ctx.send(part)
