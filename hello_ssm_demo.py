"""Safe HELLO SSM preview page using only clearly fictional demo content."""

from flask import Blueprint, render_template


def register_hello_ssm_demo_routes(app):
    """Register the isolated, database-free HELLO SSM demo page."""
    bp = Blueprint("hello_ssm_demo", __name__)

    @bp.get("/hello")
    def hello_ssm_demo():
        return render_template("hello-ssm/index.html")

    app.register_blueprint(bp)
