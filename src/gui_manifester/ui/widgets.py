from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class KeyValueTable(QWidget):
    """Editable two-column table for name/value pairs."""

    def __init__(
        self,
        key_header: str = "Name",
        value_header: str = "Value",
        extra_columns: list[tuple[str, list[str]]] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._extra_columns = extra_columns or []

        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 2 + len(self._extra_columns))
        headers = [key_header, value_header] + [c[0] for c in self._extra_columns]
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        btn_row = QHBoxLayout()
        add_btn = QPushButton("Add row")
        add_btn.clicked.connect(self.add_row)
        remove_btn = QPushButton("Remove selected")
        remove_btn.clicked.connect(self.remove_selected)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(remove_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

    def add_row(self, key: str = "", value: str = "", extras: list[str] | None = None) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(key))
        self.table.setItem(row, 1, QTableWidgetItem(value))

        extras = extras or []
        for col_idx, (header, options) in enumerate(self._extra_columns, start=2):
            if options:
                combo = QComboBox()
                combo.addItems(options)
                if col_idx - 2 < len(extras) and extras[col_idx - 2] in options:
                    combo.setCurrentText(extras[col_idx - 2])
                self.table.setCellWidget(row, col_idx, combo)
            else:
                edit = QLineEdit()
                if col_idx - 2 < len(extras):
                    edit.setText(extras[col_idx - 2])
                self.table.setCellWidget(row, col_idx, edit)

    def remove_selected(self) -> None:
        rows = sorted({idx.row() for idx in self.table.selectedIndexes()}, reverse=True)
        for row in rows:
            self.table.removeRow(row)

    def rows(self) -> list[list[str]]:
        result: list[list[str]] = []
        for row in range(self.table.rowCount()):
            key_item = self.table.item(row, 0)
            val_item = self.table.item(row, 1)
            key = key_item.text().strip() if key_item else ""
            value = val_item.text().strip() if val_item else ""
            if not key and not value:
                continue

            row_data = [key, value]
            for col_idx in range(2, 2 + len(self._extra_columns)):
                widget = self.table.cellWidget(row, col_idx)
                if isinstance(widget, QComboBox):
                    row_data.append(widget.currentText())
                elif isinstance(widget, QLineEdit):
                    row_data.append(widget.text())
                else:
                    row_data.append("")
            result.append(row_data)
        return result

    def set_rows(self, rows: list[list[str]]) -> None:
        self.table.setRowCount(0)
        for row in rows:
            self.add_row(row[0] if row else "", row[1] if len(row) > 1 else "", row[2:])


class AppBasicsPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        form = QFormLayout(self)

        self.app_name = QLineEdit("my-app")
        self.namespace = QLineEdit("default")
        self.image = QLineEdit("ghcr.io/org/my-app:latest")
        self.replicas = QSpinBox()
        self.replicas.setRange(0, 100)
        self.replicas.setValue(1)

        self.create_sa = QComboBox()
        self.create_sa.addItems(["Yes", "No"])
        self.sa_name = QLineEdit()
        self.sa_name.setPlaceholderText("Leave blank for <app-name>-sa")

        self.create_service = QComboBox()
        self.create_service.addItems(["Yes", "No"])
        self.service_type = QComboBox()
        self.service_type.addItems(["ClusterIP", "NodePort", "LoadBalancer"])

        self.cpu_request = QLineEdit()
        self.cpu_request.setPlaceholderText("e.g. 100m")
        self.memory_request = QLineEdit()
        self.memory_request.setPlaceholderText("e.g. 128Mi")
        self.cpu_limit = QLineEdit()
        self.memory_limit = QLineEdit()

        form.addRow("Application name", self.app_name)
        form.addRow("Namespace", self.namespace)
        form.addRow("Container image", self.image)
        form.addRow("Replica count", self.replicas)
        form.addRow("Create ServiceAccount", self.create_sa)
        form.addRow("ServiceAccount name", self.sa_name)
        form.addRow("Create Service", self.create_service)
        form.addRow("Service type", self.service_type)
        form.addRow(QLabel("<b>Resources (optional)</b>"))
        form.addRow("CPU request", self.cpu_request)
        form.addRow("Memory request", self.memory_request)
        form.addRow("CPU limit", self.cpu_limit)
        form.addRow("Memory limit", self.memory_limit)


class PortsPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Map container ports to service ports."))
        self.table = KeyValueTable("Port name", "Container port")
        self.table.add_row("http", "8080")
        layout.addWidget(self.table)

        extra = QFormLayout()
        self.service_port = QLineEdit("80")
        extra.addRow("Default service port (used when only container port set)", self.service_port)
        layout.addLayout(extra)


class EnvSecretsPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("<b>Environment variables</b> — inline values or ConfigMap-backed."))
        self.env_table = KeyValueTable(
            "Variable name",
            "Value",
            extra_columns=[("Source", ["inline", "configmap"])],
        )
        self.env_table.add_row("ASPNETCORE_ENVIRONMENT", "Production", ["inline"])
        layout.addWidget(self.env_table)

        layout.addWidget(QLabel("<b>Secrets</b> — connection strings and credentials (stringData)."))
        self.secret_table = KeyValueTable("Env var name", "Secret key", extra_columns=[("Value", [])])
        self.secret_table.add_row("ConnectionStrings__Default", "connection-string", ["Server=db;..."])
        layout.addWidget(self.secret_table)


class StoragePanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Persistent storage volumes. Choose PVC (dynamic) or PV (hostPath)."))
        self.table = KeyValueTable(
            "Volume name",
            "Mount path",
            extra_columns=[
                ("Type", ["pvc", "pv"]),
                ("Size", []),
                ("Access mode", ["ReadWriteOnce", "ReadWriteMany", "ReadOnlyMany"]),
                ("Host path (PV only)", []),
            ],
        )
        layout.addWidget(self.table)


class CronJobsPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Optional CronJobs. Command is space-separated; image defaults to app image."))
        self.table = KeyValueTable(
            "Job name",
            "Schedule (cron)",
            extra_columns=[
                ("Image (optional)", []),
                ("Command", []),
            ],
        )
        layout.addWidget(self.table)
