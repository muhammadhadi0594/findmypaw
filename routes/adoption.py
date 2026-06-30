from flask import Blueprint, render_template, session, redirect, url_for, request, current_app
from extensions import db
from models import AdoptionListing
from werkzeug.utils import secure_filename
import os, uuid

adoption_bp = Blueprint('adoption', __name__)

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@adoption_bp.route('/adoption')
@login_required
def list_adoptions():
    listings = AdoptionListing.query.filter_by(status='available').order_by(AdoptionListing.created_at.desc()).all()
    return render_template('adoption.html', listings=listings)

@adoption_bp.route('/adoption/new', methods=['GET', 'POST'])
@login_required
def new_adoption():
    if request.method == 'POST':
        file = request.files.get('image')
        filename = None
        if file and allowed_file(file.filename):
            filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
            file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))

        listing = AdoptionListing(
            user_id=session['user_id'],
            pet_name=request.form.get('pet_name'),
            species=request.form.get('species'),
            breed=request.form.get('breed'),
            age=request.form.get('age'),
            description=request.form.get('description'),
            image_path=filename
        )
        db.session.add(listing)
        db.session.commit()
        return redirect(url_for('adoption.list_adoptions'))

    return render_template('new_adoption.html')

@adoption_bp.route('/adoption/<int:listing_id>/adopt', methods=['POST'])
@login_required
def mark_adopted(listing_id):
    listing = AdoptionListing.query.get_or_404(listing_id)
    listing.status = 'adopted'
    db.session.commit()
    return redirect(url_for('adoption.list_adoptions'))