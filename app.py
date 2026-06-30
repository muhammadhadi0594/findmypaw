from flask import g
from flask import Flask
from extensions import db, bcrypt
from config import Config
import os

def inject_user():
    from flask import g, session
    if 'user_id' in session:
        from models import User
        g.current_user = User.query.get(session['user_id'])
    else:
        g.current_user = None

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    @app.context_processor
    def inject_current_user():
        from flask import g, session
        if 'user_id' in session:
            from models import User
            user = User.query.get(session['user_id'])
        else:
            user = None
        return dict(user=user)
    bcrypt.init_app(app)

    print("Loading AI models...")
    from tensorflow.keras.applications import MobileNetV2
    from ultralytics import YOLO
    app.mobilenet_model = MobileNetV2(weights='imagenet', include_top=False, pooling='avg')
    app.yolo_model = YOLO("yolov8n.pt")
    print("AI models loaded.")

    from routes.auth import auth_bp
    from routes.pets import pets_bp
    from routes.matching import matching_bp
    from routes.adoption import adoption_bp
    from routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(pets_bp)
    app.register_blueprint(matching_bp)
    app.register_blueprint(adoption_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        from models import User, PetReport, Match, AdoptionListing
        db.create_all()

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, use_reloader=False)