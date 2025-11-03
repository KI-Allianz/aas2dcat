import sys
import requests
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QCheckBox, QLineEdit, QMessageBox,
    QTableWidget, QTableWidgetItem 
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt, QTimer
from dataset_window import DatasetCreationWindow  # ✅ ensure this file exists and imported correctly


class AAS2DCATWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AAS2DCAT Tool v1")

        # Automatically resize based on screen dimensions
        screen_geometry = QApplication.desktop().availableGeometry()
        screen_width = screen_geometry.width()
        screen_height = screen_geometry.height()
        self.resize(int(screen_width * 0.9), int(screen_height * 0.85))  # 90% width, 85% height

        # Central widget and layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        main_layout = QVBoxLayout()

        # --- Logo section ---
        logo_layout = QHBoxLayout()
        fraunhofer_logo = QLabel()
        fraunhofer_pixmap = QPixmap("assets/Fraunhofer_IPA_logo-3550647438.png")
        fraunhofer_logo.setPixmap(fraunhofer_pixmap.scaledToHeight(90, Qt.SmoothTransformation))
        logo_layout.addWidget(fraunhofer_logo)

        ki_logo = QLabel()
        ki_pixmap = QPixmap("assets/KI-Allianz-logo@4x-657316393.png")
        ki_logo.setPixmap(ki_pixmap.scaledToHeight(80, Qt.SmoothTransformation))
        logo_layout.addWidget(ki_logo)

        logo_layout.addStretch(1)
        main_layout.addLayout(logo_layout)


        # --- Repository & Registry Inputs  ---
        urls_layout = QHBoxLayout()
            # Registry
        urls_layout.addWidget(QLabel("Registry URL:"))
        self.registry_input = QLineEdit()
        self.registry_input.setPlaceholderText("e.g., http://localhost:8090")
        self.registry_input.setMinimumWidth(300)
        urls_layout.addWidget(self.registry_input)

        # Add some spacing
        urls_layout.addSpacing(20)

        # Repository
        urls_layout.addWidget(QLabel("Repository URL:"))
        self.repo_input = QLineEdit()
        self.repo_input.setPlaceholderText("e.g., https://localhost:8086")
        self.repo_input.setMinimumWidth(300)
        urls_layout.addWidget(self.repo_input)

        # Add the combined layout
        main_layout.addLayout(urls_layout)

        # --- Server Selection ---
        server_url_layout = QHBoxLayout()

        # Server checkboxes
        self.fa3st_checkbox = QCheckBox("FA³ST Server")
        self.basyx_checkbox = QCheckBox("BaSyx Server")

        # Make them mutually exclusive
        self.fa3st_checkbox.stateChanged.connect(lambda: self.toggle_server_selection("fa3st"))
        self.basyx_checkbox.stateChanged.connect(lambda: self.toggle_server_selection("basyx"))

        # Connection status label
        self.status_label = QLabel("⚪ No server selected")
        self.status_label.setStyleSheet("color: gray; font-weight: bold;")

        server_url_layout.addWidget(self.fa3st_checkbox)
        server_url_layout.addWidget(self.basyx_checkbox)
        server_url_layout.addWidget(self.status_label)
        server_url_layout.addStretch(1)

        main_layout.addLayout(server_url_layout)

        # --- Buttons ---
        button_layout = QHBoxLayout()

        fetch_button = QPushButton("Fetch AAS Models")
        fetch_button.setMinimumWidth(200)
        fetch_button.clicked.connect(self.fetch_aas_models)
        button_layout.addWidget(fetch_button)

        launch_button = QPushButton("Open Dataset Creation Window")
        launch_button.setMinimumWidth(250)
        launch_button.clicked.connect(self.open_dataset_window)
        button_layout.addWidget(launch_button)

        button_layout.addStretch(1)
        main_layout.addLayout(button_layout)

        # --- AAS Table ---
        self.aas_table = QTableWidget()
        self.aas_table.setColumnCount(4)
        self.aas_table.setHorizontalHeaderLabels(["UUID", "ID Short", "Global Asset ID", "Submodels"])
        self.aas_table.horizontalHeader().setStretchLastSection(True)
        main_layout.addWidget(self.aas_table)

        # Finalize layout
        self.central_widget.setLayout(main_layout)

        # Default variables
        self.selected_server = None
        self.fetched_aas = []

        # Adjust after render
        QTimer.singleShot(200, self.adjust_table_size)

    def adjust_table_size(self):
        self.aas_table.resizeColumnsToContents()
        self.aas_table.resizeRowsToContents()
        for col in range(self.aas_table.columnCount()):
            current_width = self.aas_table.columnWidth(col)
            self.aas_table.setColumnWidth(col, current_width + 80)


    def toggle_server_selection(self, selected):
        """Allow only one server type at a time and show colored connection status."""
        if selected == "fa3st":
            self.basyx_checkbox.setChecked(False)
            self.selected_server = "fa3st"
            self.status_label.setText("✅ Connected to FA³ST Server")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
        elif selected == "basyx":
            self.fa3st_checkbox.setChecked(False)
            self.selected_server = "basyx"
            self.status_label.setText("🟣 Connected to BaSyx Server")
            self.status_label.setStyleSheet("color: purple; font-weight: bold;")
        else:
            self.status_label.setText("⚪ No server selected")
            self.status_label.setStyleSheet("color: gray; font-weight: bold;")

    def fetch_aas_models(self):
        """Fetch AAS from selected registry."""
        registry_url = self.registry_input.text().strip()
        if not registry_url:
            QMessageBox.warning(self, "Missing Input", "Please enter a valid registry URL.")
            return

        # Try both endpoint formats
        endpoints = [
            f"{registry_url}/api/v3.0/shell-descriptors",
            f"{registry_url}/shell-descriptors"
        ]

        data = None
        for url in endpoints:
            try:
                response = requests.get(url, timeout=5, verify=False)
                response.raise_for_status()
                data = response.json().get("result", [])
                break
            except requests.exceptions.RequestException as e:
                print(f"Attempt to fetch from {url} failed: {e}")
                continue

        if not data:
            QMessageBox.critical(self, "Error", "Failed to fetch AAS models from the registry.")
            return

        # Populate table
        self.fetched_aas = []
        self.aas_table.setRowCount(len(data))
        for row, aas in enumerate(data):
            uuid = aas.get("id", "")
            id_short = aas.get("idShort", "")
            global_asset_id = aas.get("globalAssetId", "")
            submodels = aas.get("submodelDescriptors") or []
            submodel_names = ", ".join(sub.get("idShort", "") for sub in submodels)

            self.aas_table.setItem(row, 0, QTableWidgetItem(uuid))
            self.aas_table.setItem(row, 1, QTableWidgetItem(id_short))
            self.aas_table.setItem(row, 2, QTableWidgetItem(global_asset_id))
            self.aas_table.setItem(row, 3, QTableWidgetItem(submodel_names))

            # Store for Dataset window
            self.fetched_aas.append({
                "uuid": uuid,
                "id_short": id_short,
                "global_asset_id": global_asset_id,
                "submodels": [
                    {
                        "id": sub.get("id", ""),
                        "id_short": sub.get("idShort", ""),
                        "endpoint": [
                            ep["protocolInformation"]["href"]
                            for ep in sub.get("endpoints", [])
                            if "protocolInformation" in ep
                        ]
                    }
                    for sub in submodels
                ]
            })

        self.adjust_table_size()

    def open_dataset_window(self):
        if not self.fetched_aas:
            QMessageBox.warning(self, "No AAS", "Please fetch AAS models first.")
            return

        if not self.repo_input.text().strip():
            QMessageBox.warning(self, "Missing Input", "Please enter a Repository URL before proceeding.")
            return

        # Pass server info + repository URL to the DatasetCreationWindow
        dialog = DatasetCreationWindow(
            aas_list=self.fetched_aas,
            selected_server=self.selected_server,
            repository_url=self.repo_input.text().strip()
        )
        dialog.exec_()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AAS2DCATWindow()
    window.show()
    sys.exit(app.exec_())
