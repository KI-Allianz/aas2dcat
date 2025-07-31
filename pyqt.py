import sys
import requests
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QLineEdit,
    QPushButton, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QMessageBox, QComboBox, QDialog, QTextEdit
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
import datetime
from PyQt5.QtCore import QTimer

class DatasetCreationWindow(QDialog):
    def __init__(self, aas_list):
        super().__init__()
        self.setWindowTitle("Create Dataset from AAS")
        self.setGeometry(150, 150, 600, 500)
        layout = QVBoxLayout()

        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["UUID", "ID Short", "Tag"])
        self.table.setRowCount(len(aas_list))


        for row, aas in enumerate(aas_list):
            self.table.setItem(row, 0, QTableWidgetItem(aas["uuid"]))
            self.table.setItem(row, 1, QTableWidgetItem(aas["id_short"]))

            tag_combo = QComboBox()
            tag_combo.addItems(["Machine AAS", "Process AAS", "Product AAS", "Custom Tag"])
            tag_combo.setEditable(False)  # Default non-editable

            # Enable editing only when "Custom Tag" is selected
            def handle_tag_change(index, combo=tag_combo):
                if combo.itemText(index) == "Custom Tag":
                    combo.setEditable(True)
                    combo.setEditText("")              # Clear the text
                    combo.lineEdit().setPlaceholderText("Enter custom tag")  # Optional
                    combo.lineEdit().setFocus()        # Focus the input
                else:
                    combo.setEditable(False)

            tag_combo.currentIndexChanged.connect(handle_tag_change)
            self.table.setCellWidget(row, 2, tag_combo)


        layout.addWidget(self.table)

        self.create_button = QPushButton("Create Dataset")
        self.create_button.clicked.connect(self.create_dataset)
        layout.addWidget(self.create_button)

        self.publish_button = QPushButton("Publish to Piveau")
        self.publish_button.clicked.connect(self.publish_to_piveau)
        layout.addWidget(self.publish_button)

        self.output_text = QTextEdit()
        layout.addWidget(self.output_text)

        self.setLayout(layout)
        QTimer.singleShot(100, self.adjust_table_size)




    def create_dataset(self):
        self.datasets = []
        for row in range(self.table.rowCount()):
            uuid = self.table.item(row, 0).text()
            id_short = self.table.item(row, 1).text()
            tag_widget = self.table.cellWidget(row, 2)
            tag = tag_widget.currentText() if tag_widget else ""
            self.datasets.append({
                "uuid": uuid,
                "id_short": id_short,
                "tags": [tag]
            })

        self.output_text.setText("Generated Datasets:\n" + str(self.datasets))

        # Resize with padding using QTimer to ensure layout is fully updated
        QTimer.singleShot(100, self.adjust_table_size)


    def adjust_table_size(self):
        self.table.resizeColumnsToContents()
        self.table.resizeRowsToContents()

        for col in range(self.table.columnCount()):
            current_width = self.table.columnWidth(col)
            self.table.setColumnWidth(col, current_width + 100)  # Add ~2.5cm extra





    def publish_to_piveau(self):
        api_key = "HuBrePokey"
        host = "http://129.233.70.33"
        base_path = "/hub/repo"
        catalog_id = "aas-datasets"
        catalog_url = f"{host}{base_path}/catalogues/{catalog_id}"
        headers = {
            "Content-Type": "application/ld+json",
            "X-API-Key": api_key
        }
        today = datetime.date.today().isoformat()

        # Get dataset list from output_text
        datasets_str = self.output_text.toPlainText().replace("Generated Datasets:\n", "").strip()
        try:
            self.datasets = eval(datasets_str)  # Caution: Replace eval() with safer parser in production
        except Exception as parse_error:
            QMessageBox.critical(self, "Error", f"Failed to parse dataset list: {parse_error}")
            return


        # Fetch existing datasets in the catalog
        existing_uuids = set()
        try:
            response = requests.get(f"{host}{base_path}/catalogues/{catalog_id}/datasets", headers=headers)
            if response.status_code == 200:
                datasets = response.json()
                
                # Ensure it's a list
                if isinstance(datasets, list):
                    for ds in datasets:
                        if isinstance(ds, dict):
                            identifier = ds.get("dct:identifier", "")
                            if isinstance(identifier, str) and identifier.startswith("urn:uuid:"):
                                existing_uuids.add(identifier.replace("urn:uuid:", ""))
                else:
                    self.output_text.append("Unexpected response format: not a list.")
            else:
                self.output_text.append(f"Warning: Failed to fetch existing datasets (status {response.status_code})")
        except Exception as fetch_error:
            QMessageBox.critical(self, "Error", f"Error fetching existing datasets: {fetch_error}")
            return

        # Prepare catalog if not already created
        catalog_json = {
            "@context": {
                "dcat": "http://www.w3.org/ns/dcat#",
                "dct": "http://purl.org/dc/terms/",
                "foaf": "http://xmlns.com/foaf/0.1/",
                "xsd": "http://www.w3.org/2001/XMLSchema#"
            },
            "@id": f"https://example.org/catalogs/{catalog_id}",
            "@type": "dcat:Catalog",
            "dct:title": {"@language": "en", "@value": "AAS Dataset Catalog"},
            "dct:description": "Catalog containing datasets mapped from AAS.",
            "dct:issued": {"@type": "xsd:date", "@value": today},
            "dct:publisher": {"@type": "foaf:Agent", "foaf:name": "Fraunhofer IPA"},
            "dcat:dataset": [
                {
                    "@id": f"https://example.org/datasets/{d['id_short'].replace(' ', '_').lower()}",
                    "@type": "dcat:Dataset"
                }
                for d in self.datasets if d["uuid"] not in existing_uuids
            ]
        }

        # Upload the catalog
        try:
            response = requests.put(catalog_url, json=catalog_json, headers=headers)
            self.output_text.append(f"Catalog upload status: {response.status_code}\n{response.text}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))
            return

        # Upload each non-existing dataset
        for d in self.datasets:
            if d["uuid"] in existing_uuids:
                self.output_text.append(f"Skipping {d['uuid']} (already exists)")
                continue

            ds_id = d["id_short"].replace(" ", "_").lower()
            dataset_url = f"{host}{base_path}/catalogues/{catalog_id}/datasets/origin?originalId={ds_id}"

            payload = {
                "@context": catalog_json["@context"],
                "@id": f"https://example.org/datasets/{ds_id}",
                "@type": "dcat:Dataset",
                "dct:title": {"@value": d["id_short"]},
                "dct:description": f"Dataset for AAS model: {d['id_short']}",
                "dct:identifier": f"urn:uuid:{d['uuid']}",
                "dct:issued": {"@type": "xsd:date", "@value": today},
                "dct:publisher": {"@type": "foaf:Agent", "foaf:name": "Fraunhofer IPA"},
                "dcat:keyword": d["tags"],
                "dct:language": {
                    "@type": "dct:LinguisticSystem",
                    "@id": "http://id.loc.gov/vocabulary/iso639-1/en"
                }
            }

            try:
                resp = requests.put(dataset_url, json=payload, headers=headers)

                if resp.status_code == 201:
                    self.output_text.append(f"Published {ds_id}: Dataset created successfully.")
                elif resp.status_code == 200:
                    self.output_text.append(f"Updated {ds_id}: Dataset updated successfully.")
                elif resp.status_code == 204:
                    self.output_text.append(f"Published {ds_id}: Catalog registered successfully.")
                elif resp.status_code == 304:
                    self.output_text.append(f"Skipped {ds_id}: Already exists in Piveau (HTTP 304).")
                else:
                    self.output_text.append(f"{ds_id}: Received unexpected status {resp.status_code}.\n{resp.text}")

            except Exception as ex:
                self.output_text.append(f"Failed to publish {ds_id}: {ex}")

        QMessageBox.information(self, "Publish Complete", "New datasets published to Piveau successfully.")

class AAS2DCATWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AAS2DCAT Tool v1")
        self.setGeometry(100, 100, 900, 600)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)

        #main layout
        main_layout = QVBoxLayout()
        # Logos
        logo_layout = QHBoxLayout()

        fraunhofer_logo = QLabel()
        fraunhofer_pixmap = QPixmap("Fraunhofer_IPA_logo-3550647438.png")
        fraunhofer_logo.setPixmap(fraunhofer_pixmap.scaledToHeight(75, Qt.SmoothTransformation))
        logo_layout.addWidget(fraunhofer_logo)

        kiplatform_logo = QLabel()
        ki_pixmap = QPixmap("KI-Allianz-logo@4x-657316393.png")
        kiplatform_logo.setPixmap(ki_pixmap.scaledToHeight(60, Qt.SmoothTransformation))
        logo_layout.addWidget(kiplatform_logo)

        main_layout.addLayout(logo_layout)

        # Layouts

        form_layout = QHBoxLayout()
        button_layout = QHBoxLayout()

        # Input fields
        self.registry_url_input = QLineEdit()
        self.registry_url_input.setPlaceholderText("Enter Registry URL (e.g., http://localhost:8090)")
        self.repository_url_input = QLineEdit()
        self.repository_url_input.setPlaceholderText("Enter Repository URL (e.g., https://localhost:8080)")

        form_layout.addWidget(QLabel("Registry URL:"))
        form_layout.addWidget(self.registry_url_input)
        form_layout.addWidget(QLabel("Repository URL:"))
        form_layout.addWidget(self.repository_url_input)

        # Fetch button
        fetch_button = QPushButton("Fetch AAS Models")
        fetch_button.clicked.connect(self.fetch_aas_models)
        button_layout.addWidget(fetch_button)

        # Create dataset button
        create_dataset_button = QPushButton("Create Dataset")
        create_dataset_button.clicked.connect(self.open_dataset_window)
        button_layout.addWidget(create_dataset_button)

        # Table
        self.aas_table = QTableWidget()
        self.aas_table.setColumnCount(4)
        self.aas_table.setHorizontalHeaderLabels(["UUID", "ID Short", "Global Asset ID", "Submodels"])

        # Assemble layout
        main_layout.addLayout(form_layout)
        main_layout.addLayout(button_layout)
        main_layout.addWidget(self.aas_table)
        self.central_widget.setLayout(main_layout)

        self.fetched_aas = []

    def fetch_aas_models(self):
        registry_url = self.registry_url_input.text().strip()
        if not registry_url:
            QMessageBox.warning(self, "Missing Input", "Please enter a valid registry URL.")
            return
        
        endpoints = [
        f"{registry_url}/api/v3.0/shell-descriptors",
        f"{registry_url}/shell-descriptors"
        ]
        data = None
        for url in endpoints:
            try:
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                data = response.json().get("result", [])
                break  # Exit loop on first successful response
            except requests.exceptions.RequestException as e:
                print(f"Attempt to fetch from {url} failed: {e}")
                continue

        if data is None:
            QMessageBox.critical(self, "Error", "Failed to fetch data from both endpoints.")
            return

        self.fetched_aas = []
        self.aas_table.setRowCount(len(data))
        for row, aas in enumerate(data):
            uuid = aas.get("id", "")
            id_short = aas.get("idShort", "")
            global_asset_id = aas.get("globalAssetId", "")
            submodel_descriptors = aas.get("submodelDescriptors") or []
            submodel_names = ", ".join(
                sub.get("idShort", "") for sub in submodel_descriptors
            )
            self.aas_table.setItem(row, 0, QTableWidgetItem(uuid))
            self.aas_table.setItem(row, 1, QTableWidgetItem(id_short))
            self.aas_table.setItem(row, 2, QTableWidgetItem(global_asset_id))
            self.aas_table.setItem(row, 3, QTableWidgetItem(submodel_names))


            self.fetched_aas.append({
                "uuid": uuid,
                "id_short": id_short,
                "global_asset_id": global_asset_id,
                "submodels": [
                    {
                        "id": sub.get("id", ""),
                        "id_short": sub.get("idShort", ""),
                        "endpoint": [ep["protocolInformation"]["href"] for ep in sub.get("endpoints", []) if "protocolInformation" in ep]
                    }
                    for sub in submodel_descriptors
                ]
            })

            self.aas_table.resizeColumnsToContents()
            self.aas_table.resizeRowsToContents()
            # Add 1–2 cm (approx 40–80 px) extra to each column
            for col in range(self.aas_table.columnCount()):
                current_width = self.aas_table.columnWidth(col)
                self.aas_table.setColumnWidth(col, current_width + 60) 



    def open_dataset_window(self):
        if not self.fetched_aas:
            QMessageBox.warning(self, "No AAS", "Please fetch AAS models first.")
            return
        dialog = DatasetCreationWindow(self.fetched_aas)
        dialog.exec_()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AAS2DCATWindow()
    window.show()
    sys.exit(app.exec_())
