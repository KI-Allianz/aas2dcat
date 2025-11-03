# dataset_window.py
import json
import requests
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QLabel, 
    QLineEdit, QMessageBox, QPushButton, QTableWidget, 
    QTableWidgetItem, QTextEdit, QVBoxLayout, QHBoxLayout, QHeaderView
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QTextOption

from llm_module import enrich_with_llm  
from piveau_publisher import publish_to_piveau 


class DatasetCreationWindow(QDialog):
    """Main dialog for creating, enriching, and publishing AAS datasets."""

    def __init__(self, aas_list, selected_server, repository_url):
        super().__init__()
        self.setWindowTitle("Create Dataset from AAS")
        self.aas_list = aas_list
        self.selected_server = selected_server
        self.repository_url = repository_url 
        # Automatically scale with screen size
        screen_geometry = QApplication.desktop().availableGeometry()
        screen_width = screen_geometry.width()
        screen_height = screen_geometry.height()
        self.resize(int(screen_width * 0.8), int(screen_height * 0.7))  # 80% width, 70% height

        layout = QVBoxLayout()

        # --- Table setup ---
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Select", "UUID", "ID Short", "Tag"])
        self.table.setRowCount(len(aas_list))

        for row, aas in enumerate(aas_list):
            checkbox = QCheckBox()
            checkbox.setChecked(False)
            self.table.setCellWidget(row, 0, checkbox)

            # UUID and ID Short
            self.table.setItem(row, 1, QTableWidgetItem(aas["uuid"]))
            self.table.setItem(row, 2, QTableWidgetItem(aas["id_short"]))

            # Tag dropdown
            tag_combo = QComboBox()
            tag_combo.addItems(["Machine AAS", "Process AAS", "Product AAS", "Custom Tag"])
            tag_combo.setEditable(False)

            def handle_tag_change(index, combo=tag_combo):
                if combo.itemText(index) == "Custom Tag":
                    combo.setEditable(True)
                    combo.setEditText("")
                    combo.lineEdit().setPlaceholderText("Enter custom tag")
                    combo.lineEdit().setFocus()
                else:
                    combo.setEditable(False)

            tag_combo.currentIndexChanged.connect(handle_tag_change)
            self.table.setCellWidget(row, 3, tag_combo)

        layout.addWidget(self.table)

        # --- Workflow buttons ---
        workflow_layout = QHBoxLayout()
        self.create_button = QPushButton("🟢 Create Dataset")
        self.create_button.clicked.connect(self.create_dataset)
        workflow_layout.addWidget(self.create_button)

        self.llm_button = QPushButton("🧠 Categorize Selected Datasets (LLM)")
        self.llm_button.clicked.connect(self.categorize_aas_with_llm)
        workflow_layout.addWidget(self.llm_button)

        self.llm_status_label = QLabel("")
        self.llm_status_label.setStyleSheet("color: gray; font-style: italic;")
        workflow_layout.addWidget(self.llm_status_label)
        workflow_layout.addStretch()
        layout.addLayout(workflow_layout)

        # --- Output log ---
        self.output_text = QTextEdit()
        self.output_text.setPlaceholderText("Activity log and messages will appear here...")
        self.output_text.setMinimumHeight(150)
        layout.addWidget(self.output_text)

        # --- Publish + Delete buttons ---
        piveau_layout = QHBoxLayout()

        self.publish_button = QPushButton("🟣 Publish to Piveau")
        self.publish_button.clicked.connect(lambda: publish_to_piveau(self, self))
        piveau_layout.addWidget(self.publish_button)

        self.delete_dataset_button = QPushButton("🔴 Delete Selected Dataset from Piveau")
        self.delete_dataset_button.clicked.connect(self.delete_selected_dataset)
        piveau_layout.addWidget(self.delete_dataset_button)

        self.delete_catalog_button = QPushButton("⚫ Delete Entire Catalogue from Piveau")
        self.delete_catalog_button.clicked.connect(self.delete_catalog)
        piveau_layout.addWidget(self.delete_catalog_button)

        layout.addLayout(piveau_layout)
        self.setLayout(layout)

        QTimer.singleShot(200, self.adjust_table_size)

    # === Your existing methods ===
    def categorize_aas_with_llm(self):
        """Generate + allow editing of LLM enrichment (category, keywords, description)."""
        if not hasattr(self, "datasets") or not self.datasets:
            QMessageBox.warning(self, "No Datasets", "Please create the dataset first before categorizing.")
            return

        aas_like_data = [
            {"idShort": ds["id_short"], "submodelDescriptors": [{"idShort": tag} for tag in ds["tags"]]}
            for ds in self.datasets
        ]

        # --- Show Loading Message ---
        self.llm_status_label.setText("⏳ Connecting to LLM server for response...")
        self.llm_button.setEnabled(False)
        QApplication.processEvents()  # force UI update before blocking call

        try:
            result = enrich_with_llm(aas_like_data, model="llama3", parent=self)
        except Exception as e:
            QMessageBox.critical(self, "LLM Error", f"Failed to connect to LLM:\n{e}")
            result = {}
        finally:
            # --- Reset UI ---
            self.llm_status_label.setText("")  # clear loading message
            self.llm_button.setEnabled(True)

        if not result:
            QMessageBox.warning(self, "LLM", "No results returned by the LLM.")
            return

        # --- Editable LLM Review Dialog ---
        dialog = QDialog(self)
        dialog.setWindowTitle("🧠 Review & Edit LLM Results")
        dialog.resize(1200, 700)

        layout = QVBoxLayout(dialog)

        # --- Table Setup ---
        table = QTableWidget()
        table.setColumnCount(4)
        table.setHorizontalHeaderLabels(["AAS ID Short", "Category", "Keywords (comma-separated)", "Description"])
        table.setRowCount(len(result))
        layout.addWidget(table)

        categories = ["Batteries", "Equipment", "Cells", "SupplyChain"]

        for row, (aas_name, meta) in enumerate(result.items()):
            # Column 0: AAS ID Short (read-only)
            id_item = QTableWidgetItem(aas_name)
            id_item.setFlags(id_item.flags() ^ Qt.ItemIsEditable)
            table.setItem(row, 0, id_item)

            # Column 1: Category dropdown
            combo = QComboBox()
            combo.addItems(categories)
            if meta.get("category") in categories:
                combo.setCurrentText(meta["category"])
            table.setCellWidget(row, 1, combo)

            # Column 2: Keywords editable
            kw_edit = QTableWidgetItem(", ".join(meta.get("keywords", [])))
            table.setItem(row, 2, kw_edit)

            # Column 3: Description as multi-line text box
            desc_edit = QTextEdit(meta.get("description", ""))
            desc_edit.setMinimumHeight(60)
            desc_edit.setWordWrapMode(QTextOption.WordWrap)
            desc_edit.setLineWrapMode(QTextEdit.WidgetWidth)
            table.setCellWidget(row, 3, desc_edit)

        # --- Auto-size & Formatting ---
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # AAS ID
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # Category
        header.setSectionResizeMode(2, QHeaderView.Stretch)           # Keywords
        header.setSectionResizeMode(3, QHeaderView.Stretch)           # Description

        table.verticalHeader().setDefaultSectionSize(80)
        table.setAlternatingRowColors(True)
        table.setStyleSheet("""
            QTableWidget {
                gridline-color: #ccc;
                font-size: 11pt;
            }
            QTextEdit {
                border: 1px solid #bbb;
                border-radius: 4px;
                padding: 3px;
                font-family: 'Segoe UI';
                font-size: 10pt;
            }
            QComboBox {
                font-size: 10pt;
            }
        """)

        # --- Buttons ---
        button_layout = QHBoxLayout()
        save_btn = QPushButton("✅ Save & Apply")
        save_btn.setMinimumWidth(150)
        close_btn = QPushButton("❌ Cancel")
        close_btn.setMinimumWidth(150)

        def save_and_close():
            """Save edited metadata back into datasets."""
            for row in range(table.rowCount()):
                aas_name = table.item(row, 0).text()
                cat_widget = table.cellWidget(row, 1)
                desc_widget = table.cellWidget(row, 3)
                kw_text = table.item(row, 2).text() if table.item(row, 2) else ""

                result[aas_name]["category"] = cat_widget.currentText()
                result[aas_name]["keywords"] = [k.strip() for k in kw_text.split(",") if k.strip()]
                result[aas_name]["description"] = desc_widget.toPlainText()

            for ds in self.datasets:
                if ds["id_short"] in result:
                    ds.update(result[ds["id_short"]])

            self.output_text.append("✅ LLM enrichment saved successfully.")
            self.output_text.append(json.dumps(result, indent=2))
            dialog.accept()

        save_btn.clicked.connect(save_and_close)
        close_btn.clicked.connect(dialog.reject)
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        button_layout.addWidget(close_btn)
        layout.addLayout(button_layout)

        dialog.setLayout(layout)
        dialog.exec_()


    def delete_selected_dataset(self):
        """Delete all checked datasets from the Piveau catalogue."""
        api_key = "HuBrePokey"
        host = "http://129.233.70.33"
        base_path = "/hub/repo"
        catalog_id = "aas-datasets"
        headers = {"X-API-Key": api_key}

        deleted = 0
        failed = 0
        not_found = 0
        total_selected = 0

        # Loop through all rows and check which ones are ticked
        for row in range(self.table.rowCount()):
            checkbox = self.table.cellWidget(row, 0)
            if not (checkbox and checkbox.isChecked()):
                continue  # skip unchecked rows
            total_selected += 1

            uuid_item = self.table.item(row, 1)
            id_short_item = self.table.item(row, 2)
            if not uuid_item or not id_short_item:
                self.output_text.append(f"⚠️ Row {row+1}: Missing UUID or ID Short.")
                continue

            uuid = uuid_item.text()
            id_short = id_short_item.text()
            ds_id = id_short.replace(" ", "_").lower()
            dataset_url = f"{host}{base_path}/catalogues/{catalog_id}/datasets/origin?originalId={ds_id}"

            try:
                resp = requests.delete(dataset_url, headers=headers)
                if resp.status_code in (200, 204):
                    self.output_text.append(f"✅ Deleted dataset {ds_id} successfully ({resp.status_code})")
                    deleted += 1
                elif resp.status_code == 404:
                    self.output_text.append(f"ℹ️ Dataset {ds_id} not found in catalog (HTTP 404)")
                    not_found += 1
                else:
                    self.output_text.append(f"⚠️ Failed to delete {ds_id}. Status: {resp.status_code}\n{resp.text}")
                    failed += 1
            except Exception as e:
                self.output_text.append(f"❌ Error deleting {ds_id}: {e}")
                failed += 1

        # Summary popup
        if total_selected == 0:
            QMessageBox.information(self, "No Selection", "Please check at least one dataset to delete.")
            return

        summary = (
            f"🧹 Deletion Summary:\n\n"
            f"✅ Successfully deleted: {deleted}\n"
            f"ℹ️ Not found: {not_found}\n"
            f"⚠️ Failed: {failed}\n\n"
            f"Total selected: {total_selected}"
        )

        QMessageBox.information(self, "Delete Summary", summary)


    def delete_catalog(self):
        reply = QMessageBox.question(
            self, "Confirm Deletion",
            "Are you sure you want to delete the ENTIRE catalogue 'aas-datasets'?\nAll datasets inside will be lost.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.No:
            return

        api_key = "HuBrePokey"
        host = "http://129.233.70.33"
        base_path = "/hub/repo"
        catalog_id = "aas-datasets"
        catalog_url = f"{host}{base_path}/catalogues/{catalog_id}"

        try:
            resp = requests.delete(catalog_url, headers={"X-API-Key": api_key})
            if resp.status_code in [200, 204]:
                self.output_text.append("✅ Deleted entire catalogue 'aas-datasets'.")
            else:
                self.output_text.append(f"⚠️ Failed to delete catalogue. Status: {resp.status_code}\n{resp.text}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def create_dataset(self):
        self.datasets = []
        for row in range(self.table.rowCount()):
            checkbox = self.table.cellWidget(row, 0)  # Select column
            if checkbox and checkbox.isChecked():     # ✅ Only take checked rows
                uuid = self.table.item(row, 1).text()
                id_short = self.table.item(row, 2).text()
                tag_widget = self.table.cellWidget(row, 3)
                tag = tag_widget.currentText() if tag_widget else ""
                self.datasets.append({
                    "uuid": uuid,
                    "id_short": id_short,
                    "tags": [tag]
                })

        # Display just for user info, but no parsing later
        self.output_text.setText("Generated Datasets:\n" + str(self.datasets))

        QTimer.singleShot(200, self.adjust_table_size)


    def adjust_table_size(self):
        self.table.resizeColumnsToContents()
        self.table.resizeRowsToContents()
        for col in range(self.table.columnCount()):
            current_width = self.table.columnWidth(col)
            self.table.setColumnWidth(col, current_width + 100)

    def handle_publish_click(self):
        publish_to_piveau(self)
