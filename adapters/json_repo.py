import json
import logging
import os
from dataclasses import asdict
from pathlib import Path

from core import Recipe, RecipeRepository, StorageError, ValidationError, parse_recipe

logger = logging.getLogger(__name__)


class JsonRecipeRepository(RecipeRepository):
    """Файловий вихідний адаптер із перетворенням технічних помилок у StorageError."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._items: dict[str, Recipe] = {}
        self._load()

    def _load(self) -> None:
        raw_data = None
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
        except FileNotFoundError:
            logger.warning("Файл %s не знайдено — старт із порожнім реєстром", self._path)
            self._items = {}
        except (OSError, json.JSONDecodeError) as e:
            logger.error("Помилка читання сховища %s: %s", self._path, e)
            raise StorageError(f"Не вдалося прочитати файл {self._path}") from e
        else:
            if not isinstance(raw_data, list):
                logger.error("Некоректна структура JSON у %s: очікувався список", self._path)
                raise StorageError("Некоректна структура файлу сховища")

            for idx, row in enumerate(raw_data, start=1):
                try:
                    recipe = parse_recipe(row)
                except ValidationError as e:
                    logger.warning("Запис #%d у %s пропущено (%s: %s)", idx, self._path, e.field, e)
                else:
                    self._items[recipe.code] = recipe
        finally:
            logger.info("Ініціалізацію сховища %s завершено (записів: %d)", self._path, len(self._items))

    def _save(self) -> None:
        tmp_path = self._path.with_suffix(self._path.suffix + ".tmp")
        payload = [asdict(r) for r in self._items.values()]
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except OSError as e:
            logger.error("Помилка запису у тимчасовий файл %s: %s", tmp_path, e)
            raise StorageError(f"Не вдалося зберегти файл {self._path}") from e
        else:
            try:
                os.replace(tmp_path, self._path)
            except OSError as e:
                logger.error("Помилка заміни файлу %s: %s", self._path, e)
                raise StorageError(f"Не вдалося оновити файл {self._path}") from e
        finally:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)

    def all(self) -> list[Recipe]:
        return list(self._items.values())

    def get(self, code: str) -> Recipe | None:
        return self._items.get(code)

    def add(self, recipe: Recipe) -> None:
        self._items[recipe.code] = recipe
        self._save()

    def update(self, recipe: Recipe) -> None:
        self._items[recipe.code] = recipe
        self._save()

    def remove(self, code: str) -> None:
        self._items.pop(code, None)
        self._save()