from flask import Flask, render_template, request, redirect, url_for, session, send_from_directory, abort
import sqlite3
import os
import uuid
from werkzeug.utils import secure_filename

try:
    from ddgs import DDGS
except ImportError:
    DDGS = None

try:
    from deep_translator import GoogleTranslator
except ImportError:
    GoogleTranslator = None

try:
    from bot import understand_question, get_bot_response, get_response_language
except ImportError:
    def get_response_language(question):
        text = question or ""
        if any(ch in text for ch in "मराठीशिष्यवृत्तीमिळेलकागदपत्रे"):
            return "mr"
        if any(ch in text for ch in "हिन्दीछात्रवृत्तिक्यादस्तावेज"):
            return "hi"
        return "en"

    def understand_question(question):
        text = (question or "").lower()
        if any(k in text for k in ("document", "documents", "कागदपत्र", "दस्तावेज")):
            return "documents"
        if any(k in text for k in ("deadline", "last date", "शेवटची तारीख", "अंतिम तारीख")):
            return "deadline"
        if any(k in text for k in ("amount", "किती पैसे", "रक्कम", "राशि")):
            return "amount"
        if any(k in text for k in ("income", "उत्पन्न", "आय")):
            return "income"
        if any(k in text for k in ("apply", "application", "अर्ज", "आवेदन")):
            return "application"
        if any(k in text for k in ("eligible", "eligibility", "पात्र", "शिष्यवृत्ती मिळेल")):
            return "eligibility"
        return "unknown"

    def get_bot_response(question):
        lang = get_response_language(question)
        intent = understand_question(question)
        answers = {
            "eligibility": {
                "en": "Scholarship eligibility depends on your marks, family income, category and scheme rules.",
                "mr": "शिष्यवृत्तीची पात्रता तुमचे गुण, कौटुंबिक उत्पन्न, प्रवर्ग आणि योजनेच्या नियमांवर अवलंबून असते.",
                "hi": "छात्रवृत्ति की पात्रता आपके अंक, परिवार की आय, श्रेणी और योजना के नियमों पर निर्भर करती है."
            },
            "documents": {
                "en": "Common documents include a marksheet and income certificate. Other documents depend on the scheme.",
                "mr": "सामान्यतः गुणपत्रिका आणि उत्पन्नाचा दाखला लागू शकतो. इतर कागदपत्रे योजनेनुसार बदलतात.",
                "hi": "आमतौर पर अंकपत्र और आय प्रमाणपत्र की आवश्यकता हो सकती है. अन्य दस्तावेज योजना पर निर्भर करते हैं."
            },
            "amount": {
                "en": "The scholarship amount depends on the scheme. Check the official scheme details for the exact amount.",
                "mr": "शिष्यवृत्तीची रक्कम योजनेनुसार वेगवेगळी असते. अचूक रक्कम अधिकृत योजनेच्या माहितीत तपासा.",
                "hi": "छात्रवृत्ति की राशि योजना के अनुसार अलग-अलग होती है. सही राशि के लिए आधिकारिक जानकारी देखें."
            },
            "deadline": {
                "en": "Please check the official scholarship portal for the latest application deadline.",
                "mr": "शिष्यवृत्ती अर्जाची शेवटची तारीख अधिकृत पोर्टलवर तपासा.",
                "hi": "छात्रवृत्ति आवेदन की अंतिम तारीख आधिकारिक पोर्टल पर देखें."
            },
            "application": {
                "en": "Open your scholarship dashboard, check your eligibility and select Apply.",
                "mr": "तुमचे शिष्यवृत्ती डॅशबोर्ड उघडा, पात्रता तपासा आणि Apply हा पर्याय निवडा.",
                "hi": "अपना छात्रवृत्ति डैशबोर्ड खोलें, पात्रता जाँचें और Apply विकल्प चुनें."
            },
            "income": {
                "en": "The family income limit depends on the scholarship scheme. Check the official eligibility rules.",
                "mr": "कौटुंबिक उत्पन्नाची मर्यादा शिष्यवृत्तीच्या योजनेनुसार ठरते. अधिकृत पात्रता नियम तपासा.",
                "hi": "परिवार की आय सीमा छात्रवृत्ति योजना पर निर्भर करती है. आधिकारिक पात्रता नियम देखें."
            },
            "unknown": {
                "en": "Ask about scholarship eligibility, documents, amount, deadline, application or family income.",
                "mr": "शिष्यवृत्तीची पात्रता, कागदपत्रे, रक्कम, शेवटची तारीख, अर्ज किंवा कौटुंबिक उत्पन्नाबद्दल विचारा.",
                "hi": "छात्रवृत्ति की पात्रता, दस्तावेज, राशि, अंतिम तारीख, आवेदन या परिवार की आय के बारे में पूछें."
            }
        }
        return answers.get(intent, answers["unknown"]).get(lang, answers["unknown"]["en"])

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "intelligent-scholarship-secret-key")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # Maximum upload size: 10 MB

ALLOWED_DOCUMENT_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}
ALLOWED_DOCUMENT_TYPES = {
    "Marksheet", "Income Certificate", "Caste Certificate",
    "Caste Validity Certificate", "Bonafide Certificate",
    "College ID Card", "Passport-size Photo", "Signature",
    "Domicile Certificate"
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "scholarship_prn.db")


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create required tables and add newer student columns to older databases."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            prn TEXT UNIQUE NOT NULL,
            email TEXT,
            course TEXT,
            percentage REAL DEFAULT 0,
            income REAL DEFAULT 0,
            category TEXT,
            mobile TEXT,
            gender TEXT,
            dob TEXT,
            college TEXT,
            branch TEXT,
            year TEXT,
            semester TEXT,
            city TEXT,
            district TEXT,
            state TEXT,
            pincode TEXT,
            photo TEXT
        )
    """)

    # Add missing fields when the database was created by an older version.
    existing_columns = {
        row["name"] for row in cursor.execute("PRAGMA table_info(students)").fetchall()
    }
    student_columns = {
        "email": "TEXT",
        "course": "TEXT",
        "percentage": "REAL DEFAULT 0",
        "income": "REAL DEFAULT 0",
        "category": "TEXT",
        "mobile": "TEXT",
        "gender": "TEXT",
        "dob": "TEXT",
        "college": "TEXT",
        "branch": "TEXT",
        "year": "TEXT",
        "semester": "TEXT",
        "city": "TEXT",
        "district": "TEXT",
        "state": "TEXT",
        "pincode": "TEXT",
        "photo": "TEXT"
    }
    for column, definition in student_columns.items():
        if column not in existing_columns:
            cursor.execute(f"ALTER TABLE students ADD COLUMN {column} {definition}")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scholarships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            percentage REAL DEFAULT 0,
            income REAL DEFAULT 0,
            category TEXT DEFAULT 'All',
            amount REAL DEFAULT 0,
            benefit_details TEXT DEFAULT ''
        )
    """)

    # Add benefit details to older databases without changing existing scholarship data.
    scholarship_columns = {
        row["name"] for row in cursor.execute("PRAGMA table_info(scholarships)").fetchall()
    }
    if "benefit_details" not in scholarship_columns:
        cursor.execute("ALTER TABLE scholarships ADD COLUMN benefit_details TEXT DEFAULT ''")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            scholarship_id INTEGER NOT NULL,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY(student_id) REFERENCES students(id),
            FOREIGN KEY(scholarship_id) REFERENCES scholarships(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            document_type TEXT NOT NULL,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
    """)

    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/student", methods=["GET", "POST"])
def student():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        prn = request.form.get("prn", "").strip()
        email = request.form.get("email", "").strip()
        course = request.form.get("course", request.form.get("branch", "CSE")).strip()
        percentage_text = request.form.get("percentage", "0").strip() or "0"
        income_text = request.form.get("income", "0").strip() or "0"
        category = request.form.get("category", "OPEN").strip()
        mobile = request.form.get("mobile", "").strip()
        gender = request.form.get("gender", "").strip()
        dob = request.form.get("dob", "").strip()
        college = request.form.get("college", "").strip()
        branch = request.form.get("branch", course).strip()
        year = request.form.get("year", "").strip()
        semester = request.form.get("semester", "").strip()
        city = request.form.get("city", "").strip()
        district = request.form.get("district", "").strip()
        state = request.form.get("state", "").strip()
        pincode = request.form.get("pincode", "").strip()

        if not name or not prn:
            return "Please enter your name and PRN.", 400

        try:
            percentage = float(percentage_text)
            income = float(income_text)
        except ValueError:
            return "Percentage and income must be valid numbers.", 400

        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO students
                (name, prn, email, course, percentage, income, category, mobile,
                 gender, dob, college, branch, year, semester, city, district,
                 state, pincode)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (name, prn, email, course, percentage, income, category, mobile,
                  gender, dob, college, branch, year, semester, city, district,
                  state, pincode))
            conn.commit()
        except sqlite3.IntegrityError:
            # If the PRN already exists, save the email for that existing student.
            # Do not replace the student's other details with blank registration fields.
            if email:
                cursor.execute(
                    "UPDATE students SET email = ? WHERE prn = ?",
                    (email, prn)
                )
                conn.commit()
                conn.close()
                return redirect(url_for("login"))

            conn.close()
            return (
                "This PRN is already registered. Enter the student's email in the "
                "registration form to update it, or log in.",
                409
            )
        finally:
            try:
                conn.close()
            except Exception:
                pass

        return redirect(url_for("login"))

    return render_template("student.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        prn = request.form.get("prn", "").strip()
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM students WHERE prn = ?", (prn,))
        student_record = cursor.fetchone()
        conn.close()

        if student_record:
            session["student_id"] = student_record["id"]
            return redirect(url_for("dashboard"))
        return "PRN Number not found. Please register first.", 404

    return render_template("login.html")



@app.route("/dashboard")
def dashboard():
    if "student_id" not in session:
        return redirect(url_for("login"))

    student_id = session["student_id"]
    search = request.args.get("search", "").strip().lower()
    category_filter = request.args.get("category", "all").strip().lower()

    conn = get_db()

    try:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM students WHERE id = ?",
            (student_id,)
        )
        student = cursor.fetchone()

        if not student:
            return redirect(url_for("login"))

        student_percentage = float(student["percentage"] or 0)
        student_income = float(student["income"] or 0)
        student_category = (student["category"] or "").strip().lower()

        def get_categories(value):
            return [
                item.strip().lower()
                for item in (value or "All").replace("/", ",").split(",")
            ]

        # STEP 1: Verified criteria नसलेल्या active table मधील
        # scholarships वर existing eligibility logic वापरणे.
        cursor.execute("SELECT * FROM scholarships")
        active_scholarships = cursor.fetchall()

        scholarships = []

        for item in active_scholarships:
            name = (item["name"] or "").strip()

            if search and search not in name.lower():
                continue

            categories = get_categories(item["category"])

            if category_filter != "all":
                if "all" not in categories and category_filter not in categories:
                    continue

            required_percentage = float(item["percentage"] or 0)
            income_limit = float(item["income"] or 0)

            category_ok = (
                "all" in categories
                or student_category in categories
            )
            percentage_ok = student_percentage >= required_percentage
            income_ok = income_limit <= 0 or student_income <= income_limit

            if not (category_ok and percentage_ok and income_ok):
                continue

            score = round(
                min(100, 40 + 40 + 20)
            )

            cursor.execute("""
                SELECT status
                FROM applications
                WHERE student_id = ? AND scholarship_id = ?
                ORDER BY id DESC
                LIMIT 1
            """, (student_id, item["id"]))

            application = cursor.fetchone()

            scholarships.append({
                "id": item["id"],
                "name": name,
                "percentage": required_percentage,
                "income": income_limit,
                "income_limit": income_limit,
                "category": item["category"],
                "amount": item["amount"],
                "score": score,
                "reason": [
                    f"Your recorded percentage is {student_percentage}%.",
                    f"Required percentage: {required_percentage}%.",
                    f"Your annual family income is ₹{student_income}."
                ],
                "status": application["status"] if application else None,
                "potential_match": False
            })

        # STEP 2: Catalogue स्वतंत्र ठेवायचा आहे.
        # Catalogue मधील schemes recommendation list मध्ये add करू नका;
        # scholarships list मध्ये फक्त eligibility पूर्ण करणाऱ्या schemes राहतील.
        cursor.execute("""
            SELECT id, name, category, department,
                   benefit_details, verification_status
            FROM scholarship_catalog
            ORDER BY name
        """)
        catalog_scholarships = cursor.fetchall()

        cursor.execute("""
            SELECT id, document_type, original_filename,
                   stored_filename, uploaded_at
            FROM student_documents
            WHERE student_id = ?
            ORDER BY id DESC
        """, (student_id,))
        documents = cursor.fetchall()

        return render_template(
            "dashboard.html",
            student=student,
            scholarships=scholarships,
            catalog_scholarships=catalog_scholarships,
            documents=documents
        )

    finally:
        conn.close()
-=-
@app.route("/upload_document", methods=["POST"])
def upload_document():
    if "student_id" not in session:
        return redirect(url_for("login"))

    document_type = request.form.get("document_type", "").strip()
    uploaded_file = request.files.get("document")

    if document_type not in ALLOWED_DOCUMENT_TYPES:
        return "Please select a valid document type.", 400

    if not uploaded_file or not uploaded_file.filename:
        return "Please choose a file to upload.", 400

    original_filename = secure_filename(uploaded_file.filename)
    if not original_filename or "." not in original_filename:
        return "Invalid file name.", 400

    extension = original_filename.rsplit(".", 1)[1].lower()
    if extension not in ALLOWED_DOCUMENT_EXTENSIONS:
        return "Only PDF, PNG, JPG and JPEG files are allowed.", 400

    upload_folder = os.path.join(BASE_DIR, "static", "uploads", "documents")
    os.makedirs(upload_folder, exist_ok=True)

    stored_filename = f"{session['student_id']}_{uuid.uuid4().hex}.{extension}"
    file_path = os.path.join(upload_folder, stored_filename)

    conn = None
    try:
        uploaded_file.save(file_path)
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO student_documents
                (student_id, document_type, original_filename, stored_filename)
            VALUES (?, ?, ?, ?)
        """, (
            session["student_id"],
            document_type,
            original_filename,
            stored_filename
        ))
        conn.commit()
    except Exception:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception:
            pass
        return "Upload failed. Please try again.", 500
    finally:
        if conn is not None:
            conn.close()

    return redirect(url_for("dashboard"))


@app.route("/document/<int:document_id>")
def view_document(document_id):
    if "student_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT stored_filename
        FROM student_documents
        WHERE id = ? AND student_id = ?
    """, (document_id, session["student_id"]))
    document = cursor.fetchone()
    conn.close()

    if document is None:
        abort(404)

    upload_folder = os.path.join(BASE_DIR, "static", "uploads", "documents")
    return send_from_directory(upload_folder, document["stored_filename"], as_attachment=False)


@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "student_id" not in session:
        return redirect(url_for("login"))

    student_id = session["student_id"]
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        fields = {
            "name": request.form.get("name", "").strip(),
            "email": request.form.get("email", "").strip(),
            "mobile": request.form.get("mobile", "").strip(),
            "gender": request.form.get("gender", ""),
            "dob": request.form.get("dob", ""),
            "college": request.form.get("college", ""),
            "branch": request.form.get("branch", ""),
            "year": request.form.get("year", ""),
            "semester": request.form.get("semester", ""),
            "percentage": request.form.get("percentage") or 0,
            "income": request.form.get("income") or 0,
            "category": request.form.get("category", ""),
            "city": request.form.get("city", ""),
            "district": request.form.get("district", ""),
            "state": request.form.get("state", ""),
            "pincode": request.form.get("pincode", "")
        }

        photo = request.files.get("photo")
        photo_path = None
        if photo and photo.filename:
            upload_folder = os.path.join(BASE_DIR, "static", "uploads")
            os.makedirs(upload_folder, exist_ok=True)
            filename = f"{student_id}_{secure_filename(photo.filename)}"
            photo.save(os.path.join(upload_folder, filename))
            photo_path = f"uploads/{filename}"

        assignments = ", ".join(f"{column} = ?" for column in fields)
        values = list(fields.values())
        if photo_path:
            assignments += ", photo = ?"
            values.append(photo_path)
        values.append(student_id)
        cursor.execute(f"UPDATE students SET {assignments} WHERE id = ?", values)
        conn.commit()
        conn.close()
        return redirect(url_for("profile"))

    cursor.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    student_record = cursor.fetchone()
    conn.close()
    if student_record is None:
        return redirect(url_for("login"))
    return render_template("profile.html", student=student_record)


@app.route("/apply/<int:scholarship_id>")
def apply_scholarship(scholarship_id):
    if "student_id" not in session:
        return redirect(url_for("login"))

    student_id = session["student_id"]
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id FROM scholarships WHERE id = ?
    """, (scholarship_id,))
    if cursor.fetchone() is None:
        conn.close()
        return "Scholarship not found.", 404

    cursor.execute("""
        SELECT id FROM applications
        WHERE student_id = ? AND scholarship_id = ?
    """, (student_id, scholarship_id))
    if cursor.fetchone():
        conn.close()
        return redirect(url_for("dashboard"))

    cursor.execute("""
        INSERT INTO applications (student_id, scholarship_id, status)
        VALUES (?, ?, 'Pending')
    """, (student_id, scholarship_id))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        percentage = request.form.get("percentage") or 0
        income = request.form.get("income") or 0
        category = request.form.get("category", "All")
        amount = request.form.get("amount") or 0
        benefit_details = request.form.get("benefit_details", "").strip()

        if not name:
            return "Please enter a scholarship name.", 400

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO scholarships (name, percentage, income, category, amount, benefit_details)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, percentage, income, category, amount, benefit_details))
        conn.commit()
        conn.close()
        return redirect(url_for("admin"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM scholarships ORDER BY id DESC")
    scholarships = cursor.fetchall()
    cursor.execute("SELECT COUNT(*) AS total FROM students")
    total_students = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM applications")
    total_applications = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM applications WHERE status = 'Pending'")
    pending_applications = cursor.fetchone()["total"]
    cursor.execute("""
        SELECT applications.id, applications.status,
               students.name AS student_name, students.prn AS student_prn,
               scholarships.name AS scholarship_name
        FROM applications
        JOIN students ON applications.student_id = students.id
        JOIN scholarships ON applications.scholarship_id = scholarships.id
        ORDER BY applications.id DESC
    """)
    applications = cursor.fetchall()
    conn.close()
    return render_template(
        "admin.html",
        scholarships=scholarships,
        total_students=total_students,
        total_applications=total_applications,
        pending_applications=pending_applications,
        applications=applications
    )


@app.route("/delete_scholarship/<int:id>")
def delete_scholarship(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM applications WHERE scholarship_id = ?", (id,))
    cursor.execute("DELETE FROM scholarships WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("admin"))


@app.route("/update_application/<int:id>/<status>")
def update_application(id, status):
    allowed_statuses = {"Pending", "Approved", "Rejected"}
    if status not in allowed_statuses:
        return "Invalid application status.", 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE applications SET status = ? WHERE id = ?", (status, id))
    conn.commit()
    conn.close()
    return redirect(url_for("admin"))


def translate_answer(text, language):
    if GoogleTranslator is None:
        return text
    try:
        target = {"Marathi": "mr", "Hindi": "hi"}.get(language)
        return GoogleTranslator(source="auto", target=target).translate(text) if target else text
    except Exception:
        return text

@app.route("/bot", methods=["GET", "POST"])
def bot():
    answer = ""
    answer_language = "en"
    if request.method == "POST":
        question = request.form.get("question", "").strip()
        if question:
            answer_language = get_response_language(question)
            intent = understand_question(question)
            if intent != "unknown":
                answer = get_bot_response(question)
            elif DDGS is None:
                answer = {
                    "en": "Search is unavailable. Please ask about eligibility, documents, amount, deadline, application or income.",
                    "mr": "शोध उपलब्ध नाही. पात्रता, कागदपत्रे, रक्कम, तारीख, अर्ज किंवा उत्पन्नाबद्दल विचारा.",
                    "hi": "खोज उपलब्ध नहीं है. पात्रता, दस्तावेज, राशि, तारीख, आवेदन या आय के बारे में पूछें."
                }.get(answer_language, "Please ask a scholarship-related question.")
            else:
                try:
                    results = list(DDGS().text(question, max_results=5))
                    if results:
                        first = results[0]
                        answer = f"{first.get('title', '')}\n\n{first.get('body', '')}\n\nSource: {first.get('href', '')}"
                        if answer_language in ("mr", "hi") and GoogleTranslator is not None:
                            answer = GoogleTranslator(source="auto", target=answer_language).translate(answer)
                    else:
                        answer = "Sorry, I could not find useful information. Please try another question."
                except Exception:
                    answer = {
                        "en": "Internet search is unavailable. Please try again later.",
                        "mr": "इंटरनेट शोध सध्या उपलब्ध नाही. कृपया नंतर पुन्हा प्रयत्न करा.",
                        "hi": "इंटरनेट खोज अभी उपलब्ध नहीं है. कृपया बाद में प्रयास करें."
                    }.get(answer_language, "Internet search is unavailable.")
    return render_template("bot.html", answer=answer, answer_language=answer_language)


@app.route("/check_email")
def check_email():
    if "student_id" not in session:
        return redirect(url_for("login"))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT prn, email FROM students WHERE id = ?", (session["student_id"],))
    student_record = cursor.fetchone()
    conn.close()
    if student_record:
        return f"PRN: {student_record['prn']} | Email: {student_record['email'] or 'EMPTY'}"
    return "Student not found.", 404



@app.route("/my_applications")
def my_applications():
    if "student_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            applications.id,
            scholarships.name AS name,
            scholarships.amount AS amount,
            scholarships.percentage AS percentage,
            scholarships.category AS category,
            applications.status AS status
        FROM applications
        JOIN scholarships
            ON scholarships.id = applications.scholarship_id
        WHERE applications.student_id = ?
        ORDER BY applications.id DESC
    """, (session["student_id"],))

    applications = cursor.fetchall()
    conn.close()

    return render_template(
        "my_applications.html",
        applications=applications
    )



@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route('/scholarship_catalog')
def scholarship_catalog():
    if 'student_id' not in session:
        return redirect(url_for('login'))

    conn = get_db()

    schemes = conn.execute("""
        SELECT name, category, department, benefit_details,
               verification_status
        FROM scholarship_catalog
        ORDER BY department, name
    """).fetchall()

    conn.close()

    return render_template(
        'scholarship_catalog.html',
        schemes=schemes
    )



if __name__ == "__main__":
    init_db()
    app.run(debug=True)