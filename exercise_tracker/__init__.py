from pathlib import Path

from flask import Flask, render_template
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine


db = SQLAlchemy()
migrate = Migrate()


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(connection, _record):
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_app(config_object="config.Config"):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)

    from .routes import register_blueprints
    from .levels.maintenance import register as register_practice
    from .services.import_service import register_cli

    register_blueprints(app)
    register_cli(app)
    register_practice(app)

    @app.errorhandler(413)
    def too_large(_error):
        return render_template(
            "error.html",
            message="The combined upload is too large. Each image must be 10 MB or smaller.",
        ), 413

    return app
