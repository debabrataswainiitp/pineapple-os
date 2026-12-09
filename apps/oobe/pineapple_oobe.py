"""Pineapple OS First-Boot Experience (OOBE).

Flow:
  1. Animated macOS-style "hello" sweep reveal
  2. Smooth cross-fade to "pineapple os" in lowercase with NVIDIA-green Pineapple logo
  3. Account creation form with optional password (can skip password for passwordless login)
  4. Provisioning & transition into macOS-styled KDE Plasma + Plank desktop
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PyQt6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    pyqtProperty,
)
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.theme import (  # noqa: E402
    DEVELOPER_BIO,
    DEVELOPER_NAME,
    NVIDIA_GREEN,
    NVIDIA_GREEN_BRIGHT,
    OS_DISPLAY_LOWER,
    find_asset,
)
from oobe.system_setup import (  # noqa: E402
    UserSetupRequest,
    provision_user_and_finish_oobe,
    sanitize_username,
)


class AnimatedHelloWidget(QWidget):
    """Renders a macOS-inspired animated left-to-right cursive 'hello' reveal."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._reveal = 0.0
        self.setMinimumSize(620, 180)

    @pyqtProperty(float)
    def reveal(self) -> float:
        return self._reveal

    @reveal.setter
    def reveal(self, value: float) -> None:
        self._reveal = max(0.0, min(1.0, value))
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        w, h = self.width(), self.height()
        clip_w = w * self._reveal
        painter.setClipRect(QRectF(0, 0, clip_w, h))

        font = QFont("DejaVu Sans", 88)
        font.setItalic(True)
        font.setWeight(QFont.Weight.Light)
        painter.setFont(font)

        grad = QLinearGradient(0, 0, w, h)
        grad.setColorAt(0.0, QColor("#FFFFFF"))
        grad.setColorAt(0.55, QColor(NVIDIA_GREEN_BRIGHT))
        grad.setColorAt(1.0, QColor(NVIDIA_GREEN))

        painter.setPen(QColor(0, 0, 0, 0))
        painter.setPen(QColor(NVIDIA_GREEN_BRIGHT))
        pen = painter.pen()
        pen.setBrush(grad)
        painter.setPen(pen)
        painter.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, "hello")


STYLESHEET = f"""
QMainWindow {{
    background: qradialgradient(cx:0.5, cy:0.35, radius:0.85,
        stop:0 #142212, stop:0.55 #0b100b, stop:1 #060806);
}}
QLabel {{
    color: #F2F7F2;
}}
QFrame#GlassCard {{
    background-color: rgba(18, 24, 18, 224);
    border: 1px solid rgba(118, 185, 0, 0.38);
    border-radius: 22px;
}}
QLineEdit {{
    background-color: rgba(255, 255, 255, 0.07);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 14px;
}}
QLineEdit:focus {{
    border: 1.5px solid {NVIDIA_GREEN};
    background-color: rgba(118, 185, 0, 0.08);
}}
QLineEdit:disabled {{
    color: rgba(255, 255, 255, 0.32);
    background-color: rgba(255, 255, 255, 0.02);
}}
QCheckBox {{
    color: #DCE8DA;
    font-size: 13px;
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1.5px solid rgba(118, 185, 0, 0.7);
    background: rgba(255, 255, 255, 0.04);
}}
QCheckBox::indicator:checked {{
    background: {NVIDIA_GREEN};
    border-color: {NVIDIA_GREEN_BRIGHT};
}}
QPushButton#PrimaryBtn {{
    background-color: {NVIDIA_GREEN};
    color: #070A06;
    font-weight: 700;
    font-size: 14px;
    border: none;
    border-radius: 12px;
    padding: 12px 26px;
}}
QPushButton#PrimaryBtn:hover {{
    background-color: {NVIDIA_GREEN_BRIGHT};
}}
QPushButton#SecondaryBtn {{
    background-color: rgba(255, 255, 255, 0.08);
    color: #E7F0E6;
    font-weight: 600;
    font-size: 13px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 12px;
    padding: 11px 20px;
}}
QPushButton#SecondaryBtn:hover {{
    background-color: rgba(255, 255, 255, 0.14);
}}
"""


class PineappleOOBEWindow(QMainWindow):
    """Animated macOS-style Welcome & User Setup Wizard."""

    def __init__(self, dry_run: bool = False, skip_intro: bool = False) -> None:
        super().__init__()
        self.dry_run = dry_run
        self._animations: list[QPropertyAnimation | QParallelAnimationGroup] = []
        self._username_edited = False

        self.setWindowTitle("Pineapple OS Setup")
        self.setStyleSheet(STYLESHEET)
        self.resize(1100, 720)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(32, 24, 32, 24)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)

        footer = QLabel(f"Pineapple OS • Created by {DEVELOPER_NAME} ({DEVELOPER_BIO})")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet("color: rgba(220, 235, 218, 0.55); font-size: 12px;")
        root.addWidget(footer)

        self._build_hello_page()
        self._build_brand_page()
        self._build_account_page()
        self._build_finishing_page()

        if skip_intro:
            self.stack.setCurrentIndex(2)
        else:
            self.stack.setCurrentIndex(0)
            QTimer.singleShot(150, self._run_intro_sequence)

    def _fade_widget(self, widget: QWidget, start: float, end: float, duration_ms: int) -> QPropertyAnimation:
        effect = widget.graphicsEffect()
        if not isinstance(effect, QGraphicsOpacityEffect):
            effect = QGraphicsOpacityEffect(widget)
            widget.setGraphicsEffect(effect)
        effect.setOpacity(start)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(duration_ms)
        anim.setStartValue(start)
        anim.setEndValue(end)
        anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._animations.append(anim)
        return anim

    def _build_hello_page(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.hello_canvas = AnimatedHelloWidget()
        self.hello_sub = QLabel("welcome to your new workspace")
        self.hello_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hello_sub.setStyleSheet("color: rgba(235, 245, 233, 0.72); font-size: 17px;")

        layout.addWidget(self.hello_canvas, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(8)
        layout.addWidget(self.hello_sub)
        self.stack.addWidget(page)

    def _build_brand_page(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.brand_logo = QLabel()
        self.brand_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_path = find_asset("branding/pineapple-logo-256.png")
        if logo_path.exists():
            pix = QPixmap(str(logo_path)).scaled(
                148, 148, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            self.brand_logo.setPixmap(pix)

        self.brand_title = QLabel(OS_DISPLAY_LOWER)
        self.brand_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = QFont("DejaVu Sans", 46)
        title_font.setWeight(QFont.Weight.Light)
        self.brand_title.setFont(title_font)
        self.brand_title.setStyleSheet("color: #FFFFFF; letter-spacing: 3px;")

        self.brand_tag = QLabel("fast • macOS-inspired • Linux & Windows (.exe) ready")
        self.brand_tag.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.brand_tag.setStyleSheet(f"color: {NVIDIA_GREEN}; font-size: 14px; font-weight: 600;")

        self.get_started_btn = QPushButton("Get Started →")
        self.get_started_btn.setObjectName("PrimaryBtn")
        self.get_started_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.get_started_btn.clicked.connect(self._go_to_account_page)

        layout.addWidget(self.brand_logo)
        layout.addSpacing(12)
        layout.addWidget(self.brand_title)
        layout.addSpacing(8)
        layout.addWidget(self.brand_tag)
        layout.addSpacing(30)
        layout.addWidget(self.get_started_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        self.stack.addWidget(page)

    def _build_account_page(self) -> None:
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setObjectName("GlassCard")
        card.setFixedWidth(480)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(34, 30, 34, 30)
        cl.setSpacing(12)

        header_row = QHBoxLayout()
        mini_logo = QLabel()
        logo_path = find_asset("branding/pineapple-logo-64.png")
        if logo_path.exists():
            mini_logo.setPixmap(
                QPixmap(str(logo_path)).scaled(
                    40, 40, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
            )
        title = QLabel("Create Your Account")
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #FFFFFF;")
        header_row.addWidget(mini_logo)
        header_row.addSpacing(10)
        header_row.addWidget(title)
        header_row.addStretch()
        cl.addLayout(header_row)

        subtitle = QLabel("Set up your Pineapple OS profile. You can add a password or skip it.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color: rgba(230, 240, 228, 0.72); font-size: 13px;")
        cl.addWidget(subtitle)
        cl.addSpacing(6)

        self.full_name_input = QLineEdit()
        self.full_name_input.setPlaceholderText("Full Name (e.g. Debabrata Swain)")
        self.full_name_input.textChanged.connect(self._on_full_name_changed)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Account Username (lowercase)")
        self.username_input.textEdited.connect(lambda: setattr(self, "_username_edited", True))

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("Password (min 4 characters)")

        self.confirm_input = QLineEdit()
        self.confirm_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_input.setPlaceholderText("Verify Password")

        self.skip_pw_checkbox = QCheckBox("Skip password (passwordless login)")
        self.skip_pw_checkbox.toggled.connect(self._on_skip_pw_toggled)

        self.autologin_checkbox = QCheckBox("Log in automatically when computer starts")
        self.autologin_checkbox.setChecked(True)

        self.error_label = QLabel("")
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("color: #FF6B6B; font-size: 12.5px;")

        btn_row = QHBoxLayout()
        skip_btn = QPushButton("Skip Password & Continue")
        skip_btn.setObjectName("SecondaryBtn")
        skip_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        skip_btn.clicked.connect(self._quick_skip_password)

        self.create_btn = QPushButton("Create & Login")
        self.create_btn.setObjectName("PrimaryBtn")
        self.create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.create_btn.clicked.connect(self._submit_account)

        btn_row.addWidget(skip_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.create_btn)

        cl.addWidget(QLabel("Full Name"))
        cl.addWidget(self.full_name_input)
        cl.addWidget(QLabel("Username"))
        cl.addWidget(self.username_input)
        cl.addWidget(QLabel("Password"))
        cl.addWidget(self.password_input)
        cl.addWidget(self.confirm_input)
        cl.addSpacing(4)
        cl.addWidget(self.skip_pw_checkbox)
        cl.addWidget(self.autologin_checkbox)
        cl.addWidget(self.error_label)
        cl.addSpacing(6)
        cl.addLayout(btn_row)

        outer.addWidget(card)
        self.stack.addWidget(page)

    def _build_finishing_page(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_path = find_asset("branding/pineapple-logo-128.png")
        if logo_path.exists():
            logo.setPixmap(QPixmap(str(logo_path)))

        self.finish_status = QLabel("setting up pineapple os...")
        self.finish_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.finish_status.setStyleSheet(f"color: {NVIDIA_GREEN_BRIGHT}; font-size: 24px; font-weight: 300;")

        self.finish_sub = QLabel("Applying macOS desktop, dock, drivers, and Windows .exe runner")
        self.finish_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.finish_sub.setStyleSheet("color: rgba(230, 240, 228, 0.72); font-size: 13px;")

        layout.addWidget(logo)
        layout.addSpacing(16)
        layout.addWidget(self.finish_status)
        layout.addSpacing(8)
        layout.addWidget(self.finish_sub)
        self.stack.addWidget(page)

    def _run_intro_sequence(self) -> None:
        sweep = QPropertyAnimation(self.hello_canvas, b"reveal", self)
        sweep.setDuration(1500)
        sweep.setStartValue(0.0)
        sweep.setEndValue(1.0)
        sweep.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._animations.append(sweep)
        sweep.start()

        self._fade_widget(self.hello_sub, 0.0, 1.0, 1400).start()
        QTimer.singleShot(2300, self._transition_to_brand)

    def _transition_to_brand(self) -> None:
        self.stack.setCurrentIndex(1)
        self._fade_widget(self.brand_logo, 0.0, 1.0, 900).start()
        self._fade_widget(self.brand_title, 0.0, 1.0, 1100).start()
        self._fade_widget(self.brand_tag, 0.0, 1.0, 1300).start()
        self._fade_widget(self.get_started_btn, 0.0, 1.0, 1400).start()

    def _go_to_account_page(self) -> None:
        self.stack.setCurrentIndex(2)
        self.full_name_input.setFocus()

    def _on_full_name_changed(self, text: str) -> None:
        if not self._username_edited:
            self.username_input.setText(sanitize_username(text) if text.strip() else "")

    def _on_skip_pw_toggled(self, checked: bool) -> None:
        self.password_input.setDisabled(checked)
        self.confirm_input.setDisabled(checked)
        if checked:
            self.password_input.clear()
            self.confirm_input.clear()
            self.autologin_checkbox.setChecked(True)

    def _quick_skip_password(self) -> None:
        self.skip_pw_checkbox.setChecked(True)
        if not self.full_name_input.text().strip():
            self.full_name_input.setText("Pineapple User")
            self.username_input.setText("pineapple")
        self._submit_account()

    def _submit_account(self) -> None:
        skip_pw = self.skip_pw_checkbox.isChecked()
        pw = self.password_input.text()
        confirm = self.confirm_input.text()

        if not skip_pw and pw != confirm:
            self.error_label.setText("Passwords do not match.")
            return

        req = UserSetupRequest(
            full_name=self.full_name_input.text(),
            username=self.username_input.text().strip(),
            password=None if skip_pw else pw,
            skip_password=skip_pw,
            auto_login=self.autologin_checkbox.isChecked(),
        )

        ok, msg = provision_user_and_finish_oobe(req, dry_run=self.dry_run)
        if not ok:
            self.error_label.setText(msg)
            return

        self.error_label.setText("")
        self.stack.setCurrentIndex(3)
        self._fade_widget(self.finish_status, 0.2, 1.0, 700).start()
        if self.dry_run:
            self.finish_status.setText(f"welcome, {req.username}!")
            self.finish_sub.setText(f"[Dry-Run] {msg}")
        else:
            QTimer.singleShot(1800, QApplication.quit)


def main() -> int:
    parser = argparse.ArgumentParser(description="Pineapple OS First-Boot Setup")
    parser.add_argument("--dry-run", action="store_true", help="Simulate account creation safely")
    parser.add_argument("--skip-intro", action="store_true", help="Jump straight to account form")
    parser.add_argument("--windowed", action="store_true", help="Run in windowed mode instead of fullscreen")
    args = parser.parse_args()

    app = QApplication(sys.argv)
    win = PineappleOOBEWindow(dry_run=args.dry_run, skip_intro=args.skip_intro)
    if args.windowed or os.environ.get("QT_QPA_PLATFORM") == "offscreen":
        win.show()
    else:
        win.showFullScreen()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
