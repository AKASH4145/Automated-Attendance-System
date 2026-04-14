# 📸 Automated Attendance System using Face Recognition

A real-time face recognition system that automatically logs student attendance from a live camera feed. Built with OpenCV, face_recognition, Flask, and SQLite.

---

## 🎯 Features

✅ **Real-time Face Recognition** - Instantly recognizes enrolled students from camera feed  
✅ **Automated Logging** - Attendance logged automatically without manual entry  
✅ **Web Dashboard** - Beautiful, responsive interface for monitoring & management  
✅ **Student Enrollment** - Easy enrollment with photo capture and validation  
✅ **Attendance Reports** - View attendance records and generate date-range reports  
✅ **Statistics** - Real-time stats: present today, absent, attendance percentage  
✅ **Multi-face Detection** - Detect and recognize multiple students simultaneously  
✅ **Confidence Scoring** - Shows confidence level for each recognition  
✅ **Duplicate Prevention** - Prevents marking same student twice within 2 minutes  

---

## 📋 System Requirements

### Hardware
- Webcam/USB camera
- Dual-core processor (minimum)
- 4GB RAM recommended
- 500MB free disk space

### Software
- Python 3.8 or higher
- Windows/macOS/Linux
- Modern web browser (Chrome, Firefox, Edge)

---

## 🚀 Quick Start Guide

### Step 1: Install Python & Git

**Windows:**
```bash
# Download from python.org and add to PATH
python --version  # Should show 3.8+
```

**macOS:**
```bash
brew install python3
python3 --version
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install python3 python3-pip
python3 --version
```

### Step 2: Clone/Download the Project

```bash
# Create project directory
mkdir attendance-system
cd attendance-system

# Copy all project files into this directory
# Files needed:
# - app.py
# - requirements.txt
# - index.html
# - script.js
# - enroll_students.py
```

### Step 3: Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` prefix in terminal.

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

⚠️ **Note**: This may take 5-10 minutes on first install (dlib is large)

### Step 5: Create Required Directories

```bash
mkdir database
mkdir enrolled_faces
mkdir templates
```

### Step 6: Move Frontend Files

```bash
# Move HTML to templates folder (Flask requirement)
mv index.html templates/
# Keep script.js in templates folder too
mv script.js templates/
```

Updated file structure:
```
attendance-system/
├── app.py
├── requirements.txt
├── enroll_students.py
├── database/
├── enrolled_faces/
└── templates/
    ├── index.html
    └── script.js
```

### Step 7: Run the Application

```bash
python app.py
```

You should see:
```
* Running on http://0.0.0.0:5000
* Press CTRL+C to quit
```

### Step 8: Open in Browser

Visit: **http://localhost:5000**

---

## 📝 Enrollment Workflow

### Method 1: Web Interface (Easiest)

1. Open dashboard
2. Click **"+ Add Student"** button
3. Fill in:
   - Roll Number (unique ID)
   - Full Name
   - Email (optional)
4. Upload clear face photo (good lighting, frontal view)
5. Click **"Enroll Student"**
6. Repeat for all students

### Method 2: Interactive Script

```bash
python enroll_students.py
```

Follow prompts to:
- Enter student details
- Provide image path
- Enroll individual student

### Method 3: Bulk Enrollment from CSV

Create `students.csv`:
```csv
roll_no,name,email,image_path
2024001,John Doe,john@college.edu,path/to/john.jpg
2024002,Jane Smith,jane@college.edu,path/to/jane.jpg
2024003,Bob Johnson,bob@college.edu,path/to/bob.jpg
```

Then run:
```bash
python enroll_students.py --csv students.csv
```

---

## 🎥 Using the System

### Monitoring Attendance

1. Open Dashboard → **Monitor** tab
2. Click **"Start Camera"**
3. Position students in front of camera
4. System automatically detects and logs attendance
5. See real-time updates in:
   - Live feed with green bounding boxes
   - Today's attendance list
   - Statistics panel

### Key Indicators

🟢 **Green Box** = Recognized student (enrolled)  
🔴 **Red Box** = Unknown/unrecognized face  
**Confidence Score** = Match reliability (60-100%)

### Checking Records

1. Go to **Records** tab
2. Select date range
3. Click **"Generate Report"**
4. View attendance table with:
   - Student roll number and name
   - Days present in range
   - Attendance percentage

---

## 🔧 Configuration & Tuning

### Adjust Recognition Confidence

Edit `app.py`, find:
```python
CONFIDENCE_THRESHOLD = 0.6  # Line ~30
```

- **Lower (0.4-0.5)**: More matches but more false positives
- **Higher (0.7-0.8)**: Fewer false positives but might miss some

### Optimize for Your Environment

#### Problem: "No faces detected"
```python
# In app.py, modify face detection:
face_locations = face_recognition.face_locations(frame, model='cnn')
# Instead of 'hog' - slower but more accurate
```

#### Problem: False positives (wrong student recognized)
```python
# Increase threshold:
CONFIDENCE_THRESHOLD = 0.7  # From 0.6

# Or add more enrolled photos per student with:
# - Different angles
# - Different lighting conditions
# - Different expressions
```

#### Problem: Slow performance
```python
# In script.js, adjust frame processing speed:
recognitionInterval = setInterval(processFrame, 1000);  // From 500ms
# Process fewer frames per second
```

---

## 📊 Database Schema

### students table
```sql
id              - Auto-increment primary key
roll_no         - Unique student ID
name            - Full name
email           - Email address
face_encoding   - Binary face vector (128-D)
created_at      - Enrollment timestamp
```

### attendance table
```sql
id              - Auto-increment primary key
student_id      - Foreign key to students
timestamp       - When attendance was marked
confidence      - Recognition confidence (0-1)
```

### Example Queries

```sql
-- Today's attendance
SELECT s.name, COUNT(*) as count
FROM attendance a
JOIN students s ON a.student_id = s.id
WHERE DATE(a.timestamp) = DATE('now')
GROUP BY s.name;

-- Attendance report for date range
SELECT s.roll_no, s.name, COUNT(DISTINCT DATE(a.timestamp)) as days_present
FROM students s
LEFT JOIN attendance a ON s.id = a.student_id
WHERE a.timestamp BETWEEN '2024-01-01' AND '2024-01-31'
GROUP BY s.id;

-- Students with >90% attendance
SELECT s.name, COUNT(*) as days_present, 
       ROUND(COUNT(*)*100.0/30, 2) as attendance_percent
FROM attendance a
JOIN students s ON a.student_id = s.id
WHERE a.timestamp >= date('now', '-30 days')
GROUP BY s.id
HAVING COUNT(*) >= 27;
```

---

## 🛡️ Troubleshooting

### "No module named 'face_recognition'"
```bash
# Reinstall dependencies
pip install --upgrade face_recognition
```

### "Camera access denied"
- Allow camera access in OS settings
- Run application with admin privileges
- Try different camera (if multiple available)

### "Port 5000 already in use"
```python
# Change port in app.py, last line:
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)  # Changed from 5000
```

### "No faces detected in enrollment"
- Ensure good lighting
- Position face clearly in center
- Use high-resolution camera
- Ensure face is not partially obscured

### "False negatives (enrolled student not recognized)"
- Enroll with different lighting conditions
- Enroll with multiple angles
- Increase photo resolution
- Ensure camera angle matches enrollment angle

### "High false positive rate"
- Increase CONFIDENCE_THRESHOLD to 0.7 or 0.8
- Add more unique faces to database
- Improve lighting conditions

### Dashboard not loading
```bash
# Check if backend is running
curl http://localhost:5000/api/stats

# Restart Flask
# Press CTRL+C and run: python app.py
```

### Files not found
```bash
# Ensure directory structure:
pwd  # Should show .../attendance-system

ls -la  # Should show:
# app.py
# requirements.txt
# enroll_students.py
# database/ (directory)
# enrolled_faces/ (directory)
# templates/ (directory with index.html, script.js)
```

---

## 📈 Performance Tips

### For Large Classes (100+ students)

1. **Increase processing speed**
```python
# Process every 2nd frame
if frame_count % 2 == 0:
    process_frame()
```

2. **Index database**
```sql
CREATE INDEX idx_student_id ON attendance(student_id);
CREATE INDEX idx_timestamp ON attendance(timestamp);
```

3. **Reduce video resolution**
```python
stream = await navigator.mediaDevices.getUserMedia({
    video: { width: 320, height: 240 }  # Smaller resolution
});
```

### For Multiple Cameras

Create separate Flask instances on different ports:
```python
# camera1.py - Port 5001
# camera2.py - Port 5002
```

---

## 🔐 Security & Privacy

### Data Protection

✅ **Face encodings only** - Raw images not stored  
✅ **Secure database** - Use authentication in production  
✅ **Local processing** - No cloud uploads  
✅ **HTTPS** - Use SSL in production  

### Recommendations

1. **Get Student Consent**
   - Send parent notification
   - Explain system usage
   - Allow opt-out option

2. **Backup Database**
```bash
cp database/attendance.db database/attendance.backup.db
```

3. **Secure enrolled_faces folder**
```bash
chmod 700 enrolled_faces/  # Linux/macOS
# Or use Windows file permissions
```

4. **Production Deployment**
```bash
# Use production WSGI server
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

---

## 📚 API Documentation

### GET /api/stats
Get system statistics
```bash
curl http://localhost:5000/api/stats
# Returns: total_students, today_present, today_absent, total_records
```

### POST /api/enroll
Enroll new student (multipart form-data)
```bash
curl -X POST http://localhost:5000/api/enroll \
  -F "roll_no=2024001" \
  -F "name=John Doe" \
  -F "email=john@college.edu" \
  -F "file=@/path/to/photo.jpg"
```

### GET /api/students
Get all enrolled students
```bash
curl http://localhost:5000/api/students
```

### GET /api/attendance/today
Get today's attendance
```bash
curl http://localhost:5000/api/attendance/today
```

### GET /api/attendance/report
Get attendance report for date range
```bash
curl "http://localhost:5000/api/attendance/report?start_date=2024-01-01&end_date=2024-01-31"
```

### POST /api/video/recognize
Real-time frame recognition
```bash
curl -X POST http://localhost:5000/api/video/recognize \
  -H "Content-Type: application/json" \
  -d '{"frame":"base64_encoded_image"}'
```

### DELETE /api/student/<id>
Remove a student
```bash
curl -X DELETE http://localhost:5000/api/student/1
```

---

## 🚀 Advanced Features to Add

### Email Notifications
```python
# Send daily attendance summary to parents
from flask_mail import Mail, Message
```

### SMS Alerts
```python
# High absence alert to parents
import twilio.rest
```

### Biometric Fusion
```python
# Combine with fingerprint or iris recognition
# For higher security
```

### Cloud Backup
```python
# Backup to Google Drive, AWS S3, etc.
import boto3
```

### Mobile App
```python
# Android/iOS app for instant notifications
# Using React Native or Flutter
```

### Advanced Analytics
```python
# Attendance trends, predictions
# Using matplotlib, pandas
```

---

## 🐛 Known Limitations

- Accuracy varies with lighting conditions
- Performance depends on hardware
- Large classes may need optimization
- False positives possible with similar faces
- Enrollment photos should be clear and frontal

---

## 📞 Support & Contribution

### Getting Help
1. Check troubleshooting section above
2. Review error messages in terminal
3. Check Flask debug mode for detailed errors

### Contributing
- Fork the repository
- Create feature branch
- Submit pull request with improvements

---

## 📄 License

This project is provided as-is for educational purposes.

---

## 🎓 Learning Resources

- **face_recognition library**: https://github.com/ageitgey/face_recognition
- **OpenCV tutorials**: https://docs.opencv.org/master/d9/df8/tutorial_root.html
- **Flask documentation**: https://flask.palletsprojects.com/
- **SQLite guide**: https://www.sqlite.org/docs.html
- **dlib documentation**: http://dlib.net/python/index.html

---

## 📋 Checklist Before First Use

- [ ] Python 3.8+ installed
- [ ] Virtual environment created and activated
- [ ] Requirements installed successfully
- [ ] Directory structure created (database, enrolled_faces, templates)
- [ ] Files in correct locations (app.py, index.html, script.js)
- [ ] Webcam tested and working
- [ ] Port 5000 is available
- [ ] At least 2-3 students enrolled
- [ ] Good lighting in the room
- [ ] Browser console shows no errors

---

## 💡 Tips for Best Results

1. **Enrollment Photos**
   - Use clear, well-lit photos
   - Face should be centered
   - Neutral expression preferred
   - No glasses or makeup changes between enrollment and use

2. **Camera Setup**
   - Position camera at eye level
   - Ensure good lighting (avoid backlighting)
   - Keep distance consistent
   - Clean camera lens regularly

3. **System Tuning**
   - Start with default confidence threshold
   - Adjust based on false positive rate
   - Monitor accuracy for first week
   - Fine-tune as needed

4. **Maintenance**
   - Back up database daily
   - Review logs for errors
   - Update student photos annually
   - Clean camera regularly

---

**Happy attendance tracking! 📊✨**

