class BaseGameException(Exception): ...


class UnknownPlayerException(BaseGameException):
    player_id: int

    def __init__(self, player_id: int, *args: object) -> None:
        self.player_id = player_id

        super().__init__(f"unknown player id {player_id}", player_id, *args)

    def __str__(self) -> str:
        return super().__str__()


class InvalidLetterException(BaseGameException):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


class StealerOnCooldownException(BaseGameException):
    player_id: int

    def __init__(self, player_id: int, *args: object) -> None:
        self.player_id = player_id

        super().__init__(f"{player_id} is on cooldown", player_id, *args)

    def __str__(self) -> str:
        return super().__str__()


class VictimProtectedException(BaseGameException):
    player_id: int

    def __init__(self, player_id: int, *args: object) -> None:
        self.player_id = player_id

        super().__init__(f"{player_id} is protected", player_id, *args)

    def __str__(self) -> str:
        return super().__str__()


class InvalidNameIndexException(BaseGameException):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


class NameLengthOutOfRange(BaseGameException):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


class InvalidTargetException(BaseGameException):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


class InvalidLetterToStealException(BaseGameException):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)
