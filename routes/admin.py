from flask import Blueprint, render_template, session, redirect, url_for, request
from extensions import db
from models import User, PetReport, Match, AdoptionListing

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        user = User.query.get(session['user_id'])
        if not user or user.role != 'admin':
            return 'Access denied', 403
        return f(*args, **kwargs)
    return decorated

@admin_bp.route('/admin')
@admin_required
def dashboard():
    stats = {
        'users': User.query.count(),
        'lost_reports': PetReport.query.filter_by(report_type='lost').count(),
        'found_reports': PetReport.query.filter_by(report_type='found').count(),
        'matches': Match.query.count(),
        'adoptions': AdoptionListing.query.count()
    }
    users = User.query.order_by(User.created_at.desc()).all()
    reports = PetReport.query.order_by(PetReport.created_at.desc()).all()
    listings = AdoptionListing.query.order_by(AdoptionListing.created_at.desc()).all()
    return render_template('admin.html', stats=stats, users=users, reports=reports, listings=listings)

@admin_bp.route('/admin/reports/<int:report_id>/delete', methods=['POST'])
@admin_required
def delete_report(report_id):
    report = PetReport.query.get_or_404(report_id)
    Match.query.filter(
        (Match.lost_report_id == report_id) | (Match.found_report_id == report_id)
    ).delete()
    db.session.delete(report)
    db.session.commit()
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def delete_user(user_id):
    if user_id == session['user_id']:
        return 'Cannot delete your own account', 400
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/admin/listings/<int:listing_id>/delete', methods=['POST'])
@admin_required
def delete_listing(listing_id):
    listing = AdoptionListing.query.get_or_404(listing_id)
    db.session.delete(listing)
    db.session.commit()
    return redirect(url_for('admin.dashboard'))