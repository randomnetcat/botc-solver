import abc
import typing

import z3

from botc_solver.context import GameConfig


class GameElement(abc.ABC):
    @abc.abstractmethod
    def constraints(self) -> z3.ExprRef: ...


class GameContext:
    _game_config: GameConfig
    _elements: dict[type, typing.Any]
    _constraints: z3.ExprRef

    def __init__(self, game_config: GameConfig):
        self._game_config = game_config
        self._elements = {}

    @property
    def game_config(self):
        return self._game_config

    def add_element[T: GameElement](self, element_type: type[T], element: T):
        if not issubclass(element_type, GameElement):
            raise ValueError(f"Expected element type to be a subclass of GameElement, but got: {element_type.__name__}")

        if not isinstance(element, element_type):
            raise ValueError(f"Expected element to be {element_type.__name__}, but got: {element!r}")

        if element_type in self._elements:
            raise ValueError(f"Cannot reset element for {element_type.__name__}")

        self._elements[element_type] = element
        self._constraints = z3.And(self._constraints, element.constraints())

    def __getitem__[T: GameElement](self, element_type: type[T]) -> T:
        element = self._elements[element_type]
        assert isinstance(element, element_type)

        return element

    def all_effects_for[T](self, base_class: type[T]) -> list[T]:
        """
        Search both GameElements and CharacterDescriptors for subclasses of the provided base class. This allows both
        types of thing to directly affect any subsystem.
        """
        return [
            *(e for t, e in self._elements.items() if issubclass(t, base_class)),
            *(d for d in self.game_config.character_descriptors if isinstance(d, base_class)),
        ]

    def constraints(self) -> z3.ExprRef:
        return self._constraints
