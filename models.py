from extensions import db
from datetime import datetime

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum('user', 'admin'), default='user')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reports = db.relationship('PetReport', backref='owner', lazy=True)

class PetReport(db.Model):
    __tablename__ = 'pet_reports'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    report_type = db.Column(db.Enum('lost', 'found'), nullable=False)
    pet_name = db.Column(db.String(100))
    species = db.Column(db.String(50))
    breed = db.Column(db.String(100))
    color = db.Column(db.String(100))
    description = db.Column(db.Text)
    location = db.Column(db.String(255))
    image_path = db.Column(db.String(255), nullable=False)
    feature_vector = db.Column(db.LargeBinary)
    status = db.Column(db.Enum('active', 'matched', 'closed'), default='active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Match(db.Model):
    __tablename__ = 'matches'
    id = db.Column(db.Integer, primary_key=True)
    lost_report_id = db.Column(db.Integer, db.ForeignKey('pet_reports.id'), nullable=False)
    found_report_id = db.Column(db.Integer, db.ForeignKey('pet_reports.id'), nullable=False)
    similarity_score = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class AdoptionListing(db.Model):
    __tablename__ = 'adoption_listings'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    pet_name = db.Column(db.String(100))
    species = db.Column(db.String(50))
    breed = db.Column(db.String(100))
    age = db.Column(db.String(50))
    description = db.Column(db.Text)
    image_path = db.Column(db.String(255))
    status = db.Column(db.Enum('available', 'adopted'), default='available')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
