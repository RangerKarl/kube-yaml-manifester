from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..generators import generate_manifests, manifests_to_yaml
from ..models.app_config import (
    AppConfig,
    CronJobConfig,
    EnvSource,
    EnvVar,
    PortMapping,
    SecretEntry,
    StorageClass,
    StorageVolume,
)
from .widgets import AppBasicsPanel, CronJobsPanel, EnvSecretsPanel, PortsPanel, StoragePanel


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("GUI Manifester — Kubernetes Generator")
        self.resize(1200, 800)

        self._build_menu()

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        splitter = QSplitter(Qt.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        self.tabs = QTabWidget()
        self.basics = AppBasicsPanel()
        self.ports = PortsPanel()
        self.env_secrets = EnvSecretsPanel()
        self.storage = StoragePanel()
        self.cron_jobs = CronJobsPanel()

        self.tabs.addTab(self.basics, "Application")
        self.tabs.addTab(self.ports, "Ports")
        self.tabs.addTab(self.env_secrets, "Env & Secrets")
        self.tabs.addTab(self.storage, "Storage")
        self.tabs.addTab(self.cron_jobs, "CronJobs")
        left_layout.addWidget(self.tabs)

        btn_row = QHBoxLayout()
        generate_btn = QPushButton("Generate manifests")
        generate_btn.clicked.connect(self.generate)
        save_btn = QPushButton("Save YAML…")
        save_btn.clicked.connect(self.save_yaml)
        btn_row.addWidget(generate_btn)
        btn_row.addWidget(save_btn)
        btn_row.addStretch()
        left_layout.addLayout(btn_row)

        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        mono = QFont("Cascadia Mono", 10)
        mono.setStyleHint(QFont.Monospace)
        self.preview.setFont(mono)

        splitter.addWidget(left)
        splitter.addWidget(self.preview)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        root.addWidget(splitter)

        self.setStatusBar(QStatusBar())

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        save_action = QAction("Save YAML…", self)
        save_action.triggered.connect(self.save_yaml)
        file_menu.addAction(save_action)
        exit_action = QAction("E&xit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        gen_menu = self.menuBar().addMenu("&Generate")
        gen_action = QAction("Generate manifests", self)
        gen_action.triggered.connect(self.generate)
        gen_menu.addAction(gen_action)

    def _build_config(self) -> AppConfig:
        default_svc_port = int(self.ports.service_port.text() or "80")

        ports: list[PortMapping] = []
        for row in self.ports.table.rows():
            name, container_text = row[0], row[1]
            if not name:
                continue
            try:
                container_port = int(container_text)
            except ValueError:
                continue
            ports.append(PortMapping(name=name, container_port=container_port, service_port=default_svc_port))

        env_vars: list[EnvVar] = []
        for row in self.env_secrets.env_table.rows():
            name, value = row[0], row[1]
            source_text = row[2] if len(row) > 2 else "inline"
            if not name:
                continue
            env_vars.append(
                EnvVar(name=name, value=value, source=EnvSource(source_text)),
            )

        secrets: list[SecretEntry] = []
        for row in self.env_secrets.secret_table.rows():
            env_name, key = row[0], row[1]
            value = row[2] if len(row) > 2 else ""
            if not env_name or not key:
                continue
            secrets.append(SecretEntry(name=env_name, key=key, value=value))

        volumes: list[StorageVolume] = []
        for row in self.storage.table.rows():
            name, mount_path = row[0], row[1]
            if not name or not mount_path:
                continue
            vol_type = row[2] if len(row) > 2 else "pvc"
            size = row[3] if len(row) > 3 and row[3] else "1Gi"
            access = row[4] if len(row) > 4 and row[4] else "ReadWriteOnce"
            host_path = row[5] if len(row) > 5 else ""
            volumes.append(
                StorageVolume(
                    name=name,
                    mount_path=mount_path,
                    storage_class=StorageClass(vol_type),
                    size=size,
                    access_mode=access,
                    host_path=host_path,
                ),
            )

        cron_jobs: list[CronJobConfig] = []
        for row in self.cron_jobs.table.rows():
            name, schedule = row[0], row[1]
            if not name or not schedule:
                continue
            image = row[2] if len(row) > 2 else ""
            command_text = row[3] if len(row) > 3 else ""
            command = command_text.split() if command_text else []
            cron_jobs.append(CronJobConfig(name=name, schedule=schedule, image=image, command=command))

        return AppConfig(
            app_name=self.basics.app_name.text().strip() or "my-app",
            namespace=self.basics.namespace.text().strip() or "default",
            image=self.basics.image.text().strip(),
            replicas=self.basics.replicas.value(),
            create_service_account=self.basics.create_sa.currentText() == "Yes",
            service_account_name=self.basics.sa_name.text().strip(),
            create_service=self.basics.create_service.currentText() == "Yes",
            service_type=self.basics.service_type.currentText(),
            cpu_request=self.basics.cpu_request.text().strip(),
            memory_request=self.basics.memory_request.text().strip(),
            cpu_limit=self.basics.cpu_limit.text().strip(),
            memory_limit=self.basics.memory_limit.text().strip(),
            env_vars=env_vars,
            secrets=secrets,
            ports=ports,
            volumes=volumes,
            cron_jobs=cron_jobs,
        )

    def generate(self) -> None:
        config = self._build_config()
        if not config.image:
            QMessageBox.warning(self, "Missing image", "Container image is required.")
            return

        try:
            documents = generate_manifests(config)
            yaml_text = manifests_to_yaml(documents)
        except Exception as exc:  # noqa: BLE001 — surface generation errors in UI
            QMessageBox.critical(self, "Generation failed", str(exc))
            return

        self.preview.setPlainText(yaml_text)
        self.statusBar().showMessage(f"Generated {len(documents)} resource(s).", 5000)

    def save_yaml(self) -> None:
        if not self.preview.toPlainText().strip():
            self.generate()
        text = self.preview.toPlainText()
        if not text.strip():
            return

        app_name = self.basics.app_name.text().strip() or "manifests"
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Kubernetes manifests",
            f"{app_name}-k8s.yaml",
            "YAML files (*.yaml *.yml)",
        )
        if not path:
            return

        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        self.statusBar().showMessage(f"Saved to {path}", 5000)


def run() -> None:
    import sys

    app = QApplication(sys.argv)
    app.setApplicationName("GUI Manifester")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
