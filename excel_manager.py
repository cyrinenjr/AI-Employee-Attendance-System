from pathlib import Path
from datetime import datetime
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "employees"
PHOTO_DIR = DATA_DIR / "photos"
EMPLOYEES_FILE = BASE_DIR / "employees.xlsx"
ATTENDANCE_FILE = BASE_DIR / "attendance.xlsx"

EMPLOYEE_COLUMNS = ["Employee_ID", "Full_Name", "Photo", "Created_At"]
ATTENDANCE_COLUMNS = ["Employee_ID", "Full_Name", "Date", "Time", "Status"]


def initialize_files():
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    if not EMPLOYEES_FILE.exists():
        pd.DataFrame(columns=EMPLOYEE_COLUMNS).to_excel(EMPLOYEES_FILE, index=False)
    if not ATTENDANCE_FILE.exists():
        pd.DataFrame(columns=ATTENDANCE_COLUMNS).to_excel(ATTENDANCE_FILE, index=False)


def load_employees():
    initialize_files()
    df = pd.read_excel(EMPLOYEES_FILE, dtype={"Employee_ID": str})
    for col in EMPLOYEE_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    return df[EMPLOYEE_COLUMNS].fillna("")


def load_attendance():
    initialize_files()
    df = pd.read_excel(ATTENDANCE_FILE, dtype={"Employee_ID": str})
    for col in ATTENDANCE_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    return df[ATTENDANCE_COLUMNS].fillna("")


def save_employee(employee_id, full_name, photo_path):
    df = load_employees()
    employee_id = str(employee_id).strip()
    if employee_id in df["Employee_ID"].astype(str).values:
        raise ValueError("Cet identifiant existe déjà.")
    row = {
        "Employee_ID": employee_id,
        "Full_Name": full_name.strip(),
        "Photo": str(photo_path),
        "Created_At": datetime.now().strftime("%Y-%m-%d %H:%M")
    }
    pd.concat([df, pd.DataFrame([row])], ignore_index=True).to_excel(EMPLOYEES_FILE, index=False)


def update_employee(employee_id, new_name):
    df = load_employees()
    mask = df["Employee_ID"].astype(str) == str(employee_id)
    if not mask.any():
        raise ValueError("Employé introuvable.")
    df.loc[mask, "Full_Name"] = new_name.strip()
    df.to_excel(EMPLOYEES_FILE, index=False)


def delete_employee(employee_id):
    df = load_employees()
    row = df[df["Employee_ID"].astype(str) == str(employee_id)]
    if row.empty:
        raise ValueError("Employé introuvable.")
    photo = str(row.iloc[0]["Photo"])
    df = df[df["Employee_ID"].astype(str) != str(employee_id)]
    df.to_excel(EMPLOYEES_FILE, index=False)
    try:
        p = Path(photo)
        if p.exists():
            p.unlink()
    except OSError:
        pass


def get_known_faces():
    people = []
    for _, row in load_employees().iterrows():
        photo = str(row["Photo"])
        if photo and Path(photo).exists():
            people.append({
                "id": str(row["Employee_ID"]),
                "name": str(row["Full_Name"]),
                "photo": photo
            })
    return people


def record_attendance(employee_id, full_name):
    df = load_attendance()
    today = datetime.now().strftime("%Y-%m-%d")
    already = (
        (df["Employee_ID"].astype(str) == str(employee_id)) &
        (df["Date"].astype(str) == today)
    ).any()
    if already:
        return False
    now = datetime.now()
    row = {
        "Employee_ID": str(employee_id),
        "Full_Name": full_name,
        "Date": now.strftime("%Y-%m-%d"),
        "Time": now.strftime("%H:%M:%S"),
        "Status": "Present"
    }
    pd.concat([df, pd.DataFrame([row])], ignore_index=True).to_excel(ATTENDANCE_FILE, index=False)
    return True


def get_today_statistics():
    employees = load_employees()
    attendance = load_attendance()
    today = datetime.now().strftime("%Y-%m-%d")
    present_ids = set(attendance.loc[attendance["Date"].astype(str) == today, "Employee_ID"].astype(str))
    total = len(employees)
    present = len(present_ids)
    return {"total": total, "present": present, "absent": max(0, total - present)}


def export_attendance(destination=None):
    df = load_attendance()
    if destination is None:
        destination = BASE_DIR / f"attendance_export_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    df.to_excel(destination, index=False)
    return str(destination)
