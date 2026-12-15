from discord.ext.commands import FlagConverter

class KyosFlags(
    FlagConverter,
    case_insensitive=True,
    prefix="--",
    delimiter=" ",
):
    pass