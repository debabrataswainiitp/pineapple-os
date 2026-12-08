"""About Pineapple OS — macOS-style 'About This Mac' system & credits dialog."""
from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.theme import (  # noqa: E402
    DEVELOPER_NAME,
    DEVELOPER_ORG,
    GITHUB_URL,
    NVIDIA_GREEN,
    NVIDIA_GREEN_BRIGHT,
    OS_CODENAME,
    OS_NAME,
    OS_VERSION,
    find_asset,
)


def detect_hardware_summary() -> dict[str, str]:
    """Gather concise CPU, GPU, OS kernel, and Wine status safely on Linux or Windows."""
    gpu = "Integrated / Standard Graphics"
    if shutil.which("lspci"):
        try:
            out = subprocess.check_output(["lspci"], text=True, timeout=2)
            for line in out.splitlines():
                if "VGA compatible controller" in line or "3D controller" in line:
                    gpu = line.split(":", 2)[-1].strip()
                    break
        except Exception:
            pass
    wine_ver = "Not detected"
    if shutil.which("wine"):
        try:
            wine_ver = subprocess.check_output(["wine", "--version"], text=True, timeout=2).strip()
        except Exception:
            wine_ver = "Installed"

    return {
        "System": f"{OS_NAME} {OS_VERSION} ({OS_CODENAME})",
        "Kernel": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "Processor": platform.processor() or platform.machine(),
        "Graphics": gpu,
        "Windows Engine": wine_ver,
    }


class AboutPineappleWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"About {OS_NAME}")
        self.setFixedSize(460, 520)
        self.setStyleSheet(
            f"""
            QMainWindow {{
                background-color: #111611;
                color: #F2F7F2;
            }}
            QLabel {{ color: #EEF5ED; }}
            QFrame#Box {{
                background-color: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(118, 185, 0, 0.30);
                border-radius: 14px;
            }}
            QPushButton {{
                background-color: {NVIDIA_GREEN};
                color: #090D08;
                font-weight: 700;
                border-radius: 10px;
                padding: 8px 18px;
                border: none;
            }}
            QPushButton:hover {{ background-color: {NVIDIA_GREEN_BRIGHT}; }}
            """
        )

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_path = find_asset("branding/pineapple-logo-128.png")
        if logo_path.exists():
            logo.setPixmap(
                QPixmap(str(logo_path)).scaled(
                    96, 96, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
            )
        layout.addWidget(logo)

        title = QLabel(OS_NAME)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: 700;")
        version = QLabel(f"Version {OS_VERSION} • {OS_CODENAME}")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version.setStyleSheet(f"font-size: 13px; color: {NVIDIA_GREEN}; font-weight: 600;")
        layout.addWidget(title)
        layout.addWidget(version)

        # Hardware Specs Box
        specs_box = QFrame()
        specs_box.setObjectName("Box")
        grid = QGridLayout(specs_box)
        grid.setContentsMargins(16, 14, 16, 14)
        grid.setVerticalSpacing(8)
        for row, (k, v) in enumerate(detect_hardware_summary().items()):
            kl = QLabel(k)
            kl.setStyleSheet("color: rgba(235, 245, 233, 0.6); font-size: 12px;")
            vl = QLabel(v)
            vl.setWordWrap(True)
            vl.setStyleSheet("color: #FFFFFF; font-size: 12px; font-weight: 600;")
            grid.addWidget(kl, row, 0, Qt.AlignmentFlag.AlignTop)
            grid.addWidget(vl, row, 1)
        layout.addWidget(specs_box)

        # Credits Box
        credits_box = QFrame()
        credits_box.setObjectName("Box")
        cl = QVBoxLayout(credits_box)
        cl.setContentsMargins(16, 12, 16, 12)
        c_title = QLabel("Credits & Developer")
        c_title.setStyleSheet(f"color: {NVIDIA_GREEN_BRIGHT}; font-size: 13px; font-weight: 700;")
        c_body = QLabel(
            f"<b>{DEVELOPER_NAME}</b><br>"
            f"Sole Developer behind the Pineapple OS Project<br>"
            f"{DEVELOPER_ORG}<br>"
            f"<span style='color:#9AD932'>{GITHUB_URL}</span>"
        )
        c_body.setWordWrap(True)
        c_body.setStyleSheet("font-size: 12px; line-height: 1.4;")
        cl.addWidget(c_title)
        cl.addWidget(c_body)
        layout.addWidget(credits_box)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        ok_btn = QPushButton("Done")
        ok_btn.clicked.connect(self.close)
        btn_row.addWidget(ok_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)


def main() -> int:
    app = QApplication(sys.argv)
    win = AboutPineappleWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
