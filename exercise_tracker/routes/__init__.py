def register_blueprints(app):
    from ..levels.views import bp as levels_bp
    from .books import bp as books_bp
    from .chapters import bp as chapters_bp
    from .dashboard import bp as dashboard_bp
    from .exercises import bp as exercises_bp
    from .history import bp as history_bp
    from .random_picker import bp as random_picker_bp
    from .statistics import bp as statistics_bp
    from .subjects import bp as subjects_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(subjects_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(chapters_bp)
    app.register_blueprint(exercises_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(random_picker_bp)
    app.register_blueprint(statistics_bp)
    app.register_blueprint(levels_bp)
