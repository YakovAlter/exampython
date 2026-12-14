from core import Recipe, RecipeRepository


class InMemoryRecipeRepository(RecipeRepository):
    """Сховище в пам'яті для швидких тестів без диска."""

    def __init__(self) -> None:
        self._items: dict[str, Recipe] = {}

    def all(self) -> list[Recipe]:
        return list(self._items.values())

    def get(self, code: str) -> Recipe | None:
        return self._items.get(code)

    def add(self, recipe: Recipe) -> None:
        self._items[recipe.code] = recipe

    def update(self, recipe: Recipe) -> None:
        self._items[recipe.code] = recipe

    def remove(self, code: str) -> None:
        self._items.pop(code, None)