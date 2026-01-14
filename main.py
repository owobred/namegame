import asyncio
import tomllib
from typing import Optional
import discord
from discord import app_commands
from discord.ui.item import Item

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


class SimpleTextView(discord.ui.LayoutView):
    def __init__(self, text: str) -> None:
        super().__init__()

        self.text = text
        self.add_item(discord.ui.Container(discord.ui.TextDisplay(text)))


class StealActionButtons(discord.ui.ActionRow):
    def __init__(self, view: "StealView") -> None:
        self.__view = view
        super().__init__()

    @discord.ui.button(label="Steal", style=discord.ButtonStyle.green)
    async def steal(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        if not guild:
            await interaction.response.edit_message(view=SimpleTextView("broked :c"))
            return

        game = client.games[guild.id]

        try:
            success = game.try_steal_letter(
                self.__view.stealer_user.id,
                self.__view.victim_user.id,
                self.__view.stealer_caret_index,
                self.__view.victim_caret_index,
            )
        except BaseGameException as excp:
            await interaction.edit_original_response(
                view=SimpleTextView(f"brokey :c {repr(excp)}")
            )
            return

        if not success:
            await interaction.response.edit_message(
                view=SimpleTextView(
                    f"you failed to steal their letter, try again {discord.utils.format_dt(game.get_steal_cooldown(self.__view.stealer_user.id), 'R')}"  # type: ignore
                )
            )
            return

        new_victim_name = "".join(
            letter
            for (index, letter) in enumerate(self.__view.victim_name)
            if index != self.__view.victim_caret_index
        )
        new_stealer_name = f"{self.__view.stealer_name[: self.__view.stealer_caret_index]}{self.__view.victim_name[self.__view.victim_caret_index]}{self.__view.stealer_name[self.__view.stealer_caret_index :]}"

        await interaction.response.edit_message(view=SimpleTextView(":3 stolen"))

        await asyncio.gather(
            self.__view.stealer_user.edit(nick=new_stealer_name),
            self.__view.victim_user.edit(nick=new_victim_name),
        )

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.red)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(view=SimpleTextView("oki :3"))


class StealChangeButtons(discord.ui.ActionRow):
    def __init__(self, view: "StealView", role: str) -> None:
        self.__view = view
        self.role = role
        super().__init__()

    @discord.ui.button(label="«", style=discord.ButtonStyle.gray)
    async def skip_left(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if self.role == "stealer":
            self.__view.update_carets(stealer_index=0)
        else:
            self.__view.update_carets(victim_index=0)

        await interaction.response.edit_message(view=self.__view)

    @discord.ui.button(label="<", style=discord.ButtonStyle.gray)
    async def move_left(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if self.role == "stealer":
            while True:
                self.__view.stealer_caret_index -= 1
                if (
                    self.__view.stealer_caret_index < 0
                    or self.__view.stealer_name[self.__view.stealer_caret_index] != " "
                ):
                    break
            self.__view.update_carets(
                stealer_index=max(self.__view.stealer_caret_index, 0)
            )
        else:
            while True:
                self.__view.victim_caret_index -= 1
                if (
                    self.__view.victim_caret_index < 0
                    or self.__view.victim_name[self.__view.victim_caret_index] != " "
                ):
                    break
            self.__view.update_carets(
                stealer_index=max(self.__view.victim_caret_index, 0)
            )

        await interaction.response.edit_message(view=self.__view)

    @discord.ui.button(label=">", style=discord.ButtonStyle.gray)
    async def move_right(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if self.role == "stealer":
            while True:
                self.__view.stealer_caret_index += 1
                if (
                    len(self.__view.stealer_name) == self.__view.stealer_caret_index
                    or self.__view.stealer_name[self.__view.stealer_caret_index] != " "
                ):
                    break

            self.__view.update_carets(
                stealer_index=min(
                    self.__view.stealer_caret_index,
                    len(self.__view.stealer_name) - 1,
                )
            )
        else:
            while True:
                self.__view.victim_caret_index += 1
                if (
                    len(self.__view.victim_name) == self.__view.victim_caret_index
                    or self.__view.victim_name[self.__view.victim_caret_index] != " "
                ):
                    break

            self.__view.update_carets(
                stealer_index=min(
                    self.__view.victim_caret_index,
                    len(self.__view.victim_name) - 1,
                )
            )

        await interaction.response.edit_message(view=self.__view)

    @discord.ui.button(label="»", style=discord.ButtonStyle.gray)
    async def skip_right(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if self.role == "stealer":
            self.__view.update_carets(stealer_index=len(self.__view.stealer_name) - 1)
        else:
            self.__view.update_carets(victim_index=len(self.__view.victim_name) - 1)

        await interaction.response.edit_message(view=self.__view)


class StealView(discord.ui.LayoutView):
    def __init__(
        self,
        stealer_name: str,
        victim_name: str,
        stealer_user: discord.Member,
        victim_user: discord.Member,
    ) -> None:
        super().__init__()

        self.stealer_name = stealer_name
        self.victim_name = victim_name

        self.stealer_user = stealer_user
        self.victim_user = victim_user

        self.stealer_caret_index = 0
        self.victim_caret_index = 0

        self.victim_text = discord.ui.TextDisplay("Victim: ...")

        self.stealer_text = discord.ui.TextDisplay("You: ...")

        self.probability_text = discord.ui.TextDisplay(
            f"Success Chance: {NameStealGame.calculate_probability(self.stealer_name, self.victim_name) * 100.0:.2f}%"
        )

        self.update_carets(stealer_index=0, victim_index=0)

        self.victim_buttons = StealChangeButtons(self, "victim")
        self.stealer_buttons = StealChangeButtons(self, "stealer")
        self.steal_action_buttons = StealActionButtons(self)
        container = discord.ui.Container(
            self.victim_text,
            self.victim_buttons,
            discord.ui.Separator(visible=False),
            self.stealer_text,
            self.stealer_buttons,
            discord.ui.Separator(),
            self.probability_text,
            self.steal_action_buttons,
        )
        self.add_item(container)

    def update_carets(
        self, *, stealer_index: Optional[int] = None, victim_index: Optional[int] = None
    ):
        if victim_index is not None:
            self.victim_caret_index = victim_index

        if stealer_index is not None:
            self.stealer_caret_index = stealer_index

        self.victim_text.content = f"Victim: {''.join(char if index != self.victim_caret_index else f'**{char}**' for (index, char) in enumerate(discord.utils.escape_markdown(self.victim_name)))}"
        self.stealer_text.content = f"You: {discord.utils.escape_markdown(self.stealer_name[: self.stealer_caret_index])}**{self.victim_name[self.victim_caret_index]}**{discord.utils.escape_markdown(self.stealer_name[self.stealer_caret_index :])}"


async def init_game_for_guild(guild: discord.Guild):
    print(f"init for guild {guild.id}")
    game = NameStealGame()
    client.games[guild.id] = game

    # for member in guild.members:
    #     print(f"adding player {member}")
    #     game.add_player(member.id, member.display_name)


@client.tree.command()
async def steal(interaction: discord.Interaction, target: discord.Member):
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message("erm", ephemeral=True)
        return

    user = interaction.user
    if not isinstance(user, discord.Member):
        await interaction.response.send_message("erm", ephemeral=True)
        return

    await interaction.response.send_message(
        view=StealView(
            interaction.user.display_name, target.display_name, user, target
        ),
        ephemeral=True,
    )

    if guild.id not in client.games:
        await init_game_for_guild(guild)

    game = client.games[guild.id]

    game.maybe_add_player(interaction.user.id, interaction.user.display_name)
    game.maybe_add_player(target.id, target.display_name)


client.run(config["discord"]["token"])
