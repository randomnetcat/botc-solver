from z3 import *

from botc_solver.game_context import GameContext, GameElement


class TimeContext(GameElement):
    def __init__(self, game_ctx: GameContext, night_steps: int, day_steps: int):
        self.TimeSort = IntSort()
        self.night_steps = night_steps
        self.day_steps = day_steps

    def setup_time(self):
        return -1

    def night_start(self, night: int):
        if night < 1:
            raise ValueError(f"night must be at least 1: {night}")

        return (night - 1) * (self.night_steps + self.day_steps)

    def day_start(self, day: int):
        if day < 1:
            raise ValueError(f"day must be at least 1: {day}")

        return day * self.night_steps + (day - 1) * self.day_steps

    def constraints(self) -> ExprRef:
        return BoolVal(True)
