"""
Standalone Enrollment Script
Use this to enroll students directly from the command line before running the web interface
"""

import os
import sys
import sqlite3
import pickle
import face_recognition
from pathlib import Path
from PIL import Image

DATABASE = 'database/attendance.db'
ENROLLED_FACES_DIR = 'enrolled_faces'

def init_db():
    """Initialize database if not exists"""
    os.makedirs('database', exist_ok=True)
    os.makedirs(ENROLLED_FACES_DIR, exist_ok=True)
    
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT,
            face_encoding BLOB,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            confidence FLOAT,
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
    ''')
    
    conn.commit()
    conn.close()

def get_face_encoding(image_path):
    """Extract face encoding from image"""
    try:
        # Load and validate image
        image = Image.open(image_path)
        
        # Load for face detection
        image_data = face_recognition.load_image_file(image_path)
        face_encodings = face_recognition.face_encodings(image_data)
        
        if not face_encodings:
            print(f"❌ No face detected in {image_path}")
            return None
        
        if len(face_encodings) > 1:
            print(f"⚠️  Multiple faces detected in {image_path}, using the first one")
        
        return face_encodings[0]
    
    except Exception as e:
        print(f"❌ Error processing image {image_path}: {e}")
        return None

def enroll_student(roll_no, name, email, image_path):
    """Enroll a single student"""
    
    # Validate image exists
    if not os.path.exists(image_path):
        print(f"❌ Image not found: {image_path}")
        return False
    
    # Extract face encoding
    print(f"Processing image for {name}...", end=" ")
    face_encoding = get_face_encoding(image_path)
    
    if face_encoding is None:
        return False
    
    # Store in database
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO students (roll_no, name, email, face_encoding)
            VALUES (?, ?, ?, ?)
        ''', (roll_no, name, email, pickle.dumps(face_encoding)))
        
        conn.commit()
        student_id = cursor.lastrowid
        conn.close()
        
        print(f"✅ Enrolled {name} (ID: {student_id})")
        return True
    
    except sqlite3.IntegrityError:
        print(f"❌ Roll number {roll_no} already exists")
        return False
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False

def bulk_enroll_from_csv(csv_file):
    """
    Bulk enroll from CSV file
    Format: roll_no,name,email,image_path
    """
    import csv
    
    if not os.path.exists(csv_file):
        print(f"❌ CSV file not found: {csv_file}")
        return
    
    enrolled = 0
    failed = 0
    
    print(f"📋 Reading from {csv_file}...")
    
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if enroll_student(
                row['roll_no'],
                row['name'],
                row.get('email', ''),
                row['image_path']
            ):
                enrolled += 1
            else:
                failed += 1
    
    print(f"\n📊 Results: {enrolled} enrolled, {failed} failed")

def list_enrolled_students():
    """List all enrolled students"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute('SELECT id, roll_no, name, email FROM students')
        students = cursor.fetchall()
        conn.close()
        
        if not students:
            print("No students enrolled yet")
            return
        
        print("\n📋 Enrolled Students:")
        print("-" * 70)
        print(f"{'ID':<5} {'Roll No':<12} {'Name':<25} {'Email':<25}")
        print("-" * 70)
        
        for student in students:
            sid, roll, name, email = student
            print(f"{sid:<5} {roll:<12} {name:<25} {email or 'N/A':<25}")
        
        print("-" * 70)
        print(f"Total: {len(students)} students")
    
    except Exception as e:
        print(f"Error: {e}")

def interactive_enrollment():
    """Interactive enrollment mode"""
    print("\n🎓 Student Enrollment System")
    print("=" * 50)
    
    while True:
        print("\nOptions:")
        print("1. Enroll single student")
        print("2. Bulk enroll from CSV")
        print("3. List all students")
        print("4. Exit")
        
        choice = input("\nSelect option (1-4): ").strip()
        
        if choice == '1':
            roll_no = input("Enter roll number: ").strip()
            name = input("Enter student name: ").strip()
            email = input("Enter email (optional): ").strip()
            image_path = input("Enter image path: ").strip()
            
            if enroll_student(roll_no, name, email, image_path):
                print("✅ Successfully enrolled!")
            else:
                print("❌ Enrollment failed")
        
        elif choice == '2':
            csv_file = input("Enter CSV file path: ").strip()
            bulk_enroll_from_csv(csv_file)
        
        elif choice == '3':
            list_enrolled_students()
        
        elif choice == '4':
            print("Goodbye!")
            break
        
        else:
            print("Invalid option")

def main():
    """Main entry point"""
    init_db()
    
    # Command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == '--csv' and len(sys.argv) > 2:
            bulk_enroll_from_csv(sys.argv[2])
        elif sys.argv[1] == '--list':
            list_enrolled_students()
        elif sys.argv[1] == '--help':
            print("""
Usage:
  python enroll_students.py              # Interactive mode
  python enroll_students.py --list       # List all students
  python enroll_students.py --csv FILE   # Bulk enroll from CSV
            """)
        else:
            print("Unknown option. Use --help for usage.")
    else:
        interactive_enrollment()

if __name__ == '__main__':
    main()
