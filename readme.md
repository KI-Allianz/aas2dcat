##🧩 General Description

AAS2DCAT Tool is a standalone desktop application developed with Python (PyQt5) for mapping Asset Administration Shell (AAS) models to DCAT-AP JRC datasets and publishing them to the Piveau Hub.
It is designed to support interoperability between Industry 4.0 asset data and European Data Space cataloging standards.

The tool allows users to:

Connect to FA³ST or BaSyx AAS repositories.

Retrieve AAS shells and their submodels dynamically.

Enrich metadata with categories, descriptions, and keywords.

Automatically map AAS data to DCAT-AP JRC format.

Publish the mapped datasets to the Piveau platform via API.

The GUI provides an intuitive way to browse AAS models, configure dataset metadata, and track publication logs in real time.

##⚙️ Installation & Setup Instructions
🪟 Prerequisites

Windows 10/11 (64-bit)

Python 3.9+ (if running from source)

Internet access (for connecting to Piveau Hub and repositories)

Optional: FA³ST or BaSyx running locally (e.g., localhost:8081, localhost:8082, etc.)

🧰 Option 1 — Run from Source Code

Clone or download this repository:

git clone https://github.com/your-repo/AAS2DCAT.git
cd AAS2DCAT


Create and activate a virtual environment:

python -m venv .venv
.venv\Scripts\activate


Install dependencies:

pip install -r requirements.txt


Run the application:

python pyqt.py

🪄 Option 2 — Run as Standalone EXE (No Python Required)

If you have the prebuilt executable (pyqt.exe):

Go to the dist/ folder:

cd dist


Run the tool:

pyqt.exe


The application window should appear with:

Fields for entering Registry URL and Repository URL

Toggle for FA³ST / BaSyx

Buttons for fetching AAS models and creating datasets

##🧩 User Instructions

Select Server Type:
Choose FA³ST Server or BaSyx Server using the toggle.

Enter Repository and Registry URLs:
Example:

FA³ST → https://localhost:8082/api/v3.0

BaSyx → http://localhost:8081

Fetch AAS Models:
Click Fetch AAS Models to load all available AAS shells.

Create Dataset:
Click Open Dataset Creation Window to categorize and describe each dataset.

Publish to Piveau:
Click Publish to send datasets to the configured Piveau Hub catalog (aas-datasets).

View Logs:
The output panel displays success, warnings, or errors for each step.

##🧾 Notes

The app includes icons and logos located in the assets/ folder.

The standalone .exe is built with PyInstaller, bundling all dependencies for easy distribution.

To change the app icon, replace assets/app.ico and rebuild with:

pyinstaller --noconfirm --onefile --windowed pyqt.py --add-data "assets;assets" --icon=assets/app.ico

##🧑‍💻 Developer Info

Developed at Fraunhofer IPA – DigiTools Department
for integration of AAS-based datasets into European data space infrastructures.