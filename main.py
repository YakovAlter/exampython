import logging

from adapters.flask_app import create_app
from adapters.json_repo import JsonRecipeRepository

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

if __name__ == "__main__":
    repo = JsonRecipeRepository("recipes.json")
    app = create_app(repo)
    app.run(debug=True)