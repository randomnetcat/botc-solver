import abc
import itertools
import typing

import z3


class GameElement(abc.ABC):
    @abc.abstractmethod
    def constraints(self) -> z3.ExprRef: ...

    def effects_for[T](self, effect_type: type[T]) -> list[T]:
        if isinstance(self, effect_type):
            return [self]

        return []


class GameContext:
    _elements: dict[type, typing.Any]
    _constraints: z3.ExprRef

    def __init__(self):
        self._elements = {}
        self._constraints = z3.BoolVal(True)

    def add_element[T: GameElement](self, element_type: type[T], element: T):
        if not issubclass(element_type, GameElement):
            raise ValueError(f"Expected element type to be a subclass of GameElement, but got: {element_type.__name__}")

        if not isinstance(element, element_type):
            raise ValueError(f"Expected element to be {element_type.__name__}, but got: {element!r}")

        if element_type in self._elements:
            raise ValueError(f"Cannot reset element for {element_type.__name__}")

        self._elements[element_type] = element
        self._constraints = z3.And(self._constraints, element.constraints())

    def make_element[T: GameElement](self, element_type: type[T], **kwargs):
        return self.add_element(element_type, element_type(game_ctx=self, **kwargs))

    def __getitem__[T: GameElement](self, element_type: type[T]) -> T:
        element = self._elements[element_type]
        assert isinstance(element, element_type)

        return element

    def all_effects_for[T](self, effect_class: type[T]) -> list[T]:
        return list(
            itertools.chain.from_iterable(element.effects_for(effect_class) for element in self._elements.values())
        )

    def constraints(self) -> z3.ExprRef:
        return self._constraints
