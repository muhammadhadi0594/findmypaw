from flask import Blueprint, render_template, session, redirect, url_for
from models import PetReport, Match

matching_bp = Blueprint('matching', __name__)

@matching_bp.route('/matches/<int:report_id>')
def match_results(report_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    report = PetReport.query.get_or_404(report_id)

    if report.report_type == 'lost':
        matches = Match.query.filter_by(lost_report_id=report_id).order_by(Match.similarity_score.desc()).all()
        matched_reports = [(m, PetReport.query.get(m.found_report_id)) for m in matches]
    else:
        matches = Match.query.filter_by(found_report_id=report_id).order_by(Match.similarity_score.desc()).all()
        matched_reports = [(m, PetReport.query.get(m.lost_report_id)) for m in matches]

    return render_template('match_results.html', report=report, matched_reports=matched_reports)