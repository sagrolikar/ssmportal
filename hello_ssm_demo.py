"""Password-gated HELLO SSM page backed by existing portal records."""

from flask import Blueprint, render_template


def register_hello_ssm_demo_routes(app):
    """Register the isolated HELLO SSM conversation page."""
    bp = Blueprint("hello_ssm_demo", __name__)

    @bp.get("/hello")
    def hello_ssm_demo():
        return render_template("hello-ssm/live.html")

    app.register_blueprint(bp)
