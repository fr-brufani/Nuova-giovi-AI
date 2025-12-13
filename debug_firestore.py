import firebase_admin
from firebase_admin import credentials
from firebase_admin import firestore
import os
import json

if "GOOGLE_APPLICATION_CREDENTIALS" not in os.environ:
    print("No credentials env var")
    exit(1)

try:
    cred = credentials.Certificate(os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
    firebase_admin.initialize_app(cred)
    db = firestore.client()
    
    print("Connected. Exporting with recursion (max depth 3)...")

    def get_collection_structure(col_ref, depth=1):
        if depth > 3:
            return None
        
        print(f"{'  ' * (depth-1)}Exporting {col_ref.id}...")
        
        # Get one doc to sample fields
        try:
            docs = list(col_ref.limit(1).stream())
        except Exception as e:
            print(f"Error reading {col_ref.id}: {e}")
            return {"error": str(e)}

        structure = {
            "fields": [],
            "subcollections": {}
        }

        if docs:
            doc = docs[0]
            structure["fields"] = sorted(doc.to_dict().keys())
            
            # Subcollections
            for sub in doc.reference.collections():
                 sub_struct = get_collection_structure(sub, depth + 1)
                 if sub_struct:
                     structure["subcollections"][sub.id] = sub_struct
        
        return structure

    collections = db.collections()
    result = {}
    
    for col in collections:
        result[col.id] = get_collection_structure(col)

    with open("firestore_structure.json", "w") as f:
        json.dump(result, f, indent=2)
    print("Done.")

except Exception as e:
    print(f"Error: {e}")
