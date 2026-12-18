
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "scholarship_prn.db")

SCHEMES = [
    ("Government of India Post-Matric Scholarship", "SC", "Social Justice"),
    ("Post-Matric Tuition Fee and Examination Fee (Freeship)", "SC", "Social Justice"),
    ("Maintenance Allowance for Students in Professional Courses", "SC", "Social Justice"),
    ("Rajarshri Chhatrapati Shahu Maharaj Merit Scholarship", "SC", "Social Justice"),
    ("Post-Matric Scholarship for Persons with Disability", "All", "Social Justice"),
    ("Post Matric Scholarship Scheme (Government of India)", "ST", "Tribal Development"),
    ("Tuition Fee and Examination Fee for Tribal Students (Freeship)", "ST", "Tribal Development"),
    ("Vocational Education Fee Reimbursement", "ST", "Tribal Development"),
    ("Post Matric Scholarship to VJNT Students", "VJNT", "OBC VJNT SBC Welfare"),
    ("Tuition Fees and Examination Fees to VJNT Students", "VJNT", "OBC VJNT SBC Welfare"),
    ("Maintenance Allowance for VJNT/SBC Students", "VJNT/SBC", "OBC VJNT SBC Welfare"),
    ("Post Matric Scholarship to OBC Students", "OBC", "OBC VJNT SBC Welfare"),
    ("Post Matric Scholarship to SBC Students", "SBC", "OBC VJNT SBC Welfare"),
    ("Tuition Fees and Examination Fees to OBC Students", "OBC", "OBC VJNT SBC Welfare"),
    ("Tuition Fees and Examination Fees to SBC Students", "SBC", "OBC VJNT SBC Welfare"),
    ("Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulk Shishyavrutti (EBC)", "OPEN/EBC", "DTE"),
    ("Dr. Panjabrao Deshmukh Vasatigruh Nirvah Bhatta Yojna (DTE)", "OPEN/EBC", "DTE"),
    ("Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulk Shishyavrutti (DHE)", "OPEN/EBC", "DHE"),
    ("State Government Open Merit Scholarship", "OPEN", "DHE"),
    ("Assistance to Meritorious Students Scholarship - Junior Level", "All", "DHE"),
    ("Assistance to Meritorious Students Scholarship - Senior Level", "All", "DHE"),
    ("Eklavya Scholarship", "All", "DHE"),
    ("State Minority Scholarship Part II", "Minority", "DHE"),
    ("Scholarship for Minority Communities in Higher Education", "Minority", "DTE/DMER/MCAER"),
    ("Rajarshri Chhatrapati Shahu Maharaj Fee Reimbursement Scheme", "OPEN/EBC", "DMER"),
    ("Dr. Panjabrao Deshmukh Hostel Maintenance Allowance", "All", "DMER"),
    ("Open Merit Scholarships in Junior College", "OPEN", "School Education"),
    ("Merit Scholarships for Economically Backward Class Students", "OPEN/EBC", "School Education"),
]

def main():
    if not os.path.exists(DB_PATH):
        print("Database not found:", DB_PATH)
        print("First run app.py once, then run this file.")
        return

    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS scholarship_catalog (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL,
            department TEXT NOT NULL,
            benefit_details TEXT NOT NULL,
            verification_status TEXT NOT NULL DEFAULT
                'Needs official verification'
        )
    """)

    conn.executemany("""
        INSERT OR IGNORE INTO scholarship_catalog
        (name, category, department, benefit_details)
        VALUES (?, ?, ?, ?)
    """, [
        (
            name,
            category,
            department,
            "Check official MahaDBT portal for current eligibility and benefits."
        )
        for name, category, department in SCHEMES
    ])

    conn.commit()
    total = conn.execute(
        "SELECT COUNT(*) FROM scholarship_catalog"
    ).fetchone()[0]

    conn.close()

    print("Bulk import completed!")
    print("Schemes in catalogue:", total)
    print("Existing applications and students were not changed.")
    print("Verify criteria at https://mahadbt.maharashtra.gov.in/")

if __name__ == "__main__":
    main()
