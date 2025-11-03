# piveau_publisher.py
import base64
import datetime
import requests
from PyQt5.QtWidgets import QMessageBox


def encode_aas_identifier(aas_id: str) -> str:
    """Return Base64URL encoded version of an AAS or Submodel ID."""
    return base64.urlsafe_b64encode(aas_id.encode()).decode().rstrip("=")


def publish_to_piveau(self, window):
    """Publish created and LLM-enriched datasets to Piveau."""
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

    # ✅ Determine repository base dynamically
    user_repo = self.repository_url.strip().rstrip("/")
    print("user_reppo", user_repo)

    if self.selected_server == "fa3st":
        aas_repo_base = f"{user_repo}/api/v3.0"
        window.output_text.append(f"🔗 Using FA³ST repository base: {aas_repo_base}")
    elif self.selected_server == "basyx":
        # Ensure BaSyx always uses HTTP (not HTTPS)
        user_repo_http = user_repo.replace("https://", "http://")
        aas_repo_base = f"{user_repo_http}"
        print("aas_repo_base", aas_repo_base)
        window.output_text.append(f"🔗 Using BaSyx repository base: {aas_repo_base}")
    else:
        QMessageBox.warning(window, "Server Not Selected", "Please select FA³ST or BaSyx server.")
        return

    if not hasattr(window, "datasets") or not window.datasets:
        QMessageBox.warning(window, "No Datasets", "Please create or categorize datasets first.")
        return

    datasets_to_publish = window.datasets

    # --- Fetch existing datasets in catalog ---
    existing_uuids = set()
    try:
        response = requests.get(f"{host}{base_path}/catalogues/{catalog_id}/datasets", headers=headers)
        if response.status_code == 200:
            datasets = response.json()
            # ✅ Defensive handling of API response types
            if isinstance(datasets, list):
                for ds in datasets:
                    if isinstance(ds, dict):  # only process dicts safely
                        identifier = ds.get("dct:identifier", "")
                        if isinstance(identifier, str) and identifier.startswith("urn:uuid:"):
                            existing_uuids.add(identifier.replace("urn:uuid:", ""))
                    else:
                        window.output_text.append(f"⚠️ Skipped non-dict entry in datasets: {ds}")
            elif isinstance(datasets, dict):
                result = datasets.get("result", [])
                for ds in result:
                    if isinstance(ds, dict):
                        identifier = ds.get("dct:identifier", "")
                        if isinstance(identifier, str) and identifier.startswith("urn:uuid:"):
                            existing_uuids.add(identifier.replace("urn:uuid:", ""))
            else:
                window.output_text.append(f"⚠️ Unexpected dataset format: {type(datasets).__name__}")

    except Exception as fetch_error:
        QMessageBox.critical(window, "Error", f"Error fetching existing datasets: {fetch_error}")
        return

    # --- Upload catalog ---
    catalog_json = {
        "@context": {
            "dcat": "http://www.w3.org/ns/dcat#",
            "dct": "http://purl.org/dc/terms/",
            "foaf": "http://xmlns.com/foaf/0.1/",
            "vcard": "http://www.w3.org/2006/vcard/ns#",
            "xsd": "http://www.w3.org/2001/XMLSchema#"
        },
        "@id": f"https://example.org/catalogs/{catalog_id}",
        "@type": "dcat:Catalog",
        "dct:title": {"@language": "en", "@value": "AAS Dataset Catalog"},
        "dct:description": "Catalog containing datasets mapped from AAS to DCAT-AP JRC.",
        "dct:issued": {"@type": "xsd:date", "@value": today},
        "dct:publisher": {
            "@type": "foaf:Agent",
            "foaf:name": "Fraunhofer IPA",
            "foaf:mbox": "mailto:your-email@ipa.fraunhofer.de"
        }
    }

    try:
        response = requests.put(catalog_url, json=catalog_json, headers=headers)
        window.output_text.append(f"Catalog upload status: {response.status_code}\n{response.text}")
    except Exception as e:
        QMessageBox.critical(window, "Error", str(e))
        return

    success_count = exists_count = failed_count = 0

    # --- Process each dataset ---
    for d in datasets_to_publish:
        try:
            if d["uuid"] in existing_uuids:
                window.output_text.append(f"ℹ️ {d['id_short']}: Skipped (already exists).")
                exists_count += 1
                continue

            ds_id = d["id_short"].replace(" ", "_").lower()
            dataset_url = f"{host}{base_path}/catalogues/{catalog_id}/datasets/origin?originalId={ds_id}"

            category = d.get("category", "Production")
            keywords = d.get("keywords", [])
            description = d.get("description", f"Dataset mapped from AAS model: {d['id_short']}")

            # --- Fetch submodels depending on server type ---
            aas_encoded = encode_aas_identifier(d["uuid"])

            # ✅ Different handling for FA³ST and BaSyx
            if self.selected_server == "fa3st":
                aas_url = f"{aas_repo_base}/shells/{aas_encoded}"
                sm_response = requests.get(aas_url, verify=False)

                d["submodels"] = []
                if sm_response.status_code == 200:
                    sm_json = sm_response.json()
                    if "submodels" in sm_json:
                        d["submodels"] = [
                            {"id": sm["keys"][0]["value"], "id_short": sm["keys"][0]["value"]}
                            for sm in sm_json["submodels"]
                            if "keys" in sm and sm["keys"]
                        ]
                        window.output_text.append(f"✅ Found {len(d['submodels'])} submodels for {d['id_short']}")
                    else:
                        window.output_text.append(f"⚠️ No submodels found for {d['id_short']}")
                else:
                    window.output_text.append(f"⚠️ Failed to fetch AAS for {d['id_short']} (HTTP {sm_response.status_code})")

            elif self.selected_server == "basyx":
                # ✅ For BaSyx: fetch submodels from AAS shell, then build encoded submodel URLs
                aas_url = f"{aas_repo_base}/shells/{aas_encoded}"
                print("aas_url_basyx", aas_url)
                sm_response = requests.get(aas_url, verify=False)

                d["submodels"] = []
                if sm_response.status_code == 200:
                    sm_json = sm_response.json()
                    if "submodels" in sm_json:
                        for sm in sm_json["submodels"]:
                            if "keys" in sm and sm["keys"]:
                                # ✅ Clean submodel_id to always use http:// not https://
                                submodel_id = sm["keys"][0]["value"].replace("https://", "http://")
                                submodel_encoded = encode_aas_identifier(submodel_id)
                                submodel_url = f"{aas_repo_base}/submodels/{submodel_encoded}"

                                d["submodels"].append({
                                    "id": submodel_id,
                                    "id_short": submodel_id,
                                    "submodel_url": submodel_url
                                })
                        window.output_text.append(f"✅ Found {len(d['submodels'])} submodels for {d['id_short']}")
                    else:
                        window.output_text.append(f"⚠️ No submodels found for {d['id_short']}")
                else:
                    window.output_text.append(f"⚠️ Failed to fetch AAS shell for {d['id_short']} (HTTP {sm_response.status_code})")

            else:
                aas_url = ""


            if sm_response.status_code == 200:
                sm_json = sm_response.json()
                if "submodels" in sm_json:
                    d["submodels"] = [
                        {"id": sm["keys"][0]["value"], "id_short": sm["keys"][0]["value"]}
                        for sm in sm_json["submodels"]
                        if "keys" in sm and sm["keys"]
                    ]
                    window.output_text.append(f"✅ Found {len(d['submodels'])} submodels for {d['id_short']}")
                else:
                    window.output_text.append(f"⚠️ No submodels found for {d['id_short']}")
            else:
                window.output_text.append(f"⚠️ Failed to fetch AAS for {d['id_short']} (HTTP {sm_response.status_code})")

            # --- Build correct submodel URLs ---
            distributions = [{
                "@type": "dcat:Distribution",
                "dct:title": {"@value": f"{d['id_short']} (AAS Shell)"},
                "dcat:accessURL": {"@id": aas_url},
                "dct:format": {"@value": "JSON"},
                "dct:license": {"@id": "https://creativecommons.org/publicdomain/zero/1.0/"}
            }]

            for sm in d.get("submodels", []):
                sm_encoded = encode_aas_identifier(sm["id"])

                if self.selected_server == "fa3st":
                    sm_url = f"{aas_repo_base}/shells/{aas_encoded}/submodels/{sm_encoded}"
                elif self.selected_server == "basyx":
                    # ✅ Use the precomputed submodel_url if available
                    sm_url = sm.get("submodel_url", f"{aas_repo_base}/submodels/{sm_encoded}")
                else:
                    sm_url = ""

                distributions.append({
                    "@type": "dcat:Distribution",
                    "dct:title": {"@value": f"{sm['id_short']} (Submodel)"},
                    "dcat:accessURL": {"@id": sm_url},
                    "dct:format": {"@value": "JSON"},
                    "dct:license": {"@id": "https://creativecommons.org/publicdomain/zero/1.0/"}
                })

            # --- Build DCAT-AP JRC dataset payload ---
            dataset_payload = {
                "@context": catalog_json["@context"],
                "@id": f"https://example.org/datasets/{ds_id}",
                "@type": "dcat:Dataset",
                "dct:title": {"@value": d["id_short"]},
                "dct:description": {"@value": description},
                "dct:identifier": f"urn:uuid:{d['uuid']}",
                "dct:issued": {"@type": "xsd:date", "@value": today},
                "dct:modified": {"@type": "xsd:date", "@value": today},
                "dct:creator": {
                    "@type": "foaf:Agent",
                    "foaf:name": "Fraunhofer IPA Research Team",
                    "foaf:mbox": "mailto:fks@ipa.fraunhofer.de"
                },
                "dct:publisher": {
                    "@type": "foaf:Agent",
                    "foaf:name": "Fraunhofer IPA",
                    "foaf:mbox": "mailto:info@ipa.fraunhofer.de"
                },
                "dcat:contactPoint": {
                    "@type": "vcard:Organization",
                    "vcard:fn": "Fraunhofer IPA",
                    "vcard:hasEmail": "mailto:fks@ipa.fraunhofer.de",
                    "vcard:hasTelephone": "+49 711 970 1279"
                },
                "dcat:keyword": [{"@value": kw} for kw in keywords],
                "dcat:theme": {"@id": f"https://example.org/themes/{category.lower()}"},
                "dcat:distribution": distributions,
                "owl:versionInfo": {"@value": "1.0"},
                "dct:license": {
                    "@id": "https://creativecommons.org/publicdomain/zero/1.0/",
                    "@type": "dct:LicenseDocument"
                },
                "dct:language": {
                    "@type": "dct:LinguisticSystem",
                    "@id": "http://id.loc.gov/vocabulary/iso639-1/en"
                }
            }

            # --- Upload dataset ---
            resp = requests.put(dataset_url, json=dataset_payload, headers=headers)
            if resp.status_code in (200, 201):
                window.output_text.append(f"✅ {ds_id}: Published successfully ({resp.status_code})")
                success_count += 1
            else:
                window.output_text.append(f"⚠️ {ds_id}: Error {resp.status_code}\n{resp.text}")
                failed_count += 1

        except Exception as ex:
            window.output_text.append(f"❌ {d.get('id_short', 'unknown')}: Exception: {ex}")
            failed_count += 1

    # --- Summary ---
    summary = (
        f"✅ Successfully published: {success_count}\n"
        f"ℹ️ Already existed: {exists_count}\n"
        f"⚠️ Failed uploads: {failed_count}\n\n"
        f"Total processed: {len(datasets_to_publish)}"
    )

    QMessageBox.information(window, "Publish Summary", f"Publishing to Piveau completed.\n\n{summary}")
