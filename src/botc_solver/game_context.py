import itertools
import typing

from z3 import ExprRef


class GameElement:
    def constraints(self) -> list[ExprRef]:
        return []

    def effects_for[T](self, effect_type: type[T]) -> list[T]:
        if isinstance(self, effect_type):
            return [self]

        return []


class GameContext:
    _elements: dict[type, typing.Any]
    _sealed: bool

    def __init__(self):
        self._elements = {}
        self._sealed = False

    def seal(self):
        self._sealed = True

    def add_element[T: GameElement](self, element_type: type[T], element: T):
        if self._sealed:
            raise RuntimeError("Cannot add element after the context has been sealed")

        if not issubclass(element_type, GameElement):
            raise ValueError(f"Expected element type to be a subclass of GameElement, but got: {element_type.__name__}")

        if not isinstance(element, element_type):
            raise ValueError(f"Expected element to be {element_type.__name__}, but got: {element!r}")

        if element_type in self._elements:
            raise ValueError(f"Cannot reset element for {element_type.__name__}")

        self._elements[element_type] = element

    def make_element[T: GameElement](self, element_type: type[T], **kwargs):
        # ty: ignore[unknown-argument]; we want to throw if element_type lacks a game_ctx constructor parameter
        return self.add_element(element_type, element_type(game_ctx=self, **kwargs))

    def __getitem__[T: GameElement](self, element_type: type[T]) -> T:
        element = self._elements[element_type]
        assert isinstance(element, element_type)

        return element

    def all_effects_for[T](self, effect_class: type[T]) -> list[T]:
        if not self._sealed:
            raise RuntimeError("Cannot iterate effects before the context has been sealed")

        return list(
            itertools.chain.from_iterable(element.effects_for(effect_class) for element in self._elements.values())
        )

    def constraints(self) -> list[ExprRef]:
        if not self._sealed:
            raise RuntimeError("Cannot get constraints before the context has been sealed")

        return list(itertools.chain.from_iterable(element.constraints() for element in self._elements.values()))
