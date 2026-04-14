"""
Automated Attendance System - Flask Backend
Real-time face recognition and attendance logging
"""

import os
import cv2
import pickle
import numpy as np
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import sqlite3
import face_recognition
from werkzeug.utils import secure_filename
import io

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = 'enrolled_faces'
DATABASE = 'database/attendance.db'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
CONFIDENCE_THRESHOLD = 0.6

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs('database', exist_ok=True)

# Initialize database
def init_db():
    """Initialize SQLite database with required tables"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Students table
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
    
    # Attendance table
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

init_db()

# ==================== FACE RECOGNITION ENGINE ====================

def allowed_file(filename):
    """Check if file has allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_face_encoding(image_path):
    """Extract face encoding from image"""
    try:
        image = face_recognition.load_image_file(image_path)
        face_encodings = face_recognition.face_encodings(image)
        
        if face_encodings:
            return face_encodings[0]
        return None
    except Exception as e:
        print(f"Error extracting face encoding: {e}")
        return None

def recognize_face(face_encoding):
    """
    Recognize face by comparing with enrolled faces
    Returns: (student_id, name, confidence) or (None, "Unknown", 0)
    """
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute('SELECT id, name, face_encoding FROM students WHERE face_encoding IS NOT NULL')
        enrolled_students = cursor.fetchall()
        conn.close()
        
        if not enrolled_students:
            return None, "Unknown", 0
        
        # Compare with all enrolled faces
        enrolled_encodings = []
        enrolled_data = []
        
        for student_id, name, encoding_blob in enrolled_students:
            try:
                enrolled_encoding = pickle.loads(encoding_blob)
                enrolled_encodings.append(enrolled_encoding)
                enrolled_data.append((student_id, name))
            except:
                continue
        
        if not enrolled_encodings:
            return None, "Unknown", 0
        
        # Calculate face distances
        distances = face_recognition.face_distance(enrolled_encodings, face_encoding)
        min_distance = np.min(distances)
        min_index = np.argmin(distances)
        
        # If distance is below threshold, it's a match
        if min_distance < (1 - CONFIDENCE_THRESHOLD):
            student_id, name = enrolled_data[min_index]
            confidence = 1 - min_distance
            return student_id, name, confidence
        
        return None, "Unknown", min_distance
    
    except Exception as e:
        print(f"Error recognizing face: {e}")
        return None, "Unknown", 0

# ==================== API ENDPOINTS ====================

@app.route('/')
def index():
    """Serve the dashboard"""
    return render_template('index.html')

@app.route('/api/enroll', methods=['POST'])
def enroll_student():
    """Enroll new student with face image"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        roll_no = request.form.get('roll_no')
        name = request.form.get('name')
        email = request.form.get('email', '')
        
        if not roll_no or not name:
            return jsonify({'error': 'Roll no and name required'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type'}), 400
        
        # Save uploaded file
        filename = secure_filename(f"{roll_no}_{datetime.now().timestamp()}.jpg")
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        # Extract face encoding
        face_encoding = get_face_encoding(filepath)
        if face_encoding is None:
            os.remove(filepath)
            return jsonify({'error': 'No face detected in image'}), 400
        
        # Store in database
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO students (roll_no, name, email, face_encoding)
                VALUES (?, ?, ?, ?)
            ''', (roll_no, name, email, pickle.dumps(face_encoding)))
            
            conn.commit()
            student_id = cursor.lastrowid
            conn.close()
            
            return jsonify({
                'success': True,
                'message': f'Student {name} enrolled successfully',
                'student_id': student_id
            }), 201
        
        except sqlite3.IntegrityError:
            conn.close()
            os.remove(filepath)
            return jsonify({'error': 'Roll number already exists'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/recognize', methods=['POST'])
def recognize():
    """Recognize student from uploaded image"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type'}), 400
        
        # Save temporarily
        temp_path = f'temp_{datetime.now().timestamp()}.jpg'
        file.save(temp_path)
        
        # Extract face encoding
        face_encoding = get_face_encoding(temp_path)
        os.remove(temp_path)
        
        if face_encoding is None:
            return jsonify({'error': 'No face detected'}), 400
        
        # Recognize face
        student_id, name, confidence = recognize_face(face_encoding)
        
        # Log attendance if recognized
        if student_id:
            conn = sqlite3.connect(DATABASE)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO attendance (student_id, confidence)
                VALUES (?, ?)
            ''', (student_id, confidence))
            conn.commit()
            conn.close()
        
        return jsonify({
            'success': True,
            'student_id': student_id,
            'name': name,
            'confidence': float(confidence),
            'recognized': student_id is not None
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/students', methods=['GET'])
def get_students():
    """Get all enrolled students"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute('SELECT id, roll_no, name, email, created_at FROM students')
        students = cursor.fetchall()
        conn.close()
        
        return jsonify({
            'success': True,
            'students': [
                {
                    'id': s[0],
                    'roll_no': s[1],
                    'name': s[2],
                    'email': s[3],
                    'enrolled_at': s[4]
                }
                for s in students
            ]
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/attendance/today', methods=['GET'])
def get_today_attendance():
    """Get today's attendance"""
    try:
        today = datetime.now().date()
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT s.id, s.name, s.roll_no, a.timestamp, a.confidence
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            WHERE DATE(a.timestamp) = ?
            ORDER BY a.timestamp DESC
        ''', (today,))
        
        records = cursor.fetchall()
        conn.close()
        
        # Get unique students (first attendance of the day)
        seen = set()
        present_students = []
        for record in records:
            if record[0] not in seen:
                seen.add(record[0])
                present_students.append({
                    'id': record[0],
                    'name': record[1],
                    'roll_no': record[2],
                    'time': record[3],
                    'confidence': record[4]
                })
        
        return jsonify({
            'success': True,
            'date': str(today),
            'present_count': len(present_students),
            'records': present_students
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/attendance/report', methods=['GET'])
def get_attendance_report():
    """Get attendance report for date range"""
    try:
        start_date = request.args.get('start_date', str((datetime.now() - timedelta(days=7)).date()))
        end_date = request.args.get('end_date', str(datetime.now().date()))
        
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # Get all students
        cursor.execute('SELECT id, name, roll_no FROM students')
        students = {s[0]: {'name': s[1], 'roll_no': s[2]} for s in cursor.fetchall()}
        
        # Get attendance for date range
        cursor.execute('''
            SELECT DISTINCT student_id, DATE(timestamp)
            FROM attendance
            WHERE DATE(timestamp) BETWEEN ? AND ?
        ''', (start_date, end_date))
        
        attendance_records = cursor.fetchall()
        conn.close()
        
        # Count attendance per student
        attendance_count = {}
        for student_id, date in attendance_records:
            if student_id not in attendance_count:
                attendance_count[student_id] = 0
            attendance_count[student_id] += 1
        
        # Build report
        report = []
        for student_id, info in students.items():
            report.append({
                'id': student_id,
                'roll_no': info['roll_no'],
                'name': info['name'],
                'present': attendance_count.get(student_id, 0)
            })
        
        return jsonify({
            'success': True,
            'start_date': start_date,
            'end_date': end_date,
            'report': report
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/student/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    """Remove a student"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # Get student name before deletion
        cursor.execute('SELECT name FROM students WHERE id = ?', (student_id,))
        result = cursor.fetchone()
        
        if not result:
            conn.close()
            return jsonify({'error': 'Student not found'}), 404
        
        name = result[0]
        
        # Delete attendance records
        cursor.execute('DELETE FROM attendance WHERE student_id = ?', (student_id,))
        
        # Delete student
        cursor.execute('DELETE FROM students WHERE id = ?', (student_id,))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'Student {name} removed successfully'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/video/recognize', methods=['POST'])
def video_recognize():
    """
    Real-time video frame recognition
    Receives base64 encoded frame, returns recognition result
    """
    try:
        data = request.json
        frame_data = data.get('frame')
        
        if not frame_data:
            return jsonify({'error': 'No frame provided'}), 400
        
        # Decode base64 frame
        import base64
        nparr = np.frombuffer(base64.b64decode(frame_data), np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Detect faces in frame
        try:
            face_locations = face_recognition.face_locations(frame, model='hog')
            face_encodings = face_recognition.face_encodings(frame, face_locations)
        except:
            return jsonify({'results': []})
        
        results = []
        
        for face_encoding, face_location in zip(face_encodings, face_locations):
            student_id, name, confidence = recognize_face(face_encoding)
            
            # Log attendance if confident match
            if student_id and confidence > CONFIDENCE_THRESHOLD:
                # Check if already logged in last 2 minutes
                conn = sqlite3.connect(DATABASE)
                cursor = conn.cursor()
                two_min_ago = (datetime.now() - timedelta(minutes=2)).isoformat()
                
                cursor.execute('''
                    SELECT COUNT(*) FROM attendance
                    WHERE student_id = ? AND timestamp > ?
                ''', (student_id, two_min_ago))
                
                if cursor.fetchone()[0] == 0:
                    cursor.execute('''
                        INSERT INTO attendance (student_id, confidence)
                        VALUES (?, ?)
                    ''', (student_id, confidence))
                    conn.commit()
                
                conn.close()
            
            results.append({
                'name': name,
                'student_id': student_id,
                'confidence': float(confidence),
                'location': face_location,
                'recognized': student_id is not None
            })
        
        return jsonify({
            'success': True,
            'results': results,
            'faces_detected': len(face_locations)
        })
    
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get general statistics"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # Total students
        cursor.execute('SELECT COUNT(*) FROM students')
        total_students = cursor.fetchone()[0]
        
        # Today's attendance
        today = datetime.now().date()
        cursor.execute('''
            SELECT COUNT(DISTINCT student_id)
            FROM attendance
            WHERE DATE(timestamp) = ?
        ''', (today,))
        today_present = cursor.fetchone()[0]
        
        # Total attendance records
        cursor.execute('SELECT COUNT(*) FROM attendance')
        total_records = cursor.fetchone()[0]
        
        conn.close()
        
        return jsonify({
            'success': True,
            'total_students': total_students,
            'today_present': today_present,
            'today_absent': max(0, total_students - today_present),
            'total_records': total_records
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
