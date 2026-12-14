import logging
from dataclasses import asdict

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from core import NotFoundError, RecipeRepository, RecipeService, StorageError, ValidationError

logger = logging.getLogger(__name__)


def create_app(repo: RecipeRepository) -> Flask:
    """Фабрика Flask-застосунку (вхідний адаптер над ядром)."""
    service = RecipeService(repo)
    app = Flask(__name__)
    app.json.ensure_ascii = False

    # --- CRUD маршрути ---

    @app.get("/recipes")
    def list_recipes():
        return jsonify([asdict(r) for r in service.list_all()]), 200

    @app.get("/recipes/<code>")
    def get_recipe(code: str):
        return jsonify(asdict(service.get(code))), 200

    @app.post("/recipes")
    def create_recipe():
        recipe = service.add(request.get_json())
        return jsonify(asdict(recipe)), 201

    @app.put("/recipes/<code>")
    def update_recipe(code: str):
        recipe = service.update(code, request.get_json())
        return jsonify(asdict(recipe)), 200

    @app.patch("/recipes/<code>")
    def patch_recipe(code: str):
        recipe = service.patch(code, request.get_json())
        return jsonify(asdict(recipe)), 200

    @app.delete("/recipes/<code>")
    def delete_recipe(code: str):
        service.remove(code)
        return "", 204

    # --- Централізована обробка помилок на межі HTTP-адаптера ---

    @app.errorhandler(ValidationError)
    def handle_validation_error(e: ValidationError):
        logger.warning("Помилка валідації (%s): %s", e.field, e)
        return jsonify({"field": e.field, "error": str(e)}), 400

    @app.errorhandler(NotFoundError)
    def handle_not_found(e: NotFoundError):
        logger.warning("Ресурс не знайдено: %s", e)
        return jsonify({"error": str(e)}), 404

    @app.errorhandler(StorageError)
    def handle_storage_error(e: StorageError):
        logger.error("Збій сховища: %s", e, exc_info=True)
        return jsonify({"error": "Сховище тимчасово недоступне"}), 503

    @app.errorhandler(HTTPException)
    def handle_http_exception(e: HTTPException):
        logger.warning("HTTP-помилка %s: %s", e.code, e.description)
        return jsonify({"error": e.description}), e.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(e: Exception):
        logger.exception("Неочікувана помилка сервера: %s", e)
        return jsonify({"error": "Внутрішня помилка сервера"}), 500

    return app