import cv2
import numpy as np
from pathlib import Path


class FaceEngine:
    """
    Reconnaissance faciale OpenCV LBPH.
    Pas de dlib ni de face_recognition.
    Une photo frontale par employé est utilisée pour entraîner le modèle.
    """

    def __init__(self, threshold=75):
        if not hasattr(cv2, "face"):
            raise RuntimeError(
                "Le module cv2.face est absent. Installe opencv-contrib-python "
                "et désinstalle opencv-python."
            )
        self.detector = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        if self.detector.empty():
            raise RuntimeError("Impossible de charger le détecteur de visage OpenCV.")
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.threshold = threshold
        self.labels = {}
        self.trained = False

    def get_face(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.detector.detectMultiScale(
            gray, scaleFactor=1.2, minNeighbors=5, minSize=(70, 70)
        )
        if len(faces) == 0:
            return None, None
        x, y, w, h = max(faces, key=lambda item: item[2] * item[3])
        crop = gray[y:y+h, x:x+w]
        crop = cv2.resize(crop, (200, 200))
        return crop, (int(x), int(y), int(w), int(h))

    def get_embedding(self, frame):
        # Interface conservée pour simplifier l'intégration dans l'application.
        return self.get_face(frame)

    def train(self, people):
        samples, labels = [], []
        self.labels = {}
        label_id = 0

        for person in people:
            path = Path(person["photo"])
            if not path.exists():
                continue
            image = cv2.imread(str(path))
            if image is None:
                continue
            face, _ = self.get_face(image)
            if face is None:
                # La photo enregistrée peut déjà être un crop de visage.
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
                face = cv2.resize(gray, (200, 200))
            samples.append(face)
            labels.append(label_id)
            self.labels[label_id] = person
            label_id += 1

        if not samples:
            self.trained = False
            return False
        self.recognizer.train(samples, np.array(labels, dtype=np.int32))
        self.trained = True
        return True

    def identify(self, face, known_faces=None):
        if face is None or not self.trained:
            return None, None
        label, confidence = self.recognizer.predict(face)
        person = self.labels.get(int(label))
        if person is None or confidence > self.threshold:
            return None, float(confidence)
        # LBPH: une distance plus faible signifie une meilleure correspondance.
        return person, float(confidence)
