import json
import datetime

INPUT_FILE = "firestore_structure.json"
OUTPUT_FILE = "FIRESTORE_STRUCTURE.md"

def main():
    try:
        with open(INPUT_FILE, "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"Error: {INPUT_FILE} not found.")
        return

    # Sort collections by name
    collections = sorted(data.keys())

    with open(OUTPUT_FILE, "w") as f:
        # Header
        f.write(f"# Struttura Firestore Attuale\n\n")
        f.write(f"Esportata il: {datetime.date.today()}\n\n")
        f.write(f"## Collections Root\n\n")

    # Function to print structure recursively
    def print_structure(col_name, data, depth=1):
        indent = "#" * (2 + depth)
        
        # If data is None or empty
        if not data:
            f.write(f"{indent} `{col_name}/` (Empty or Error)\n\n")
            return

        fields = data.get("fields", [])
        subcollections = data.get("subcollections", {})

        f.write(f"{indent} `{col_name}/`\n")
        f.write(f"**Path**: `.../{col_name}/{{docId}}`\n\n")
        
        if fields:
            f.write(f"**Campi rilevati**:\n")
            for field in fields:
                f.write(f"- `{field}`\n")
            f.write("\n")
        
        if subcollections:
            f.write(f"**Sottocollezioni di `{col_name}`**:\n")
            for sub_name, sub_data in subcollections.items():
                print_structure(sub_name, sub_data, depth + 1)
        
        if depth == 1:
            f.write("---\n\n")

    for i, col_name in enumerate(collections, 1):
        f.write(f"### {i}. ") # Numbering only for root
        print_structure(col_name, data[col_name], depth=1)

    print(f"✅ Updated {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
