from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass


class DomainError(Exception):
    """Базовий виняток предметної області."""


class ValidationError(DomainError):
    """Помилка валідації конкретного поля."""

    def __init__(self, field: str, message: str) -> None:
        super().__init__(message)
        self.field = field


class NotFoundError(DomainError):
    """Запитуваний рецепт не знайдено."""


class StorageError(DomainError):
    """Помилка сховища без технічних деталей про файли чи БД."""


@dataclass
class Recipe:
    code: str
    drug_name: str
    dosage_mg: float
    quantity: int


def parse_dosage(raw: object) -> float:
    text = str(raw).strip().replace(",", ".")
    try:
        value = float(text)
    except ValueError as e:
        raise ValidationError("dosage_mg", "дозування має бути числом") from e
    else:
        if value <= 0:
            raise ValidationError("dosage_mg", "дозування має бути більшим за 0")
        return value


def parse_quantity(raw: object) -> int:
    text = str(raw).strip()
    try:
        value = int(text)
    except ValueError as e:
        raise ValidationError("quantity", "кількість має бути цілим числом") from e
    else:
        if value < 0:
            raise ValidationError("quantity", "кількість не може бути від'ємною")
        return value


def parse_recipe(data: object) -> Recipe:
    if not isinstance(data, dict):
        raise ValidationError("body", "очікувався JSON-об'єкт")

    for field_name in ("code", "drug_name"):
        if not str(data.get(field_name, "")).strip():
            raise ValidationError(field_name, "поле не може бути порожнім")

    return Recipe(
        code=str(data["code"]).strip(),
        drug_name=str(data["drug_name"]).strip(),
        dosage_mg=parse_dosage(data.get("dosage_mg", "")),
        quantity=parse_quantity(data.get("quantity", "")),
    )


class RecipeRepository(ABC):
    """Вихідний порт (driven): контракт сховища, який оголошує ядро."""

    @abstractmethod
    def all(self) -> list[Recipe]:
        pass

    @abstractmethod
    def get(self, code: str) -> Recipe | None:
        pass

    @abstractmethod
    def add(self, recipe: Recipe) -> None:
        pass

    @abstractmethod
    def update(self, recipe: Recipe) -> None:
        pass

    @abstractmethod
    def remove(self, code: str) -> None:
        pass


class RecipeService:
    """Вхідний порт (driving): бізнес-сценарії реєстру рецептів."""

    def __init__(self, repo: RecipeRepository) -> None:
        self._repo = repo

    def list_all(self) -> list[Recipe]:
        return self._repo.all()

    def get(self, code: str) -> Recipe:
        recipe = self._repo.get(code)
        if recipe is None:
            raise NotFoundError(f"рецепт '{code}' не знайдено")
        return recipe

    def add(self, data: object) -> Recipe:
        recipe = parse_recipe(data)
        if self._repo.get(recipe.code) is not None:
            raise ValidationError("code", "рецепт із таким кодом уже існує")
        self._repo.add(recipe)
        return recipe

    def update(self, code: str, data: object) -> Recipe:
        if not isinstance(data, dict):
            raise ValidationError("body", "очікувався JSON-об'єкт")
        self.get(code)
        recipe = parse_recipe({**data, "code": code})
        self._repo.update(recipe)
        return recipe

    def patch(self, code: str, changes: object) -> Recipe:
        if not isinstance(changes, dict):
            raise ValidationError("body", "очікувався JSON-об'єкт")
        current = asdict(self.get(code))
        merged = {**current, **changes, "code": code}
        recipe = parse_recipe(merged)
        self._repo.update(recipe)
        return recipe

    def remove(self, code: str) -> None:
        self.get(code)
        self._repo.remove(code)