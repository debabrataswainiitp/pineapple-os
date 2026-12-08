"""Pineapple Windows App Runner — seamless .exe / .msi launcher powered by Wine & DXVK."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.theme import (  # noqa: E402
    NVIDIA_GREEN,
    NVIDIA_GREEN_BRIGHT,
    OS_NAME,
    find_asset,
)


def default_wine_prefix() -> Path:
    return Path.home() / ".pineapple-wine"


def build_wine_command(target_path: Path) -> list[str]:
    """Build the appropriate Wine invocation for .exe or .msi files."""
    ext = target_path.suffix.lower()
    if ext == ".msi":
        return ["wine", "msiexec", "/i", str(target_path)]
    return ["wine", str(target_path)]


class RunnerWorker(QThread):
    log_line = pyqtSignal(str)
    finished_code = pyqtSignal(int)

    def __init__(self, cmd: list[str], env: dict[str, str]) -> None:
        super().__init__()
        self.cmd = cmd
        self.env = env

    def run(self) -> None:
        try:
            proc = subprocess.Popen(
                self.cmd,
                env=self.env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                self.log_line.emit(line.rstrip())
            proc.wait()
            self.finished_code.emit(proc.returncode)
        except OSError as exc:
            self.log_line.emit(f"Failed to launch: {exc}")
            self.finished_code.emit(1)


class PineappleExeRunnerWindow(QMainWindow):
    def __init__(self, target_file: str | None = None) -> None:
        super().__init__()
        self.target_path = Path(target_file) if target_file else None
        self.worker: RunnerWorker | None = None

        self.setWindowTitle(f"{OS_NAME} — Windows App Runner")
        self.resize(580, 440)
        self.setStyleSheet(
            f"""
            QMainWindow {{ background-color: #101510; color: #EEF5ED; }}
            QLabel {{ color: #EEF5ED; }}
            QFrame#Card {{
                background-color: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(118, 185, 0, 0.30);
                border-radius: 14px;
            }}
            QPlainTextEdit {{
                background-color: #090C09;
                color: #C7E8B5;
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 10px;
                font-family: monospace;
                font-size: 11.5px;
                padding: 8px;
            }}
            QPushButton#Primary {{
                background-color: {NVIDIA_GREEN};
                color: #090D08;
                font-weight: 700;
                border: none;
                border-radius: 10px;
                padding: 9px 18px;
            }}
            QPushButton#Primary:hover {{ background-color: {NVIDIA_GREEN_BRIGHT}; }}
            QPushButton#Secondary {{
                background-color: rgba(255, 255, 255, 0.08);
                color: #F2F7F2;
                border: 1px solid rgba(255, 255, 255, 0.14);
                border-radius: 10px;
                padding: 9px 16px;
            }}
            """
        )

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        header = QHBoxLayout()
        icon = QLabel()
        logo_path = find_asset("branding/pineapple-logo-64.png")
        if logo_path.exists():
            icon.setPixmap(
                QPixmap(str(logo_path)).scaled(
                    44, 44, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
            )
        title_box = QVBoxLayout()
        title = QLabel("Pineapple Windows App Runner")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        sub = QLabel("Run Windows .exe & .msi apps on Pineapple OS via Wine + DXVK")
        sub.setStyleSheet("font-size: 12px; color: rgba(235, 245, 233, 0.68);")
        title_box.addWidget(title)
        title_box.addWidget(sub)
        header.addWidget(icon)
        header.addSpacing(10)
        header.addLayout(title_box)
        header.addStretch()
        layout.addLayout(header)

        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        self.file_label = QLabel(
            f"Selected file: {self.target_path}" if self.target_path else "No .exe or .msi selected yet."
        )
        self.file_label.setWordWrap(True)
        self.status_label = QLabel(self._wine_status_text())
        self.status_label.setStyleSheet(f"color: {NVIDIA_GREEN}; font-size: 12px; font-weight: 600;")
        cl.addWidget(self.file_label)
        cl.addWidget(self.status_label)
        layout.addWidget(card)

        btn_row = QHBoxLayout()
        pick_btn = QPushButton("Choose .exe / .msi...")
        pick_btn.setObjectName("Secondary")
        pick_btn.clicked.connect(self._pick_file)

        runtimes_btn = QPushButton("Install Runtimes (VC++ / DXVK)")
        runtimes_btn.setObjectName("Secondary")
        runtimes_btn.clicked.connect(self._install_runtimes)

        self.run_btn = QPushButton("Run Application")
        self.run_btn.setObjectName("Primary")
        self.run_btn.clicked.connect(self._launch_target)

        btn_row.addWidget(pick_btn)
        btn_row.addWidget(runtimes_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.run_btn)
        layout.addLayout(btn_row)

        self.logs = QPlainTextEdit()
        self.logs.setReadOnly(True)
        self.logs.setPlaceholderText("Application launch output will appear here...")
        layout.addWidget(self.logs, 1)

        if self.target_path and shutil.which("wine"):
            self._launch_target()

    def _wine_status_text(self) -> str:
        if shutil.which("wine"):
            return f"Wine Engine Ready • Prefix: {default_wine_prefix()}"
        return "Wine is not installed on this host (preview mode)."

    def _pick_file(self) -> None:
        chosen, _ = QFileDialog.getOpenFileName(
            self,
            "Select Windows Executable",
            str(Path.home()),
            "Windows Apps (*.exe *.msi);;All Files (*)",
        )
        if chosen:
            self.target_path = Path(chosen)
            self.file_label.setText(f"Selected file: {self.target_path}")

    def _wine_env(self) -> dict[str, str]:
        env = os.environ.copy()
        prefix = default_wine_prefix()
        prefix.mkdir(parents=True, exist_ok=True)
        env["WINEPREFIX"] = str(prefix)
        env["WINEARCH"] = "win64"
        return env

    def _install_runtimes(self) -> None:
        if not shutil.which("winetricks"):
            self.logs.appendPlainText("winetricks not found on this machine.")
            return
        self.logs.appendPlainText("Installing corefonts, vcrun2022, and dxvk into ~/.pineapple-wine ...")
        self._start_worker(["winetricks", "-q", "corefonts", "vcrun2022", "dxvk"])

    def _launch_target(self) -> None:
        if not self.target_path:
            self.logs.appendPlainText("Please select a .exe or .msi file first.")
            return
        if not shutil.which("wine"):
            self.logs.appendPlainText(
                f"Cannot execute {self.target_path.name} here because 'wine' is not installed on this host."
            )
            return
        cmd = build_wine_command(self.target_path)
        self.logs.appendPlainText(f"Launching: {' '.join(cmd)}")
        self._start_worker(cmd)

    def _start_worker(self, cmd: list[str]) -> None:
        self.run_btn.setEnabled(False)
        self.worker = RunnerWorker(cmd, self._wine_env())
        self.worker.log_line.connect(self.logs.appendPlainText)
        self.worker.finished_code.connect(self._on_finished)
        self.worker.start()

    def _on_finished(self, code: int) -> None:
        self.run_btn.setEnabled(True)
        self.logs.appendPlainText(f"Process exited with code {code}.")


def main() -> int:
    app = QApplication(sys.argv)
    target = sys.argv[1] if len(sys.argv) > 1 else None
    win = PineappleExeRunnerWindow(target)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
