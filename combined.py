import cv2
import face_recognition
import os
import numpy as np
import dlib
from scipy.spatial import distance
from imutils import face_utils
from datetime import datetime

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

# =====================
# LOAD FACE DATA
# =====================
path = 'faces'
images = []
classNames = []

for file in os.listdir(path):
    img = cv2.imread(f'{path}/{file}')
    images.append(img)
    classNames.append(os.path.splitext(file)[0].upper())

def findEncodings(images):
    encodeList = []
    for img in images:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        encodes = face_recognition.face_encodings(img)
        if len(encodes) > 0:
            encodeList.append(encodes[0])
    return encodeList

encodeListKnown = findEncodings(images)
print("Encoding Complete")

# =====================
# EXCEL SETUP (STYLED + DATE-WISE)
# =====================
file_name = "Attendance_Report.xlsx"
today = datetime.now().strftime("%Y-%m-%d")

if not os.path.exists(file_name):
    wb = Workbook()
else:
    wb = load_workbook(file_name)

if today in wb.sheetnames:
    ws = wb[today]
else:
    ws = wb.create_sheet(title=today)

    # ===== TITLE =====
    ws.merge_cells('A1:E1')
    title_cell = ws['A1']
    title_cell.value = f"SMART CLASSROOM REPORT - {today}"
    title_cell.font = Font(size=16, bold=True)
    title_cell.alignment = Alignment(horizontal='center')

    # ===== HEADERS =====
    headers = ["Name", "Attendance", "Status", "Drowsy Count", "Active Count"]
    ws.append(headers)

    header_fill = PatternFill(start_color="4F81BD", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")

    for col in range(1, 6):
        cell = ws.cell(row=2, column=col)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    # ===== STUDENT LIST =====
    for name in classNames:
        ws.append([name, "Absent", "-", 0, 0])

    # ===== COLUMN WIDTH =====
    ws.column_dimensions['A'].width = 20
    ws.column_dimensions['B'].width = 15
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 18
    ws.column_dimensions['E'].width = 18

    wb.save(file_name)

# =====================
# UPDATE EXCEL FUNCTION
# =====================
def update_excel(name, status):
    wb = load_workbook(file_name)
    ws = wb[today]

    row = None
    for r in range(3, ws.max_row + 1):
        if ws.cell(row=r, column=1).value == name:
            row = r
            break

    if row:
        ws.cell(row=row, column=2).value = "Present"

        drowsy = ws.cell(row=row, column=4).value
        active = ws.cell(row=row, column=5).value

        if status == "Drowsy":
            drowsy += 1
        else:
            active += 1

        ws.cell(row=row, column=4).value = drowsy
        ws.cell(row=row, column=5).value = active

        final_status = "Sleepy" if drowsy > active else "Attentive"
        ws.cell(row=row, column=3).value = final_status

        # ===== COLOR STYLING =====
        green = PatternFill(start_color="C6EFCE", fill_type="solid")
        red = PatternFill(start_color="FFC7CE", fill_type="solid")

        if final_status == "Attentive":
            ws.cell(row=row, column=3).fill = green
        else:
            ws.cell(row=row, column=3).fill = red

        if ws.cell(row=row, column=2).value == "Present":
            ws.cell(row=row, column=2).fill = green

    wb.save(file_name)

# =====================
# DROWSINESS SETUP
# =====================
def eye_aspect_ratio(eye):
    A = distance.euclidean(eye[1], eye[5])
    B = distance.euclidean(eye[2], eye[4])
    C = distance.euclidean(eye[0], eye[3])
    return (A + B) / (2.0 * C)

detector = dlib.get_frontal_face_detector()
predictor = dlib.shape_predictor("shape_predictor_68_face_landmarks.dat")

(lStart, lEnd) = face_utils.FACIAL_LANDMARKS_IDXS["left_eye"]
(rStart, rEnd) = face_utils.FACIAL_LANDMARKS_IDXS["right_eye"]

EAR_THRESHOLD = 0.25
FRAME_LIMIT = 15
counter = 0

# =====================
# CAMERA
# =====================
cap = cv2.VideoCapture(0)
process_this_frame = True

while True:
    success, img = cap.read()

    imgSmall = cv2.resize(img, (0,0), None, 0.25, 0.25)
    imgRGB = cv2.cvtColor(imgSmall, cv2.COLOR_BGR2RGB)

    # ===== FACE RECOGNITION =====
    if process_this_frame:
        facesCurFrame = face_recognition.face_locations(imgRGB)
        encodesCurFrame = face_recognition.face_encodings(imgRGB, facesCurFrame)

    process_this_frame = not process_this_frame

    # ===== DROWSINESS =====
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = detector(gray)

    status = "Attentive"

    for face in faces:
        shape = predictor(gray, face)
        shape = face_utils.shape_to_np(shape)

        leftEye = shape[lStart:lEnd]
        rightEye = shape[rStart:rEnd]

        ear = (eye_aspect_ratio(leftEye) + eye_aspect_ratio(rightEye)) / 2.0

        if ear < EAR_THRESHOLD:
            counter += 1
            status = "Drowsy"
        else:
            counter = 0
            status = "Attentive"

        if counter >= FRAME_LIMIT:
            cv2.putText(img, "DROWSY!", (50,80),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 3)

        cv2.putText(img, f"EAR: {ear:.2f}", (300,50),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,0), 2)

    # ===== DRAW + UPDATE =====
    for encodeFace, faceLoc in zip(encodesCurFrame, facesCurFrame):
        matches = face_recognition.compare_faces(encodeListKnown, encodeFace)
        faceDis = face_recognition.face_distance(encodeListKnown, encodeFace)

        matchIndex = np.argmin(faceDis)

        if matches[matchIndex]:
            name = classNames[matchIndex]

            y1,x2,y2,x1 = faceLoc
            y1,x2,y2,x1 = y1*4, x2*4, y2*4, x1*4

            cv2.rectangle(img,(x1,y1),(x2,y2),(0,255,0),2)
            cv2.putText(img,name,(x1,y1-10),
                        cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,255,0),2)

            update_excel(name, status)

    cv2.imshow('Smart Classroom System', img)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()