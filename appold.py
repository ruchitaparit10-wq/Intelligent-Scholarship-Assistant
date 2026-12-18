from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "intelligent-scholarship-secret-key"

DATABASE = "scholarship_prn.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            prn TEXT UNIQUE NOT NULL,
            email TEXT,
            course TEXT,
            percentage REAL,
            income REAL,
            category TEXT
        )
    """)

    new_columns = {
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

    cursor.execute("PRAGMA table_info(students)")
    existing_columns = [row["name"] for row in cursor.fetchall()]

    for column, data_type in new_columns.items():
        if column not in existing_columns:
            cursor.execute(
                f"ALTER TABLE students ADD COLUMN {column} {data_type}"
            )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scholarships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            percentage REAL,
            income REAL,
            category TEXT,
            amount REAL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            scholarship_id INTEGER,
            status TEXT DEFAULT 'Pending'
        )
    """)

    conn.commit()
    conn.close()


init_db()


@app.route("/")
def home():
    return render_template("home.html")

@app.route("/student", methods=["GET", "POST"])
def student():

    if request.method == "POST":

        name = request.form.get("name")
        prn = request.form.get("prn")
        email = request.form.get("email")
        mobile = request.form.get("mobile")
        gender = request.form.get("gender")
        dob = request.form.get("dob")

        college = request.form.get("college")
        branch = request.form.get("branch")
        year = request.form.get("year")
        semester = request.form.get("semester")

        percentage = request.form.get("percentage")
        category = request.form.get("category")

        city = request.form.get("city")
        district = request.form.get("district")
        state = request.form.get("state")
        pincode = request.form.get("pincode")

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM students WHERE prn = ?",
            (prn,)
        )

        existing_student = cursor.fetchone()

        if existing_student:
            conn.close()

            session["student_id"] = existing_student["id"]

            return redirect(url_for("dashboard"))

        cursor.execute("""
            INSERT INTO students
            (
                name,
                prn,
                email,
                mobile,
                gender,
                dob,
                college,
                branch,
                year,
                semester,
                percentage,
                category,
                city,
                district,
                state,
                pincode
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name,
            prn,
            email,
            mobile,
            gender,
            dob,
            college,
            branch,
            year,
            semester,
            percentage,
            category,
            city,
            district,
            state,
            pincode
        ))

        student_id = cursor.lastrowid

        conn.commit()
        conn.close()

        session["student_id"] = student_id

        return redirect(url_for("dashboard"))

    return render_template("student.html")
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        prn = request.form.get("prn")

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM students
            WHERE prn = ?
        """, (prn,))

        student = cursor.fetchone()

        conn.close()

        if student:
            session["student_id"] = student["id"]
            return redirect(url_for("dashboard"))

        return "PRN Number not found. Please register first."

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():

    if "student_id" not in session:
        return redirect(url_for("login"))

    student_id = session["student_id"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM students
        WHERE id = ?
    """, (student_id,))

    student = cursor.fetchone()

    eligible_scholarships = []

    if student:

        percentage = float(student["percentage"] or 0)
        income = float(student["income"] or 0)
        category = student["category"]

        cursor.execute("SELECT * FROM scholarships")
        all_scholarships = cursor.fetchall()

        for scholarship in all_scholarships:

            required_percentage = float(
                scholarship["percentage"] or 0
            )

            income_limit = float(
                scholarship["income"] or 0
            )

            scholarship_category = scholarship["category"]

            percentage_ok = percentage >= required_percentage
            income_ok = income <= income_limit

            category_ok = (
                scholarship_category == "All"
                or scholarship_category == category
            )

            if percentage_ok and income_ok and category_ok:

                score = 100

                reasons = [
                    f"Your percentage is {percentage}% and required percentage is {required_percentage}%.",
                    f"Your annual income is ₹{income} and the limit is ₹{income_limit}."
                ]

                if scholarship_category == "All":
                    reasons.append(
                        "This scholarship is available for all categories."
                    )
                else:
                    reasons.append(
                        f"Your category is {category}, which matches the scholarship category."
                    )

                cursor.execute("""
                    SELECT status
                    FROM applications
                    WHERE student_id = ?
                    AND scholarship_id = ?
                """, (
                    student_id,
                    scholarship["id"]
                ))

                application = cursor.fetchone()

                application_status = (
                    application["status"]
                    if application
                    else None
                )

                eligible_scholarships.append({
                    "id": scholarship["id"],
                    "name": scholarship["name"],
                    "percentage": scholarship["percentage"],
                    "income": scholarship["income"],
                    "category": scholarship["category"],
                    "amount": scholarship["amount"],
                    "reason": reasons,
                    "score": score,
                    "status": application_status
                })

    conn.close()

    return render_template(
        "dashboard.html",
        student=student,
        scholarships=eligible_scholarships
    )
@app.route("/profile", methods=["GET", "POST"])
def profile():

    if "student_id" not in session:
        return redirect(url_for("login"))

    student_id = session["student_id"]

    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":

        name = request.form.get("name")
        email = request.form.get("email")
        mobile = request.form.get("mobile")
        gender = request.form.get("gender")
        dob = request.form.get("dob")
        college = request.form.get("college")
        branch = request.form.get("branch")
        year = request.form.get("year")
        semester = request.form.get("semester")
        percentage = request.form.get("percentage")
        income = request.form.get("income")
        category = request.form.get("category")
        city = request.form.get("city")
        district = request.form.get("district")
        state = request.form.get("state")
        pincode = request.form.get("pincode")

        photo = request.files.get("photo")

        photo_path = None

        if photo and photo.filename:
            upload_folder = os.path.join(
                "static",
                "uploads"
            )

            os.makedirs(
                upload_folder,
                exist_ok=True
            )

            safe_name = secure_filename(
                photo.filename
            )

            filename = f"{student_id}_{safe_name}"

            photo.save(
                os.path.join(
                    upload_folder,
                    filename
                )
            )

            photo_path = f"uploads/{filename}"

        if photo_path:

            cursor.execute("""
                UPDATE students
                SET
                    name = ?,
                    email = ?,
                    mobile = ?,
                    gender = ?,
                    dob = ?,
                    college = ?,
                    branch = ?,
                    year = ?,
                    semester = ?,
                    percentage = ?,
                    income = ?,
                    category = ?,
                    city = ?,
                    district = ?,
                    state = ?,
                    pincode = ?,
                    photo = ?
                WHERE id = ?
            """, (
                name,
                email,
                mobile,
                gender,
                dob,
                college,
                branch,
                year,
                semester,
                percentage,
                income,
                category,
                city,
                district,
                state,
                pincode,
                photo_path,
                student_id
            ))

        else:

            cursor.execute("""
                UPDATE students
                SET
                    name = ?,
                    email = ?,
                    mobile = ?,
                    gender = ?,
                    dob = ?,
                    college = ?,
                    branch = ?,
                    year = ?,
                    semester = ?,
                    percentage = ?,
                    income = ?,
                    category = ?,
                    city = ?,
                    district = ?,
                    state = ?,
                    pincode = ?
                WHERE id = ?
            """, (
                name,
                email,
                mobile,
                gender,
                dob,
                college,
                branch,
                year,
                semester,
                percentage,
                income,
                category,
                city,
                district,
                state,
                pincode,
                student_id
            ))

        conn.commit()

        conn.close()

        return redirect(url_for("profile"))

    cursor.execute("""
        SELECT *
        FROM students
        WHERE id = ?
    """, (student_id,))

    student = cursor.fetchone()

    conn.close()

    if student is None:
        return redirect(url_for("login"))

    return render_template(
        "profile.html",
        student=student
    )
@app.route("/apply/<int:scholarship_id>")
def apply_scholarship(scholarship_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    student_id = session["student_id"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM applications
        WHERE student_id = ?
        AND scholarship_id = ?
    """, (
        student_id,
        scholarship_id
    ))

    existing = cursor.fetchone()

    if existing:
        conn.close()
        return redirect(url_for("dashboard"))

    cursor.execute("""
        INSERT INTO applications
        (student_id, scholarship_id, status)
        VALUES (?, ?, ?)
    """, (
        student_id,
        scholarship_id,
        "Pending"
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))


@app.route("/admin", methods=["GET", "POST"])
def admin():

    if request.method == "POST":

        name = request.form.get("name")
        percentage = request.form.get("percentage")
        income = request.form.get("income")
        category = request.form.get("category")
        amount = request.form.get("amount")

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO scholarships
            (name, percentage, income, category, amount)
            VALUES (?, ?, ?, ?, ?)
        """, (
            name,
            percentage,
            income,
            category,
            amount
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("admin"))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM scholarships
        ORDER BY id DESC
    """)

    scholarships = cursor.fetchall()

    conn.close()

    return render_template(
        "admin.html",
        scholarships=scholarships
    )


@app.route("/delete_scholarship/<int:id>")
def delete_scholarship(id):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM applications
        WHERE scholarship_id = ?
    """, (id,))

    cursor.execute("""
        DELETE FROM scholarships
        WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    return redirect(url_for("admin"))


def translate_answer(text, language):

    try:

        if language == "Marathi":
            return GoogleTranslator(
                source="auto",
                target="mr"
            ).translate(text)

        elif language == "Hindi":
            return GoogleTranslator(
                source="auto",
                target="hi"
            ).translate(text)

        return text

    except Exception:
        return text


@app.route("/bot", methods=["GET", "POST"])
def bot():

    answer = ""

    if request.method == "POST":

        question = request.form.get("question", "").strip()

        if not question:

            answer = "Please enter your question."

        else:

            try:

                results = list(DDGS().text(
                    question,
                    max_results=5
                ))

                if results:

                    first = results[0]

                    title = first.get("title", "")
                    body = first.get("body", "")
                    link = first.get("href", "")

                    question_lower = question.lower()

                    marathi_words = [
                        "sathi",
                        "pahije",
                        "kay",
                        "kiti",
                        "ahe",
                        "aahe",
                        "shevatchi",
                        "tarikh",
                        "scholarship sathi"
                    ]

                    hindi_words = [
                        "ke liye",
                        "kitna",
                        "kya",
                        "hai",
                        "chahiye",
                        "aakhiri",
                        "tarikh",
                        "scholarship ke liye"
                    ]

                    if any(
                        word in question_lower
                        for word in marathi_words
                    ):
                        language = "Marathi"

                    elif any(
                        word in question_lower
                        for word in hindi_words
                    ):
                        language = "Hindi"

                    else:
                        language = "English"

                    translated_body = translate_answer(
                        body,
                        language
                    )

                    answer = (
                        "🤖 Scholarship Assistant\n\n"
                        f"📌 {title}\n\n"
                        f"{translated_body}\n\n"
                        f"🔗 Source: {link}"
                    )

                else:

                    answer = (
                        "Sorry, I could not find useful "
                        "information."
                    )

            except Exception:

                answer = (
                    "Internet search is currently unavailable. "
                    "Please check your internet connection."
                )

    return render_template(
        "bot.html",
        answer=answer
    )


@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)