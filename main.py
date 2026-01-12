import tomllib
import discord
from discord import app_commands

from errors import BaseGameException
from game_model import NameStealGame

with open("config.toml", "rb") as config_file:
    config = tomllib.load(config_file)

GUILD_ID = discord.Object(config["discord"]["sync_to_guild"])


class StealGameBot(discord.Client):
    games: dict[int, NameStealGame]

    def __init__(self, *, intents: discord.Intents):
        super().__init__(intents=intents)

        self.games = {}
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        self.tree.copy_global_to(guild=GUILD_ID)
        await self.tree.sync(guild=GUILD_ID)


intents = discord.Intents.default()
client = StealGameBot(intents=intents)

async def init_game_for_guild(guild: discord.Guild):
    print(f"init for guild {guild.id}")
    game = NameStealGame()
    client.games[guild.id] = game

    # for member in guild.members:
    #     print(f"adding player {member}")
    #     game.add_player(member.id, member.display_name)

@client.tree.command()
@app_commands.rename(from_="from")
@app_commands.guild_only()
async def steal(interaction: discord.Interaction, from_: discord.Member):
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message("erm")
        return

    if not isinstance(interaction.user, discord.Member):
        await interaction.response.send_message("erm")
        return

    if guild.id not in client.games:
        await init_game_for_guild(guild)

    game = client.games[guild.id]

    game.maybe_add_player(interaction.user.id, interaction.user.display_name)
    game.maybe_add_player(from_.id, from_.display_name)

    print(
        f"{interaction.user.display_name} attempted to steal a letter from {from_.display_name}"
    )

    try:
        success = game.try_steal_letter(interaction.user.id, from_.id, 0, 0)
    except BaseGameException as e:
        await interaction.response.send_message(f"explode :3 {repr(e)}")
        raise e

    if not success:
        await interaction.response.send_message("you lost the gamble :3")
        return

    await interaction.response.defer(thinking=True)

    await interaction.user.edit(nick=game.get_name(interaction.user.id))
    await from_.edit(nick=game.get_name(from_.id))

    await interaction.followup.send("stole letter :3")


client.run(config["discord"]["token"])
