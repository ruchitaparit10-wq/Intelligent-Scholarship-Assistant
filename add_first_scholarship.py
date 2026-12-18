
import sqlite3

DB_PATH = "scholarship_prn.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS scholarship_catalog (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT,
    department TEXT,
    benefit_details TEXT,
    verification_status TEXT DEFAULT 'Needs official verification'
)
""")

cursor.execute("""
INSERT OR IGNORE INTO scholarship_catalog
(name, category, department, benefit_details, verification_status)
VALUES (?, ?, ?, ?, ?)
""", (
    "Government of India Post-Matric Scholarship",
    "SC / Neo-Buddhist",
    "Social Justice and Special Assistance Department",
    "Eligible students may receive tuition fees, examination fees "
    "and maintenance allowance as per official rules.",
    "Verified against official scheme overview; check current rules"
))

conn.commit()

cursor.execute("SELECT name, category, department FROM scholarship_catalog")
for row in cursor.fetchall():
    print(row)

conn.close()
print("Scholarship saved successfully!")
