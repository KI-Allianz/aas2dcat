import json
import re
import requests
from PyQt5.QtWidgets import QMessageBox


def clean_llm_output(text: str) -> str:
    """
    Extract and sanitize JSON-like output from LLM response.
    - Removes non-JSON text (e.g., "Here is the output...")
    - Handles ```json``` blocks
    - Balances braces if JSON is incomplete
    """
    # Remove markdown fences or comments
    text = re.sub(r"```json|```|Here is.*?:", "", text, flags=re.IGNORECASE | re.DOTALL)

    # Find first { and last }
    start = text.find("{")
    end = text.rfind("}") + 1
    if start == -1 or end <= 0:
        return "{}"

    json_str = text[start:end].strip()

    # Try to fix unbalanced braces
    open_braces = json_str.count("{")
    close_braces = json_str.count("}")
    if open_braces > close_braces:
        json_str += "}" * (open_braces - close_braces)

    return json_str


def enrich_with_llm(aas_data, model="llama3", parent=None):
    """
    Use LLM to categorize AAS and generate keywords + description.
    Returns: { idShort: { category, keywords, description } }
    """
    summary = [
        {
            "idShort": shell.get("idShort"),
            "submodels": [sm.get("idShort") for sm in shell.get("submodelDescriptors", [])],
        }
        for shell in aas_data
    ]

    prompt = f"""
You are an expert in Asset Administration Shells (AAS) and metadata creation for data catalogs.
For each AAS asset, provide:
1. Category (one of: Batteries, Equipment, Cells, SupplyChain)
2. 3–5 relevant keywords
3. A concise description (max 50 words) suitable for publication in a data catalog.

Input data:
{json.dumps(summary, indent=2)}

Return valid JSON only. No explanations, no comments.
Format:
{{
  "AAS_ID_SHORT": {{
    "category": "string",
    "keywords": ["kw1", "kw2", "kw3"],
    "description": "short description"
  }}
}}
"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=90,
        )

        raw_output = response.json().get("response", "")
        json_str = clean_llm_output(raw_output)

        try:
            parsed = json.loads(json_str)
            return parsed

        except json.JSONDecodeError as json_err:
            # Try lightweight repair if comma or brace is missing
            repaired = re.sub(r",\s*}", "}", json_str)
            repaired = re.sub(r",\s*\]", "]", repaired)
            try:
                parsed = json.loads(repaired)
                return parsed
            except Exception:
                if parent:
                    QMessageBox.critical(
                        parent,
                        "LLM Error",
                        f"Failed to parse LLM output:\n{json_err}\n\nRaw text:\n{raw_output[:700]}...",
                    )
                else:
                    print("⚠️ JSON parsing failed. Raw output:\n", raw_output)
                return {}

    except Exception as e:
        if parent:
            QMessageBox.critical(parent, "LLM Error", f"Failed to enrich with LLM:\n{e}")
        else:
            print(f"LLM Error: {e}")
        return {}
