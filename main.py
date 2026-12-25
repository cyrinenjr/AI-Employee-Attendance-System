import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from pathlib import Path
from datetime import datetime

import cv2
from PIL import Image, ImageTk

from excel_manager import (
    initialize_files, save_employee, get_known_faces, record_attendance,
    load_employees, load_attendance, get_today_statistics,
    delete_employee, update_employee, export_attendance
)
from face_engine import FaceEngine
from camera import CameraManager

BASE_DIR = Path(__file__).resolve().parent
PHOTO_DIR = BASE_DIR / "employees" / "photos"

GREEN = "#577F65"
DARK_GREEN = "#3F604C"
LIGHT_GREEN = "#EAF2EC"
WHITE = "#FFFFFF"
BG = "#F5F7F5"
DARK = "#26342B"
GRAY = "#78847C"
RED = "#D9534F"


class AttendanceApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Employee Attendance System")
        self.root.geometry("1150x720")
        self.root.minsize(950, 620)
        self.root.configure(bg=BG)

        initialize_files()
        self.engine = FaceEngine()
        self.camera = None
        self.camera_running = False
        self.camera_window = None
        self.camera_label = None
        self.camera_mode = None
        self.last_saved = ""
        self.pending_employee_id = ""
        self.pending_employee_name = ""

        self.setup_style()
        self.build_layout()
        self.show_dashboard()
        self.root.protocol("WM_DELETE_WINDOW", self.close_application)

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=WHITE, foreground=DARK,
                        rowheight=32, fieldbackground=WHITE,
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=LIGHT_GREEN,
                        foreground=DARK_GREEN, font=("Segoe UI", 10, "bold"),
                        padding=8)
        style.map("Treeview", background=[("selected", GREEN)],
                  foreground=[("selected", WHITE)])
        style.configure("TEntry", padding=7)

    def build_layout(self):
        self.sidebar = tk.Frame(self.root, bg=WHITE, width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        tk.Label(self.sidebar, text="AI ATTENDANCE", bg=WHITE, fg=GREEN,
                 font=("Segoe UI", 17, "bold")).pack(pady=(35, 5))
        tk.Label(self.sidebar, text="Employee Management", bg=WHITE, fg=GRAY,
                 font=("Segoe UI", 9)).pack(pady=(0, 35))

        self.nav_button("Dashboard", self.show_dashboard)
        self.nav_button("Employees", self.show_employees)
        self.nav_button("Attendance", self.show_attendance)

        tk.Label(self.sidebar, text="AI Employee Attendance\nVersion 2.1",
                 bg=WHITE, fg=GRAY, font=("Segoe UI", 9),
                 justify="center").pack(side="bottom", pady=25)

        main = tk.Frame(self.root, bg=BG)
        main.pack(side="right", fill="both", expand=True)
        header = tk.Frame(main, bg=WHITE, height=65)
        header.pack(fill="x")
        header.pack_propagate(False)
        self.page_title = tk.Label(header, text="Dashboard", bg=WHITE,
                                   fg=DARK, font=("Segoe UI", 17, "bold"))
        self.page_title.pack(side="left", padx=30)
        tk.Label(header, text=datetime.now().strftime("%d %B %Y"),
                 bg=WHITE, fg=GRAY, font=("Segoe UI", 10)).pack(side="right", padx=30)
        self.content = tk.Frame(main, bg=BG)
        self.content.pack(fill="both", expand=True, padx=25, pady=22)

    def nav_button(self, text, command):
        tk.Button(self.sidebar, text="   " + text, command=command,
                  anchor="w", bg=WHITE, fg=DARK, activebackground=LIGHT_GREEN,
                  activeforeground=GREEN, relief="flat", bd=0,
                  font=("Segoe UI", 11), padx=20, pady=13,
                  cursor="hand2").pack(fill="x", padx=12, pady=3)

    def clear_content(self, title):
        for widget in self.content.winfo_children():
            widget.destroy()
        self.page_title.config(text=title)

    def create_table(self, parent, columns, headings, widths):
        frame = tk.Frame(parent, bg=WHITE)
        frame.pack(fill="both", expand=True)
        tree = ttk.Treeview(frame, columns=columns, show="headings")
        for col, heading, width in zip(columns, headings, widths):
            tree.heading(col, text=heading)
            tree.column(col, width=width, minwidth=70, anchor="center")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return tree

    def create_card(self, parent, title, value, subtitle):
        card = tk.Frame(parent, bg=WHITE, highlightbackground="#E3EAE4",
                        highlightthickness=1)
        card.pack(side="left", fill="both", expand=True, padx=7, pady=5)
        tk.Label(card, text=title, bg=WHITE, fg=GRAY,
                 font=("Segoe UI", 10)).pack(anchor="w", padx=18, pady=(18, 5))
        tk.Label(card, text=str(value), bg=WHITE, fg=GREEN,
                 font=("Segoe UI", 27, "bold")).pack(anchor="w", padx=18)
        tk.Label(card, text=subtitle, bg=WHITE, fg=GRAY,
                 font=("Segoe UI", 9)).pack(anchor="w", padx=18, pady=(4, 18))

    def show_dashboard(self):
        self.clear_content("Dashboard")
        stats = get_today_statistics()
        cards = tk.Frame(self.content, bg=BG)
        cards.pack(fill="x", pady=(0, 20))
        self.create_card(cards, "Total Employees", stats["total"], "Registered employees")
        self.create_card(cards, "Present Today", stats["present"], "Attendance recorded")
        self.create_card(cards, "Absent Today", stats["absent"], "No attendance recorded")
        section = tk.Frame(self.content, bg=WHITE, padx=15, pady=15)
        section.pack(fill="both", expand=True)
        tk.Label(section, text="Recent Attendance", bg=WHITE, fg=DARK,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 15))
        tree = self.create_table(section, ("id", "name", "date", "time", "status"),
                                 ("Employee ID", "Full Name", "Date", "Time", "Status"),
                                 (120, 220, 130, 120, 110))
        df = load_attendance()
        for _, row in df.tail(15).iloc[::-1].iterrows():
            tree.insert("", "end", values=(row["Employee_ID"], row["Full_Name"],
                       row["Date"], row["Time"], row["Status"]))

    def show_employees(self):
        self.clear_content("Employees")
        toolbar = tk.Frame(self.content, bg=BG)
        toolbar.pack(fill="x", pady=(0, 15))
        tk.Button(toolbar, text="+ Add Employee", command=self.register_employee,
                  bg=GREEN, fg=WHITE, relief="flat", padx=18, pady=9).pack(side="left")
        tk.Button(toolbar, text="Edit", command=self.edit_employee, bg=WHITE,
                  fg=DARK_GREEN, relief="flat", padx=18, pady=9).pack(side="left", padx=8)
        tk.Button(toolbar, text="Delete", command=self.remove_employee, bg=WHITE,
                  fg=RED, relief="flat", padx=18, pady=9).pack(side="left")
        self.employee_search = tk.StringVar()
        search = ttk.Entry(toolbar, textvariable=self.employee_search, width=25)
        search.pack(side="right", ipady=5)
        search.bind("<KeyRelease>", lambda event: self.refresh_employees())
        container = tk.Frame(self.content, bg=WHITE, padx=15, pady=15)
        container.pack(fill="both", expand=True)
        self.employee_tree = self.create_table(container, ("id", "name", "created"),
            ("Employee ID", "Full Name", "Created At"), (150, 300, 220))
        self.refresh_employees()

    def refresh_employees(self):
        if not hasattr(self, "employee_tree") or not self.employee_tree.winfo_exists():
            return
        for item in self.employee_tree.get_children():
            self.employee_tree.delete(item)
        search = self.employee_search.get().lower()
        for _, row in load_employees().iterrows():
            emp_id, name, created = str(row["Employee_ID"]), str(row["Full_Name"]), str(row["Created_At"])
            if search in emp_id.lower() or search in name.lower():
                self.employee_tree.insert("", "end", values=(emp_id, name, created))

    def selected_employee(self):
        selected = self.employee_tree.selection()
        if not selected:
            messagebox.showwarning("Selection", "Select an employee first.")
            return None
        return self.employee_tree.item(selected[0], "values")

    def edit_employee(self):
        selected = self.selected_employee()
        if not selected:
            return
        emp_id, old_name, _ = selected
        new_name = simpledialog.askstring("Edit Employee", "Enter new full name:",
                                          initialvalue=old_name, parent=self.root)
        if new_name and new_name.strip():
            try:
                update_employee(emp_id, new_name)
                self.refresh_employees()
                messagebox.showinfo("Success", "Employee updated successfully.")
            except Exception as exc:
                messagebox.showerror("Error", str(exc))

    def remove_employee(self):
        selected = self.selected_employee()
        if not selected:
            return
        emp_id, name, _ = selected
        if messagebox.askyesno("Delete Employee", f"Delete {name}?"):
            try:
                delete_employee(emp_id)
                self.refresh_employees()
                messagebox.showinfo("Success", "Employee deleted.")
            except Exception as exc:
                messagebox.showerror("Error", str(exc))

    def register_employee(self):
        emp_id = simpledialog.askstring("Employee ID", "Enter employee ID:", parent=self.root)
        if not emp_id or not emp_id.strip():
            return
        name = simpledialog.askstring("Employee Name", "Enter full name:", parent=self.root)
        if not name or not name.strip():
            return
        if emp_id.strip() in load_employees()["Employee_ID"].astype(str).values:
            messagebox.showerror("Duplicate ID", "This employee ID already exists.")
            return
        self.pending_employee_id = emp_id.strip()
        self.pending_employee_name = name.strip()
        self.open_camera_window("register")

    def open_attendance_camera(self):
        self.open_camera_window("attendance")

    def open_camera_window(self, mode):
        if self.camera_running:
            return
        self.camera_mode = mode
        self.camera = CameraManager()
        if not self.camera.open():
            self.camera = None
            messagebox.showerror("Camera Error",
                "Impossible d'ouvrir la webcam. Ferme les autres applications qui l'utilisent.")
            return

        self.camera_running = True
        self.last_saved = ""
        self.camera_window = tk.Toplevel(self.root)
        self.camera_window.title("Register Employee" if mode == "register" else "Face Recognition")
        self.camera_window.geometry("750x590")
        self.camera_window.configure(bg=BG)
        instruction = ("Place ton visage devant la caméra puis clique sur Capture."
                       if mode == "register" else "Face recognition is active.")
        tk.Label(self.camera_window, text=instruction, bg=BG, fg=DARK,
                 font=("Segoe UI", 11, "bold")).pack(pady=12)
        self.camera_label = tk.Label(self.camera_window, bg=DARK)
        self.camera_label.pack(padx=15, pady=10)
        if mode == "register":
            tk.Button(self.camera_window, text="Capture Face", command=self.capture_employee,
                      bg=GREEN, fg=WHITE, relief="flat", padx=25, pady=10).pack(pady=10)
        else:
            people = get_known_faces()
            if not people or not self.engine.train(people):
                self.stop_camera()
                messagebox.showwarning("No Employees", "Register at least one employee first.")
                return
        self.camera_window.protocol("WM_DELETE_WINDOW", self.stop_camera)
        self.update_camera_frame()

    def update_camera_frame(self):
        if not self.camera_running or self.camera_window is None:
            return
        if not self.camera_window.winfo_exists():
            self.stop_camera()
            return
        ok, frame = self.camera.read()
        if not ok:
            self.stop_camera()
            messagebox.showerror("Camera Error", "Cannot read frames from webcam.")
            return

        display = frame.copy()
        if self.camera_mode == "attendance":
            face, box = self.engine.get_face(frame)
            label, color = "Unknown", (0, 0, 255)
            if face is not None:
                person, confidence = self.engine.identify(face)
                if person:
                    label = f'{person["name"]} ({confidence:.1f})'
                    color = (50, 180, 70)
                    emp_id = person["id"]
                    if emp_id != self.last_saved:
                        if record_attendance(emp_id, person["name"]):
                            self.last_saved = emp_id
                            self.root.after(0, lambda n=person["name"]: self.show_attendance_message(n))
                        else:
                            self.last_saved = emp_id
                else:
                    self.last_saved = ""
                x, y, w, h = box
                cv2.rectangle(display, (x, y), (x+w, y+h), color, 2)
                cv2.putText(display, label, (x, max(25, y-10)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)

        rgb = cv2.cvtColor(display, cv2.COLOR_BGR2RGB)
        photo = ImageTk.PhotoImage(Image.fromarray(rgb))
        self.camera_label.configure(image=photo)
        self.camera_label.image = photo
        self.camera_window.after(40, self.update_camera_frame)

    def capture_employee(self):
        if self.camera is None:
            return
        ok, frame = self.camera.read()
        if not ok:
            messagebox.showerror("Error", "Cannot capture image.")
            return
        face, box = self.engine.get_face(frame)
        if face is None:
            messagebox.showwarning("No Face", "No face detected. Improve lighting and try again.")
            return
        emp_id = self.pending_employee_id
        photo_path = PHOTO_DIR / f"{emp_id}.jpg"
        # Save only the detected face crop to improve LBPH training.
        if not cv2.imwrite(str(photo_path), face):
            messagebox.showerror("Error", "Unable to save employee photo.")
            return
        try:
            save_employee(emp_id, self.pending_employee_name, photo_path)
            name = self.pending_employee_name
            self.stop_camera()
            messagebox.showinfo("Success", f"{name} registered successfully.")
            self.show_employees()
        except Exception as exc:
            messagebox.showerror("Registration Error", str(exc))

    def show_attendance_message(self, name):
        if self.camera_running:
            messagebox.showinfo("Attendance Recorded", f"{name} has been recorded successfully.")

    def stop_camera(self):
        self.camera_running = False
        if self.camera is not None:
            self.camera.release()
            self.camera = None
        if self.camera_window is not None:
            try:
                if self.camera_window.winfo_exists():
                    self.camera_window.destroy()
            except tk.TclError:
                pass
        self.camera_window = None
        self.camera_label = None

    def show_attendance(self):
        self.clear_content("Attendance")
        toolbar = tk.Frame(self.content, bg=BG)
        toolbar.pack(fill="x", pady=(0, 15))
        self.attendance_search = tk.StringVar()
        entry = ttk.Entry(toolbar, textvariable=self.attendance_search, width=22)
        entry.pack(side="left", ipady=5)
        entry.bind("<KeyRelease>", lambda event: self.refresh_attendance())
        self.date_filter = tk.StringVar(value="All")
        combo = ttk.Combobox(toolbar, textvariable=self.date_filter,
                             values=["All", "Today"], state="readonly", width=12)
        combo.pack(side="left", padx=8, ipady=4)
        combo.bind("<<ComboboxSelected>>", lambda event: self.refresh_attendance())
        tk.Button(toolbar, text="Start Recognition", command=self.open_attendance_camera,
                  bg=GREEN, fg=WHITE, relief="flat", padx=15, pady=9).pack(side="right")
        tk.Button(toolbar, text="Export Excel", command=self.export_history,
                  bg=WHITE, fg=DARK_GREEN, relief="flat", padx=15, pady=9).pack(side="right", padx=8)
        container = tk.Frame(self.content, bg=WHITE, padx=15, pady=15)
        container.pack(fill="both", expand=True)
        self.attendance_tree = self.create_table(container,
            ("id", "name", "date", "time", "status"),
            ("Employee ID", "Full Name", "Date", "Time", "Status"),
            (120, 230, 140, 120, 100))
        self.refresh_attendance()

    def refresh_attendance(self):
        if not hasattr(self, "attendance_tree") or not self.attendance_tree.winfo_exists():
            return
        for item in self.attendance_tree.get_children():
            self.attendance_tree.delete(item)
        df = load_attendance()
        if df.empty:
            return
        search = self.attendance_search.get().lower()
        if self.date_filter.get() == "Today":
            today = datetime.now().strftime("%Y-%m-%d")
            df = df[df["Date"].astype(str) == today]
        for _, row in df.iloc[::-1].iterrows():
            emp_id, name = str(row["Employee_ID"]), str(row["Full_Name"])
            if search in emp_id.lower() or search in name.lower():
                self.attendance_tree.insert("", "end",
                    values=(emp_id, name, row["Date"], row["Time"], row["Status"]))

    def export_history(self):
        destination = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile="attendance_export.xlsx")
        if not destination:
            return
        try:
            export_attendance(destination)
            messagebox.showinfo("Export Successful", f"Attendance exported to:\n{destination}")
        except Exception as exc:
            messagebox.showerror("Export Error", str(exc))

    def close_application(self):
        self.stop_camera()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    try:
        app = AttendanceApp(root)
    except Exception as exc:
        messagebox.showerror("Startup Error", str(exc))
        root.destroy()
        raise
    root.mainloop()
