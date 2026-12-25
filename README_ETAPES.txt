AI EMPLOYEE ATTENDANCE - VERSION CORRIGEE

1) Installe Python 3.11 64-bit depuis python.org.
   Pendant l'installation, coche "Add Python to PATH".
   (Ne supprime pas ton ancien Python 3.15.)

2) Ouvre le dossier AI_Employee_Attendance_Corrected dans VS Code.

3) Ouvre Terminal > New Terminal. Vérifie Python :
   py -3.11 --version

4) Crée l'environnement virtuel :
   py -3.11 -m venv .venv

5) Active-le dans PowerShell :
   .\.venv\Scripts\Activate.ps1

   Si PowerShell bloque l'activation, exécute une seule fois :
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   puis relance :
   .\.venv\Scripts\Activate.ps1

6) Mets pip à jour :
   python -m pip install --upgrade pip

7) Installe les dépendances :
   python -m pip install -r requirements.txt

8) Lance l'application :
   python main.py

IMPORTANT :
- Ne lance pas avec un interpréteur Python différent de .venv.
- Dans VS Code : Ctrl+Shift+P > Python: Select Interpreter >
  choisis le Python du dossier .venv.
- Les fichiers employees.xlsx et attendance.xlsx sont créés automatiquement.
- Les photos sont enregistrées dans employees/photos.
- Tu n'as pas besoin de créer un fichier Excel manuellement.
- Cette version n'utilise plus dlib / face_recognition.
- Utilise une photo de visage nette, de face et avec un bon éclairage.
- La reconnaissance LBPH est une méthode classique et peut être moins robuste
  qu'un modèle moderne. Ajuste le seuil dans face_engine.py si nécessaire.
