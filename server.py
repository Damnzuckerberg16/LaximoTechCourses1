import json
import mimetypes
import os
import pathlib
import re
import smtplib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from email.message import EmailMessage
from urllib.parse import unquote, urlparse

from pymongo import MongoClient

ROOT = pathlib.Path(__file__).parent.resolve()


def load_env_file():
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env_file()

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "5600"))
MONGODB_URI = os.environ.get("MONGODB_URI", "mongodb://127.0.0.1:27017")
DB_NAME = os.environ.get("MONGODB_DB", "laximotech_lms")
SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
SMTP_FROM = os.environ.get("SMTP_FROM", SMTP_USER or "hello@laximotech.ai")

client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=2500)
db = client[DB_NAME]


SUBJECTS = {
    "ai": {
        "title": "AI Fundamentals",
        "badge": "Category",
        "text": "Master the core concepts of Artificial Intelligence and build a rigorous foundation for your career.",
        "image": "assets/course-ai.png",
    },
    "data": {
        "title": "Data Science",
        "badge": "Analytics Track",
        "text": "Turn messy data into decisions with Python, statistics, dashboards, and business case studies.",
        "image": "assets/course-data.png",
    },
    "ml": {
        "title": "Machine Learning",
        "badge": "Specialized Domain",
        "text": "Master predictive modeling, supervised learning, deep learning, and deployment workflows.",
        "image": "assets/course-ml.png",
    },
    "nlp": {
        "title": "Natural Language Processing",
        "badge": "Language AI",
        "text": "Build text classifiers, sentiment analyzers, retrieval tools, and chatbot foundations.",
        "image": "assets/course-nlp.png",
    },
    "vision": {
        "title": "Computer Vision",
        "badge": "Academic Excellence",
        "text": "Explore image processing, detection, segmentation, and neural vision architectures.",
        "image": "assets/course-vision.png",
    },
}


STARTER_COURSES = [
    ["c-ai-1", "Intro to Neural Networks", "ai", "Neural Architectures", "Beginner", 8.5, 4.9, "Popular", "assets/course-ai.png", "Understand perceptrons, backpropagation, activation functions, and the math behind modern AI systems."],
    ["c-ai-2", "History of AI", "ai", "Evolution and Theory", "Beginner", 4, 4.7, "", "assets/course-retro.png", "Explore AI from the Turing test to generative models, expert systems, and the modern LLM era."],
    ["c-ai-3", "Ethics in AI", "ai", "Social Impact", "Beginner", 12, 5.0, "New", "assets/course-ethics.png", "Study bias, transparency, safety, responsible deployment, and governance for autonomous systems."],
    ["c-data-1", "Data Science with Python", "data", "Analytics", "Beginner", 48, 4.8, "Popular", "assets/course-data.png", "Clean data, analyze trends, build visualizations, and ship a capstone dashboard using Pandas and NumPy."],
    ["c-data-2", "Linear Algebra for AI", "data", "Mathematics", "Intermediate", 8, 4.6, "", "assets/course-math.png", "Vectors, matrices, transformations, eigenvalues, and the math language used across machine learning."],
    ["c-ml-1", "Deep Learning Specialization", "ml", "Advanced Specialization", "Advanced", 16, 4.9, "Popular", "assets/course-ml.png", "Master CNNs, RNNs, transformers, optimizers, and model training workflows using PyTorch and TensorFlow."],
    ["c-ml-2", "Supervised Learning", "ml", "Algorithms", "Intermediate", 64, 4.8, "", "assets/course-supervised.png", "Regression, classification, support vector machines, trees, metrics, and practical evaluation habits."],
    ["c-ml-3", "Reinforcement Learning", "ml", "Decision Systems", "Advanced", 42, 4.7, "", "assets/course-robot.png", "Implement Q-learning and policy gradients for autonomous decision-making agents and simulations."],
    ["c-nlp-1", "Natural Language Processing", "nlp", "AI Systems", "Intermediate", 12, 4.8, "", "assets/course-nlp.png", "Tokenization, embeddings, transformers, retrieval, sentiment analysis, and chatbot project workflows."],
    ["c-vision-1", "Image Recognition", "vision", "Computer Vision", "Intermediate", 12.5, 4.9, "New", "assets/course-vision.png", "Build classification models that distinguish image categories with practical accuracy and clean validation."],
    ["c-vision-2", "Object Detection and Segmentation", "vision", "Core Specialization", "Advanced", 42, 4.9, "Popular", "assets/course-detection.png", "Master YOLO, Faster R-CNN, and Mask R-CNN for robotics and inspection workflows."],
    ["c-vision-3", "Generative Adversarial Networks", "vision", "Research Lab", "Advanced", 18, 4.8, "", "assets/course-gan.png", "Create new data from scratch with DCGANs, CycleGANs, and StyleGAN for creative AI applications."],
]


def starter_course(row):
    keys = ["id", "title", "subject", "category", "level", "duration", "rating", "tag", "image", "summary"]
    course = dict(zip(keys, row))
    course["lessons"] = ["Foundation", "Core Concepts", "Hands-on Lab", "Quiz", "Final Project"]
    return course


def ensure_db():
    client.admin.command("ping")
    if db.courses.count_documents({}) == 0:
        db.courses.insert_many([starter_course(row) for row in STARTER_COURSES])
    if db.users.count_documents({}) == 0:
        db.users.insert_many(
            [
                {"id": "student", "password": "student123", "name": "Alex Student", "role": "student", "xp": 0, "streak": 0},
                {"id": "admin", "password": "admin123", "name": "Admin User", "role": "admin", "xp": 0, "streak": 0},
            ]
        )
    db.users.update_one({"id": "student", "password": {"$exists": False}}, {"$set": {"password": "student123"}})
    db.users.update_one({"id": "admin", "password": {"$exists": False}}, {"$set": {"password": "admin123"}})
    if db.enrollments.count_documents({}) == 0:
        db.enrollments.insert_many(
            [
                {"userId": "student", "courseId": "c-ai-1", "progress": 40, "completedLessons": 2},
                {"userId": "student", "courseId": "c-data-1", "progress": 20, "completedLessons": 1},
            ]
        )
    db.meta.update_one({"id": "session"}, {"$setOnInsert": {"id": "session", "userId": None}}, upsert=True)


def clean(doc):
    if isinstance(doc, list):
        return [clean(item) for item in doc]
    if isinstance(doc, dict):
        return {key: clean(value) for key, value in doc.items() if key != "_id"}
    return doc


def get_state():
    ensure_db()
    session = db.meta.find_one({"id": "session"}) or {"userId": None}
    return {
        "subjects": SUBJECTS,
        "courses": clean(list(db.courses.find({}).sort("id", 1))),
        "users": clean(list(db.users.find({}).sort("id", 1))),
        "enrollments": clean(list(db.enrollments.find({}).sort("courseId", 1))),
        "session": session.get("userId"),
    }


def send_welcome_email(user):
    subject = "Welcome to laximotech.ai"
    body = (
        f"Hi {user['name']},\n\n"
        "Welcome to laximotech.ai. Your student account is ready.\n\n"
        f"User ID: {user['id']}\n\n"
        "You can now sign in, enroll in courses, track progress, earn XP, and unlock certificates.\n\n"
        "Regards,\n"
        "LaximoTech Team"
    )
    mail_doc = {
        "to": user["email"],
        "subject": subject,
        "body": body,
        "status": "queued",
    }
    if not SMTP_HOST or not SMTP_USER or not SMTP_PASSWORD:
        mail_doc["status"] = "not_sent_missing_smtp"
        db.mail_outbox.insert_one(mail_doc)
        return False

    message = EmailMessage()
    message["From"] = SMTP_FROM
    message["To"] = user["email"]
    message["Subject"] = subject
    message.set_content(body)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=12) as smtp:
        smtp.starttls()
        smtp.login(SMTP_USER, SMTP_PASSWORD)
        smtp.send_message(message)
    mail_doc["status"] = "sent"
    db.mail_outbox.insert_one(mail_doc)
    return True


def read_json(handler):
    length = int(handler.headers.get("Content-Length", "0") or "0")
    if not length:
        return {}
    return json.loads(handler.rfile.read(length).decode("utf-8"))


def json_response(handler, payload, status=200):
    body = json.dumps(clean(payload)).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def error_response(handler, message, status=400):
    json_response(handler, {"error": message}, status)


def safe_static_path(path):
    parsed = unquote(urlparse(path).path)
    if parsed == "/":
        parsed = "/index.html"
    target = (ROOT / parsed.lstrip("/")).resolve()
    if ROOT not in target.parents and target != ROOT:
        return None
    return target


class LaximoHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))

    def do_GET(self):
        if self.path.startswith("/api/state"):
            try:
                json_response(self, get_state())
            except Exception as exc:
                error_response(self, f"MongoDB unavailable: {exc}", 503)
            return

        target = safe_static_path(self.path)
        if not target or not target.exists() or not target.is_file():
            self.send_error(404)
            return
        content = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(str(target))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        try:
            data = read_json(self)
            path = urlparse(self.path).path
            ensure_db()

            if path == "/api/login":
                user_id = str(data.get("id", "")).strip()
                password = str(data.get("password", ""))
                user = db.users.find_one({"id": user_id, "password": password})
                if not user:
                    return error_response(self, "Invalid ID or password", 401)
                db.meta.update_one({"id": "session"}, {"$set": {"userId": user["id"]}}, upsert=True)
                return json_response(self, get_state())

            if path == "/api/signup":
                user_id = str(data.get("id", "")).strip()
                password = str(data.get("password", ""))
                name = str(data.get("name", "")).strip()
                email = str(data.get("email", "")).strip().lower()
                if len(user_id) < 3:
                    return error_response(self, "User ID must be at least 3 characters")
                if len(password) < 6:
                    return error_response(self, "Password must be at least 6 characters")
                if not name:
                    return error_response(self, "Full name is required")
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
                    return error_response(self, "Valid email ID is required")
                if db.users.find_one({"id": user_id}):
                    return error_response(self, "That user ID is already taken", 409)
                if db.users.find_one({"email": email}):
                    return error_response(self, "That email ID is already registered", 409)
                user = {
                    "id": user_id,
                    "email": email,
                    "password": password,
                    "name": name,
                    "role": "student",
                    "xp": 0,
                    "streak": 0,
                }
                db.users.insert_one(user)
                try:
                    send_welcome_email(user)
                except Exception as exc:
                    db.mail_outbox.insert_one(
                        {
                            "to": email,
                            "subject": "Welcome to laximotech.ai",
                            "body": f"Welcome email failed: {exc}",
                            "status": "send_failed",
                        }
                    )
                db.meta.update_one({"id": "session"}, {"$set": {"userId": user_id}}, upsert=True)
                return json_response(self, get_state(), 201)

            if path == "/api/logout":
                db.meta.update_one({"id": "session"}, {"$set": {"userId": None}}, upsert=True)
                return json_response(self, get_state())

            if path == "/api/reset":
                db.courses.delete_many({})
                db.users.delete_many({})
                db.enrollments.delete_many({})
                db.meta.delete_many({})
                ensure_db()
                return json_response(self, get_state())

            if path == "/api/enroll":
                user_id = data.get("userId")
                course_id = data.get("courseId")
                if not db.users.find_one({"id": user_id, "role": "student"}):
                    return error_response(self, "Student login required", 403)
                if not db.courses.find_one({"id": course_id}):
                    return error_response(self, "Course not found", 404)
                db.enrollments.update_one(
                    {"userId": user_id, "courseId": course_id},
                    {"$setOnInsert": {"userId": user_id, "courseId": course_id, "progress": 0, "completedLessons": 0}},
                    upsert=True,
                )
                db.users.update_one({"id": user_id}, {"$inc": {"xp": 30}})
                return json_response(self, get_state())

            if path == "/api/complete-lesson":
                user_id = data.get("userId")
                course_id = data.get("courseId")
                enrollment = db.enrollments.find_one({"userId": user_id, "courseId": course_id})
                course = db.courses.find_one({"id": course_id})
                if not enrollment or not course:
                    return error_response(self, "Enrollment not found", 404)
                total = max(1, len(course.get("lessons", [])))
                completed = min(total, int(enrollment.get("completedLessons", 0)) + 1)
                progress = round((completed / total) * 100)
                db.enrollments.update_one(
                    {"userId": user_id, "courseId": course_id},
                    {"$set": {"completedLessons": completed, "progress": progress}},
                )
                db.users.update_one({"id": user_id}, {"$inc": {"xp": 200 if progress >= 100 else 50, "streak": 1}})
                return json_response(self, get_state())

            if path == "/api/courses":
                title = str(data.get("title", "")).strip()
                subject = data.get("subject", "ai")
                if not title:
                    return error_response(self, "Course title is required")
                course = {
                    "id": "custom-" + re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"),
                    "title": title,
                    "subject": subject,
                    "category": "Admin Added",
                    "level": data.get("level", "Beginner"),
                    "duration": float(data.get("duration", 12)),
                    "rating": 4.8,
                    "tag": "New",
                    "image": SUBJECTS.get(subject, SUBJECTS["ai"])["image"],
                    "summary": data.get("summary", ""),
                    "lessons": ["Introduction", "Core Lesson", "Practice", "Quiz", "Project"],
                }
                db.courses.update_one({"id": course["id"]}, {"$set": course}, upsert=True)
                return json_response(self, get_state())

            return error_response(self, "Unknown endpoint", 404)
        except Exception as exc:
            error_response(self, f"MongoDB/API error: {exc}", 500)

    def do_PATCH(self):
        try:
            data = read_json(self)
            path = urlparse(self.path).path
            ensure_db()
            if path == "/api/progress":
                user_id = data.get("userId")
                course_id = data.get("courseId")
                progress = max(0, min(100, int(data.get("progress", 0))))
                course = db.courses.find_one({"id": course_id})
                if not course:
                    return error_response(self, "Course not found", 404)
                completed = round((progress / 100) * len(course.get("lessons", [])))
                db.enrollments.update_one(
                    {"userId": user_id, "courseId": course_id},
                    {"$set": {"progress": progress, "completedLessons": completed}},
                    upsert=True,
                )
                return json_response(self, get_state())
            return error_response(self, "Unknown endpoint", 404)
        except Exception as exc:
            error_response(self, f"MongoDB/API error: {exc}", 500)

    def do_DELETE(self):
        try:
            path = urlparse(self.path).path
            ensure_db()
            match = re.fullmatch(r"/api/courses/([^/]+)", path)
            if not match:
                return error_response(self, "Unknown endpoint", 404)
            course_id = match.group(1)
            db.courses.delete_one({"id": course_id})
            db.enrollments.delete_many({"courseId": course_id})
            return json_response(self, get_state())
        except Exception as exc:
            error_response(self, f"MongoDB/API error: {exc}", 500)


if __name__ == "__main__":
    print(f"Serving laximotech.ai at http://{HOST}:{PORT}/")
    print(f"MongoDB: {MONGODB_URI} / {DB_NAME}")
    ThreadingHTTPServer((HOST, PORT), LaximoHandler).serve_forever()
