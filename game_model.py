from __future__ import annotations

import math
import random
from typing import TypeAlias, Optional, Self
from datetime import datetime, timedelta, timezone

from errors import (
    InvalidLetterException,
    InvalidLetterToStealException,
    InvalidNameIndexException,
    InvalidTargetException,
    NameLengthOutOfRange,
    StealerOnCooldownException,
    UnknownPlayerException,
    VictimProtectedException,
)

PlayerId: TypeAlias = int


class Letter:
    letter: str

    def __init__(self, letter: str) -> None:
        self.letter = letter

    def __str__(self) -> str:
        return self.letter

    def __repr__(self) -> str:
        return f"Letter({repr(self.letter)})"

    @classmethod
    def new(cls, letter: str) -> Optional[Self]:
        if len(letter) != 1:
            return None

        return cls(letter)


class Player:
    id: PlayerId
    name: list[Letter]

    protection_expires_at: Optional[datetime]
    steal_cooldown_expires_at: Optional[datetime]

    def __init__(self, id: PlayerId, name: str) -> None:
        self.id = id
        self.name = []

        for letter in name:
            letter = Letter.new(letter)

            if letter is None:
                raise InvalidLetterException

            self.name.append(letter)

        self.steal_cooldown_expires_at = None
        self.protection_expires_at = None


class NameStealGame:
    players: dict[PlayerId, Player]

    steal_protection_time: timedelta
    steal_cooldown_time: timedelta

    max_name_length = 32
    min_name_length = 1

    rng: random.Random

    def __init__(self) -> None:
        self.players = {}

        self.steal_protection_time = timedelta(minutes=5)
        self.steal_cooldown_time = timedelta(minutes=1)

        self.rng = random.Random()

        pass

    def maybe_add_player(self, id: PlayerId, name: str):
        if id not in self.players:
            self.add_player(id, name)

    def add_player(self, id: PlayerId, name: str):
        self.players[id] = Player(id, name)

    @staticmethod
    def calculate_probability(stealer_name: str, victim_name: str) -> float:
        return max(
            min(
                (
                    (
                        math.e
                        ** (
                            0.1
                            * len([letter for letter in victim_name if letter != " "])
                        )
                        / 2
                    )
                    * (
                        math.e
                        ** (
                            -0.1
                            * len([letter for letter in stealer_name if letter != " "])
                        )
                        / 2
                    )
                ),
                1,
            ),
            0,
        )

    def try_steal_letter(
        self,
        stealer_id: PlayerId,
        victim_id: PlayerId,
        steal_from_letter_index: int,
        palce_stolen_after_index: int,
    ) -> bool:
        if stealer_id == victim_id:
            raise InvalidTargetException

        stealer_player = self.players.get(stealer_id)
        victim_player = self.players.get(victim_id)

        # check players exist
        if stealer_player is None:
            raise UnknownPlayerException(stealer_id)

        if victim_player is None:
            raise UnknownPlayerException(victim_id)

        now = datetime.now(timezone.utc)

        # check cooldowns
        if (
            stealer_player.steal_cooldown_expires_at is not None
            and stealer_player.steal_cooldown_expires_at > now
        ):
            raise StealerOnCooldownException(stealer_id)

        if (
            victim_player.protection_expires_at is not None
            and victim_player.protection_expires_at > now
        ):
            raise VictimProtectedException(victim_id)

        # check indexes are valid within names
        if (
            steal_from_letter_index >= len(victim_player.name)
            or steal_from_letter_index < 0
        ):
            raise InvalidNameIndexException(victim_player.name)

        if (
            palce_stolen_after_index >= len(stealer_player.name)
            or palce_stolen_after_index < 0
        ):
            raise InvalidNameIndexException(stealer_player.name)

        # check names are not going to become too short/long
        if (
            len(stealer_player.name) + 1 > self.max_name_length
            or len(victim_player.name) - 1 < self.min_name_length
        ):
            raise NameLengthOutOfRange()

        if victim_player.name[steal_from_letter_index].letter == " ":
            raise InvalidLetterToStealException("cannot steal whitespace")

        success_chance = self.calculate_probability(
            "".join(letter.letter for letter in stealer_player.name),
            "".join(letter.letter for letter in victim_player.name),
        )

        stealer_player.steal_cooldown_expires_at = (
            datetime.now(timezone.utc) + self.steal_cooldown_time
        )

        if success_chance < self.rng.random():
            return False

        stolen_letter = victim_player.name.pop(steal_from_letter_index)
        stealer_player.name.insert(palce_stolen_after_index, stolen_letter)

        victim_player.protection_expires_at = (
            datetime.now(timezone.utc) + self.steal_protection_time
        )

        return True

    def get_name(self, player_id: PlayerId) -> str:
        return "".join(letter.letter for letter in self.players[player_id].name)

    def get_steal_cooldown(self, player_id: PlayerId) -> Optional[datetime]:
        player = self.players.get(player_id)

        if player is None:
            return None

        return player.steal_cooldown_expires_at

    def get_protection_expires(self, player_id: PlayerId) -> Optional[datetime]:
        player = self.players.get(player_id)

        if player is None:
            return None

        return player.protection_expires_at
