import sys
import math
from PySide6.QtCore import Qt, QTimer, QPointF
from PySide6.QtGui import QPainter, QColor, QRadialGradient, QPen, QFont
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel


class JarvisOrb(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.angle = 0
        self.pulse = 0
        self.status_text = "KUTISh REJIMI"

        # Taymer: Animatsiyani 60 FPS da aylantirish uchun
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(16)

    def set_status(self, status: str):
        self.status_text = status
        self.update()

    def update_animation(self):
        self.angle += 2
        if self.angle >= 360:
            self.angle = 0
        self.pulse = math.sin(math.radians(self.angle * 2)) * 10
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        width = self.width()
        height = self.height()
        center = QPointF(width / 2, height / 2)
        base_radius = min(width, height) / 4 + self.pulse

        # 1. Orqa fondagi yonuvchi yog'du (Glow Effect)
        gradient = QRadialGradient(center, base_radius * 1.5)
        gradient.setColorAt(0, QColor(0, 217, 255, 180))
        gradient.setColorAt(0.5, QColor(0, 150, 255, 80))
        gradient.setColorAt(1, QColor(10, 15, 26, 0))
        painter.setBrush(gradient)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(center, base_radius * 1.5, base_radius * 1.5)

        # 2. Ichki yorqin sfera
        inner_gradient = QRadialGradient(center, base_radius)
        inner_gradient.setColorAt(0, QColor(255, 255, 255, 230))
        inner_gradient.setColorAt(0.4, QColor(0, 217, 255, 200))
        inner_gradient.setColorAt(1, QColor(0, 80, 180, 150))
        painter.setBrush(inner_gradient)
        painter.drawEllipse(center, base_radius, base_radius)

        # 3. Tashqi aylanuvchi halqa (Futuristik halqa)
        pen = QPen(QColor(0, 255, 234, 200), 3)
        pen.setStyle(Qt.DashLine)
        painter.setPen(pen)
        painter.save()
        painter.translate(center)
        painter.rotate(self.angle)
        painter.drawEllipse(QPointF(0, 0), base_radius * 1.2, base_radius * 1.2)
        painter.restore()


class JarvisWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("JARVIS AI")
        self.resize(500, 600)
        self.setStyleSheet("background-color: #0b0e14;")

        layout = QVBoxLayout()

        # Orb animatsiyasi
        self.orb = JarvisOrb(self)
        layout.addWidget(self.orb)

        # Holat matni (Status Label)
        self.label = QLabel("JARVIS TIZIMI TAYYOR", self)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setFont(QFont("Consolas", 14, QFont.Bold))
        self.label.setStyleSheet("color: #00f0ff; padding: 15px;")
        layout.addWidget(self.label)

        self.setLayout(layout)

    def update_status(self, text: str):
        self.label.setText(text)
        self.orb.set_status(text)