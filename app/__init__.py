# app/__init__.py
from flask import Flask
import os

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'dev-key-change-later'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(
        os.path.abspath(os.path.dirname(__file__)), '../instance/database.db'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    return app