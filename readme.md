# 🧩 AAS2DCAT Tool

AAS2DCAT Tool is a **PyQt5-based desktop application** developed to map **Asset Administration Shell (AAS)** models to **DCAT-AP JRC datasets** and publish them to the **Piveau Hub**.  
It bridges **Industry 4.0 data models** and **European Data Space standards** for dataset cataloging.

---

## 📘 General Description

The tool supports:
- 🔗 Connecting to **FA³ST** or **BaSyx** AAS repositories  
- 🧠 Retrieving AAS shells and submodels dynamically  
- 🗂️ Enriching datasets with metadata (keywords, descriptions, categories)  
- ⚙️ Mapping AAS models to **DCAT-AP JRC** format  
- ☁️ Publishing datasets directly to the **Piveau Hub**  

The application provides a simple GUI to:
- Browse AAS models
- View submodels
- Manage dataset information
- Monitor publication logs in real time

---
## 🏛️ About DCAT-AP JRC

DCAT-AP JRC is a specialized application profile of DCAT (Data Catalog Vocabulary) created by the European Commission Joint Research Centre (JRC). It extends the general DCAT-AP standard to support scientific, research, and technical datasets with enhanced metadata requirements.

### 🔍 Key Features of DCAT-AP JRC

- Ensures interoperability between European data portals and scientific datasets.

- Extends metadata fields for:

- Experimental datasets

- Simulation datasets

- Research workflows

- Versioning and provenance

- Supports FAIR principles (Findable, Accessible, Interoperable, Reusable).

- Used by the Piveau ecosystem, including the Piveau Hub.

### 🧩 Why DCAT-AP JRC in AAS2DCAT?

AAS2DCAT uses DCAT-AP JRC because:

- AAS submodels represent structured technical data.

- JRC profile ensures consistent metadata across EU data spaces.

- It allows mapping AAS semantic identifiers to dataset metadata.

- Piveau Hub expects DCAT-AP JRC–compliant payloads.


## ⚙️ System Requirements

| Component | Requirement |
|------------|--------------|
| **Operating System** | Windows 10 or 11 (64-bit) |
| **Python Version** | 3.9 or higher |
| **Dependencies** | Listed in `requirements.txt` |
| **Optional** | FA³ST or BaSyx repository service running locally |

---

## 🚀 Installation Instructions

### Option 1 — Run from Source Code

1. **Clone or download** the repository:
   ```bash
   git clone https://gitlab.cc-asp.fraunhofer.de/kia-datenplattform/aas2dcat.git
   cd AAS2DCAT

2. Create and activate a virtual environment:
   ```bash
    python -m venv .venv
    .venv\Scripts\activate

3. Install dependencies:
   ```bash
    pip install -r requirements.txt


4. Run the application:
   ```bash
    python pyqt.py

### Option 2 — Run as a Standalone Executable (No Python Required)

If you have a prebuilt pyqt.exe file:

1. Navigate to the dist/ folder:
   ```bash
    cd dist


2. Run the application:
   ```bash
    AAS2DCAT.exe


3. The GUI will appear with fields for:

- Registry URL

- Repository URL

- FA³ST / BaSyx server toggle

- Buttons to fetch AAS models and create datasets

# 🧭 User Instructions — AAS2DCAT Tool

Welcome to the **AAS2DCAT Tool**, a GUI-based application that maps **Asset Administration Shell (AAS)** data models to **DCAT-AP JRC** datasets and publishes them to the **Piveau Hub**.  
Follow the steps below to use the tool effectively.

---

## Getting Started

### Launch the Application

Depending on your installation method:

- **If running from Python source:**
  ```bash
  python pyqt.py

- **If using the standalone executable:**

  ```bash
    dist\AAS2DCAT.exe

## ⚙️ Step-by-Step Usage
### Step 1 — Select the AAS Server Type

At the top of the interface, select the AAS server you are working with:

- FA³ST Server

- BaSyx Server

This selection determines how the application constructs and encodes AAS and submodel URLs.

### Step 2 — Enter the URLs

You need to provide:

- Repository URL — where your AAS models are stored.

- Registry URL — where your AAS registry entries are maintained.

Example:

| Server Type | Repository URL                  | Registry URL                   |
|--------------|----------------------------------|----------------------------------|
| FA³ST        | https://localhost:8082/api/v3.0 | https://localhost:8083/registry |
| BaSyx        | http://localhost:8081           | http://localhost:8082/registry  |

💡 Tip:
For BaSyx, always use http:// (not https://) to avoid SSL issues.

### Step 3 — Fetch AAS Models

Click the "Fetch AAS Models" button.
The tool connects to the selected repository and retrieves all available AAS shells.

- If successful, a list of AAS models appears in the main window.

- The status log (bottom panel) will show messages like:

✅ Found 5 AAS models in repository.

### Step 4 — Create or Edit Datasets

Click "Open Dataset Creation Window" to:

- View available AAS models

- Assign a category (e.g., Production, Process, Transport)

- Add keywords, description, or metadata

- Preview the dataset mapping before publishing

When done, click Save Dataset.

💡 Each saved dataset will appear in the internal “Datasets” list, ready for publication.

### Step 5 — Publish Datasets to Piveau Hub

1. After creating datasets:

2. Click the "Publish to Piveau" button.

The app will:

- Encode each AAS identifier to Base64URL format.

- Fetch linked submodels.

- Map all metadata to DCAT-AP JRC structure.

- Upload each dataset to the Piveau Hub catalog (aas-datasets).

During this process, progress messages appear in the output window, for example:

🔗 Using BaSyx repository base: http://localhost:8081
✅ 3 datasets published successfully.
⚠️ 1 dataset already existed.

###  Step 6 — Review Output Logs

All publishing events (successes, warnings, and errors) appear in the log panel at the bottom.

Examples:

✅ Dataset “Battery_Cell_001” published successfully.

⚠️ Dataset “Motor_Shaft_002” already exists in catalog.

❌ Failed to reach repository: Connection refused.

You can scroll through or copy logs for review.

### 💡 Additional Tips
🪶 Updating the Repository URLs

You can update or switch repositories at any time. Just re-enter the URLs and click Fetch AAS Models again.

🧩 Handling BaSyx Submodels

For BaSyx, the tool automatically ensures that submodel URLs use http:// format before publishing to Piveau.

Example:

http://localhost:8081/submodels/aHR0cDovL2gyZ2lnYS9TdWJtb2RlbC9FeGFtcGxl

🧾 Exported Dataset Metadata

Each published dataset includes:

- AAS shell URL

- Submodel URLs

- Keywords, category, and description





🧰 Troubleshooting
| Problem | Cause | Solution |
|----------|--------|-----------|
| ❌ HTTPS appears in BaSyx URLs | Repository ID contains `https://` | The app normalizes URLs automatically — ensure input URL uses `http://` |
| ⚠️ No AAS models fetched | Invalid repository URL | Verify repository endpoint is reachable |
| ❌ Icon not visible in .exe | Cache or invalid `.ico` format | Rename icon to `app.ico` and rebuild |
| ⚙️ SSL certificate errors | Using self-signed HTTPS | Use `verify=False` in code or switch to `http://` |

Creator and publisher metadata (Fraunhofer IPA)

### Acknowledgment

This tool was developed in the R&D project “KI-Allianz Baden-Württemberg,” sub-project “Data Platform,” funded by the Ministry of Economic Affairs, Labour and Tourism of the State of Baden-Württemberg. The findings and results contribute to the activities of the cooperative KI-Allianz Baden-Württemberg eG.