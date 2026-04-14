"""
Classroom Hardware Camera Node
This script connects to a hardware web camera to continuously monitor a classroom.
It detects faces, queries the local attendance database, and automatically logs attendance.
"""

import cv2
import face_recognition
import sqlite3
import numpy as np
import pickle
import time
from datetime import datetime, timedelta

DATABASE = 'database/attendance.db'
CONFIDENCE_THRESHOLD = 0.6
COOLDOWN_MINUTES = 2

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
            
        distances = face_recognition.face_distance(enrolled_encodings, face_encoding)
        min_distance = np.min(distances)
        min_index = np.argmin(distances)
        
        if min_distance < (1 - CONFIDENCE_THRESHOLD):
            student_id, name = enrolled_data[min_index]
            confidence = 1 - min_distance
            return student_id, name, confidence
            
        return None, "Unknown", min_distance
        
    except Exception as e:
        print(f"Error recognizing face: {e}")
        return None, "Unknown", 0

def log_attendance(student_id, confidence):
    """Logs the student attendance safely preventing rapid back-to-back logs."""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cooldown_time = (datetime.now() - timedelta(minutes=COOLDOWN_MINUTES)).isoformat()
    
    cursor.execute('''
        SELECT COUNT(*) FROM attendance
        WHERE student_id = ? AND timestamp > ?
    ''', (student_id, cooldown_time))
    
    if cursor.fetchone()[0] == 0:
        cursor.execute('''
            INSERT INTO attendance (student_id, confidence)
            VALUES (?, ?)
        ''', (student_id, confidence))
        conn.commit()
        logged = True
    else:
        logged = False
        
    conn.close()
    return logged

def main():
    print("Initializing Classroom Camera Node...")
    # Change integer if using an external webcam (e.g. 1 or 2 instead of 0)
    # 0 is usually integrated laptop webcam, 1 is usually external USB
    video_capture = cv2.VideoCapture(0)
    
    if not video_capture.isOpened():
        print("Error: Could not open video device.")
        return

    print("Camera active. Monitoring classroom...")

    # For processing every other frame to speed up framerate
    process_this_frame = True

    while True:
        # Grab a single frame
        ret, frame = video_capture.read()
        if not ret:
            print("Failed to grab frame. Skipping...")
            continue
            
        # Resize frame of video to 1/4 size for faster face recognition processing
        small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
        
        # Only process every other frame
        if process_this_frame:
            # Find all the faces and face encodings in the current frame
            face_locations = face_recognition.face_locations(small_frame, model='hog')
            face_encodings = face_recognition.face_encodings(small_frame, face_locations)

            face_names = []
            for face_encoding in face_encodings:
                student_id, name, confidence = recognize_face(face_encoding)
                
                if student_id and confidence > CONFIDENCE_THRESHOLD:
                    if log_attendance(student_id, confidence):
                        print(f"[{datetime.now().strftime('%H:%M:%S')}] Present: {name} (Confidence: {confidence*100:.1f}%)")
                    face_names.append(name)
                else:
                    face_names.append("Unknown")

        process_this_frame = not process_this_frame
        
        # Display the results
        for (top, right, bottom, left), name in zip(face_locations, face_names):
            # Scale back up face locations since the frame we detected in was scaled to 1/4 size
            top *= 4
            right *= 4
            bottom *= 4
            left *= 4

            color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                
            # Draw a box around the face
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)

            # Draw a label with a name below the face
            cv2.rectangle(frame, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
            font = cv2.FONT_HERSHEY_DUPLEX
            cv2.putText(frame, name, (left + 6, bottom - 6), font, 0.8, (255, 255, 255), 1)

        # Display the resulting image
        cv2.imshow('Classroom Hardware Camera', frame)

        # Hit 'q' on the keyboard to quit!
        if cv2.waitKey(1) == 13:
            break

    # Release handle to the webcam
    print("Shutting down camera node...")
    video_capture.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
