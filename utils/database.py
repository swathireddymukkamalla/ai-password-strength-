import sqlite3
import os
from datetime import datetime, timedelta

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'database')
DB_PATH = os.path.join(DB_DIR, 'database.db')

def get_db_connection():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            badge_number TEXT NOT NULL,
            role TEXT DEFAULT 'Field Officer'
        )
    ''')

    # Create tests table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_id TEXT UNIQUE NOT NULL,
            date_time TEXT NOT NULL,
            location TEXT NOT NULL,
            officer_id TEXT NOT NULL,
            category TEXT NOT NULL,
            kit_name TEXT,
            kit_serial TEXT,
            kit_expiry TEXT,
            observation TEXT,
            preliminary_result TEXT NOT NULL DEFAULT 'Not Tested',
            status TEXT NOT NULL DEFAULT 'Registered',
            notes TEXT,
            completeness_score INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    ''')

    # Create samples table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS samples (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sample_id TEXT UNIQUE NOT NULL,
            test_id TEXT NOT NULL,
            description TEXT NOT NULL,
            packaging_condition TEXT NOT NULL,
            quantity_category TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Registered',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (test_id) REFERENCES tests (test_id)
        )
    ''')

    # Create evidence table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS evidence (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            evidence_id TEXT UNIQUE NOT NULL,
            test_id TEXT NOT NULL,
            sample_id TEXT,
            filename TEXT NOT NULL,
            description TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            uploaded_by TEXT NOT NULL,
            FOREIGN KEY (test_id) REFERENCES tests (test_id)
        )
    ''')

    # Create reports table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id TEXT UNIQUE NOT NULL,
            test_id TEXT NOT NULL,
            generated_at TEXT NOT NULL,
            content TEXT NOT NULL,
            FOREIGN KEY (test_id) REFERENCES tests (test_id)
        )
    ''')

    # Create ai_logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ai_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            response TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    ''')

    conn.commit()

    # Check if database is empty and seed synthetic demo data if needed
    cursor.execute('SELECT COUNT(*) FROM tests')
    if cursor.fetchone()[0] == 0:
        seed_demo_data(cursor, conn)

    conn.close()

def seed_demo_data(cursor, conn):
    # Insert Demo Users
    users = [
        ('officer_sharma', 'Inspector V. Sharma', 'IND-MHA-8842', 'Senior Field Officer'),
        ('officer_singh', 'Sub-Inspector R. Singh', 'IND-MHA-9120', 'Field Officer'),
        ('officer_verma', 'Officer K. Verma', 'IND-MHA-3301', 'Field Technician')
    ]
    cursor.executemany('INSERT INTO users (username, full_name, badge_number, role) VALUES (?, ?, ?, ?)', users)

    now = datetime.now()
    
    # 10 Synthetic Test Records
    demo_tests = [
        ("FG-TEST-2026-001", (now - timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S"), "Sector 4 Customs Checkpoint", "IND-MHA-8842", "Suspected Controlled Substance", "Multi-Panel Colorimetric Kit A", "K-8812-X", "2027-12-31", "Rapid color change observed in reaction chamber.", "Presumptive Positive", "Verified", "Sample sealed according to SOP Section 4.2.", 100, (now - timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S")),
        ("FG-TEST-2026-002", (now - timedelta(days=4, hours=3)).strftime("%Y-%m-%d %H:%M:%S"), "Highway Toll Plaza 12", "IND-MHA-9120", "Unknown Substance", "Immunoassay Test Strip B", "K-4410-Z", "2026-11-15", "No significant color development after 5 minutes.", "Negative", "Completed", "Interception during routine vehicular inspection.", 95, (now - timedelta(days=4, hours=3)).strftime("%Y-%m-%d %H:%M:%S")),
        ("FG-TEST-2026-003", (now - timedelta(days=3, hours=6)).strftime("%Y-%m-%d %H:%M:%S"), "Port Terminal B Cargo Yard", "IND-MHA-8842", "Pharmaceutical Sample", "Reagent Assay Kit 3", "K-9901-M", "2027-06-30", "Faint color transition observed under ambient lighting.", "Inconclusive", "Verification Pending", "Sent to central laboratory for formal spectral analysis.", 85, (now - timedelta(days=3, hours=6)).strftime("%Y-%m-%d %H:%M:%S")),
        ("FG-TEST-2026-004", (now - timedelta(days=2, hours=1)).strftime("%Y-%m-%d %H:%M:%S"), "Airport Cargo Complex Bay 4", "IND-MHA-3301", "Suspected Controlled Substance", "Multi-Panel Colorimetric Kit A", "K-8815-X", "2027-12-31", "Immediate intense color reaction noted.", "Presumptive Positive", "Verification Pending", "Double sealed and logged into evidence vault.", 90, (now - timedelta(days=2, hours=1)).strftime("%Y-%m-%d %H:%M:%S")),
        ("FG-TEST-2026-005", (now - timedelta(days=1, hours=8)).strftime("%Y-%m-%d %H:%M:%S"), "District Border Outpost North", "IND-MHA-9120", "Unknown Substance", "Portable Field Fluorometer", "PFF-102", "2028-01-01", "Fluorescence signature matches reference curve Alpha.", "Presumptive Positive", "Verification Pending", "Awaiting secondary supervisor counter-signature.", 80, (now - timedelta(days=1, hours=8)).strftime("%Y-%m-%d %H:%M:%S")),
        ("FG-TEST-2026-006", (now - timedelta(hours=14)).strftime("%Y-%m-%d %H:%M:%S"), "Central Railway Freight Terminal", "IND-MHA-8842", "Other", "Lateral Flow Test Kit", "LFT-771", "2026-09-30", "Control line valid, test line absent.", "Negative", "Completed", "Routine audit of abandoned baggage.", 90, (now - timedelta(hours=14)).strftime("%Y-%m-%d %H:%M:%S")),
        ("FG-TEST-2026-007", (now - timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S"), "State Highway Interception Point", "IND-MHA-3301", "Pharmaceutical Sample", "Reagent Assay Kit 3", "K-9905-M", "2027-06-30", "Test reagent expired; secondary kit utilized.", "Inconclusive", "Pending Verification", "Preliminary test kit issue noted in compliance log.", 75, (now - timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")),
        ("FG-TEST-2026-008", (now - timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S"), "Urban Transit Hub Terminal 3", "IND-MHA-9120", "Unknown Substance", "Multi-Panel Colorimetric Kit A", "K-8820-X", "2027-12-31", "Reaction completed within standard window.", "Presumptive Positive", "Field Screening Complete", "Chain of custody forms prepared.", 85, (now - timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S")),
        ("FG-TEST-2026-009", (now - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S"), "Maritime Patrol Docking Facility", "IND-MHA-8842", "Suspected Controlled Substance", "Portable Raman Spectrometer", "PRS-990", "2029-05-01", "Spectral peak match threshold exceeded 88%.", "Presumptive Positive", "Registered", "Physical sample secured in tamper-evident bag.", 70, (now - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S")),
        ("FG-TEST-2026-010", now.strftime("%Y-%m-%d %H:%M:%S"), "Regional Express Logistics Hub", "IND-MHA-3301", "Unknown Substance", "Immunoassay Test Strip B", "K-4422-Z", "2026-11-15", "Baseline screening initiated.", "Not Tested", "Registered", "Sample collected and awaiting field screening kit preparation.", 60, now.strftime("%Y-%m-%d %H:%M:%S"))
    ]

    cursor.executemany('''
        INSERT INTO tests (test_id, date_time, location, officer_id, category, kit_name, kit_serial, kit_expiry, observation, preliminary_result, status, notes, completeness_score, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', demo_tests)

    # 10 Synthetic Sample Records matching test records
    demo_samples = [
        ("SMP-2026-001", "FG-TEST-2026-001", "White crystalline powder inside heat-sealed plastic foil", "Intact / Tamper Evident", "Small (1-50g)", "Verified", (now - timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S"), (now - timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S")),
        ("SMP-2026-002", "FG-TEST-2026-002", "Unlabeled brown glass vial containing clear liquid", "Original Seal Intact", "Trace Liquid (<10ml)", "Field Screening Complete", (now - timedelta(days=4, hours=3)).strftime("%Y-%m-%d %H:%M:%S"), (now - timedelta(days=4, hours=3)).strftime("%Y-%m-%d %H:%M:%S")),
        ("SMP-2026-003", "FG-TEST-2026-003", "Pressured blister pack of unmarked white tablets", "Partially Opened", "Medium (50-500g)", "Verification Pending", (now - timedelta(days=3, hours=6)).strftime("%Y-%m-%d %H:%M:%S"), (now - timedelta(days=3, hours=6)).strftime("%Y-%m-%d %H:%M:%S")),
        ("SMP-2026-004", "FG-TEST-2026-004", "Dense plant-like material compressed in cellophane wrap", "Double Wrapped", "Bulk (>500g)", "Verification Pending", (now - timedelta(days=2, hours=1)).strftime("%Y-%m-%d %H:%M:%S"), (now - timedelta(days=2, hours=1)).strftime("%Y-%m-%d %H:%M:%S")),
        ("SMP-2026-005", "FG-TEST-2026-005", "Off-white residue scraped from container lid", "Plastic Specimen Cup", "Micro Trace (<1g)", "Verification Pending", (now - timedelta(days=1, hours=8)).strftime("%Y-%m-%d %H:%M:%S"), (now - timedelta(days=1, hours=8)).strftime("%Y-%m-%d %H:%M:%S")),
        ("SMP-2026-006", "FG-TEST-2026-006", "Commercial cardboard box with loose capsules", "Damaged Carton", "Medium (50-500g)", "Field Screening Complete", (now - timedelta(hours=14)).strftime("%Y-%m-%d %H:%M:%S"), (now - timedelta(hours=14)).strftime("%Y-%m-%d %H:%M:%S")),
        ("SMP-2026-007", "FG-TEST-2026-007", "Viscous yellow liquid in glass dropper vial", "Sealed Dropper", "Small (10-50ml)", "Collected", (now - timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S"), (now - timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")),
        ("SMP-2026-008", "FG-TEST-2026-008", "Pink tablets stamped with geometric logo", "Zipper Plastic Bag", "Small (1-50g)", "Field Screening Complete", (now - timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S"), (now - timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S")),
        ("SMP-2026-009", "FG-TEST-2026-009", "Dark resinous substance wrapped in parchment paper", "Parchment Paper Seal", "Medium (50-500g)", "Registered", (now - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S"), (now - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S")),
        ("SMP-2026-010", "FG-TEST-2026-010", "Sealed express parcel packet containing granular material", "Courier Bag Sealed", "Bulk (>500g)", "Registered", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S"))
    ]

    cursor.executemany('''
        INSERT INTO samples (sample_id, test_id, description, packaging_condition, quantity_category, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', demo_samples)

    # Demo Evidence Records
    demo_evidence = [
        ("EVD-2026-001", "FG-TEST-2026-001", "SMP-2026-001", "demo_sample_photo_001.jpg", "Photo of initial sealed packaging upon interdiction", (now - timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S"), "IND-MHA-8842"),
        ("EVD-2026-002", "FG-TEST-2026-001", "SMP-2026-001", "demo_test_kit_result_001.jpg", "Photo of colorimetric field kit reaction vial", (now - timedelta(days=5, minutes=-15)).strftime("%Y-%m-%d %H:%M:%S"), "IND-MHA-8842"),
        ("EVD-2026-003", "FG-TEST-2026-003", "SMP-2026-003", "demo_blister_pack_003.jpg", "Overview of confiscated pharmaceutical blister pack", (now - timedelta(days=3, hours=6)).strftime("%Y-%m-%d %H:%M:%S"), "IND-MHA-8842"),
        ("EVD-2026-004", "FG-TEST-2026-004", "SMP-2026-004", "demo_cargo_seizure_004.jpg", "Cargo bay location photo with scale bar", (now - timedelta(days=2, hours=1)).strftime("%Y-%m-%d %H:%M:%S"), "IND-MHA-3301")
    ]

    cursor.executemany('''
        INSERT INTO evidence (evidence_id, test_id, sample_id, filename, description, timestamp, uploaded_by)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', demo_evidence)

    # Demo Generated Reports
    demo_reports = [
        ("RPT-2026-001", "FG-TEST-2026-001", (now - timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S"), "Field Test FG-TEST-2026-001 verified and documented. Presumptive Positive preliminary result recorded.")
    ]

    cursor.executemany('''
        INSERT INTO reports (report_id, test_id, generated_at, content)
        VALUES (?, ?, ?, ?)
    ''', demo_reports)

    conn.commit()
