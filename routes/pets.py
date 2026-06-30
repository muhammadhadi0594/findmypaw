from flask import Blueprint, render_template, session, redirect, url_for, request, current_app
from extensions import db
from models import PetReport, Match
from werkzeug.utils import secure_filename
import os, uuid, numpy as np
from sklearn.metrics.pairwise import cosine_similarity

pets_bp = Blueprint("pets", __name__)

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_and_crop(image_path):
    from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
    from tensorflow.keras.preprocessing import image as keras_image
    from PIL import Image
    mobilenet_model = current_app.mobilenet_model
    yolo_model = current_app.yolo_model
    PET_CLASSES = {15, 16}
    results = yolo_model(image_path, verbose=False, conf=0.15)
    boxes = results[0].boxes
    best_box, best_conf = None, 0
    for box in boxes:
        cls_id = int(box.cls[0])
        conf = float(box.conf[0])
        if cls_id in PET_CLASSES and conf > best_conf:
            best_conf = conf
            best_box = box.xyxy[0].tolist()
    img = Image.open(image_path).convert("RGB")
    if best_box:
        x1, y1, x2, y2 = best_box
        w, h = x2 - x1, y2 - y1
        x1, y1 = max(0, x1 - w*0.1), max(0, y1 - h*0.1)
        x2, y2 = min(img.width, x2 + w*0.1), min(img.height, y2 + h*0.1)
        img = img.crop((x1, y1, x2, y2))
    img = img.resize((224, 224))
    img_array = keras_image.img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    img_array = preprocess_input(img_array)
    features = mobilenet_model.predict(img_array, verbose=0)
    return features.flatten()

def run_matching(new_report):
    threshold = current_app.config["SIMILARITY_THRESHOLD"]
    opposite_type = "found" if new_report.report_type == "lost" else "lost"
    candidates = PetReport.query.filter_by(report_type=opposite_type, status="active").filter(PetReport.feature_vector != None).all()
    new_vec = np.frombuffer(new_report.feature_vector, dtype=np.float32)
    matches_found = []
    for candidate in candidates:
        cand_vec = np.frombuffer(candidate.feature_vector, dtype=np.float32)
        score = cosine_similarity(new_vec.reshape(1,-1), cand_vec.reshape(1,-1))[0][0]
        if score >= threshold:
            lost_id = new_report.id if new_report.report_type == "lost" else candidate.id
            found_id = candidate.id if new_report.report_type == "lost" else new_report.id
            match = Match(lost_report_id=lost_id, found_report_id=found_id, similarity_score=float(score))
            db.session.add(match)
            matches_found.append((candidate, score))
    db.session.commit()
    return matches_found

@pets_bp.route("/")
@pets_bp.route("/dashboard")
@login_required
def dashboard():
    from models import User
    user = User.query.get(session["user_id"])
    return render_template("dashboard.html", user_name=session.get("user_name"), user=user)

@pets_bp.route("/pets/lost/new", methods=["GET", "POST"])
@login_required
def report_lost():
    if request.method == "POST":
        return handle_report("lost")
    return render_template("report_pet.html", report_type="lost")

@pets_bp.route("/pets/found/new", methods=["GET", "POST"])
@login_required
def report_found():
    if request.method == "POST":
        return handle_report("found")
    return render_template("report_pet.html", report_type="found")

def handle_report(report_type):
    file = request.files.get("image")
    if not file or not allowed_file(file.filename):
        return "Invalid image file", 400
    filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
    filepath = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)
    try:
        feature_vec = extract_and_crop(filepath)
        feature_bytes = feature_vec.astype(np.float32).tobytes()
    except Exception as e:
        print(f"Feature extraction failed: {e}")
        feature_bytes = None
    report = PetReport(
        user_id=session["user_id"],
        report_type=report_type,
        pet_name=request.form.get("pet_name"),
        species=request.form.get("species"),
        breed=request.form.get("breed"),
        color=request.form.get("color"),
        description=request.form.get("description"),
        location=request.form.get("location"),
        image_path=filename,
        feature_vector=feature_bytes
    )
    db.session.add(report)
    db.session.commit()
    if report.feature_vector:
        run_matching(report)
    return redirect(url_for("matching.match_results", report_id=report.id))

@pets_bp.route("/pets/lost")
@login_required
def list_lost():
    reports = PetReport.query.filter_by(report_type="lost", status="active").order_by(PetReport.created_at.desc()).all()
    return render_template("list_pets.html", reports=reports, report_type="lost")

@pets_bp.route("/pets/found")
@login_required
def list_found():
    reports = PetReport.query.filter_by(report_type="found", status="active").order_by(PetReport.created_at.desc()).all()
    return render_template("list_pets.html", reports=reports, report_type="found")

@pets_bp.route("/profile")
@login_required
def profile():
    from models import User
    user = User.query.get(session["user_id"])
    lost_reports = PetReport.query.filter_by(
        user_id=session["user_id"], report_type="lost"
    ).order_by(PetReport.created_at.desc()).all()
    found_reports = PetReport.query.filter_by(
        user_id=session["user_id"], report_type="found"
    ).order_by(PetReport.created_at.desc()).all()
    return render_template("profile.html", user=user,
                           lost_reports=lost_reports,
                           found_reports=found_reports)

@pets_bp.route("/pets/<int:report_id>/close", methods=["POST"])
@login_required
def close_report(report_id):
    report = PetReport.query.get_or_404(report_id)
    if report.user_id != session["user_id"]:
        return "Unauthorized", 403
    report.status = "closed"
    db.session.commit()
    return redirect(url_for("pets.profile"))
