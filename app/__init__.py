# app/__init__.py
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
import os

from app.models import User

db = SQLAlchemy()
migrate = Migrate()

login_manager = LoginManager()
login_manager.login_view = 'main.login'
login_manager.login_message = 'Silakan login untuk mengakses halaman ini.'

def create_app():
    app = Flask(__name__)
    # Konfigurasi
    app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(
        os.path.abspath(os.path.dirname(__file__)), '../instance/database.db'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Inisialisasi ekstensi
    db.init_app(app)
    migrate.init_app(app, db)
    
    # Import dan registrasi routes
    from . import routes
    app.register_blueprint(routes.bp)
    
    login_manager.init_app(app)
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    return app