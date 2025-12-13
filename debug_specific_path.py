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
    
    print("Targeted search for messages structure (EXACT PATH)...")
    
    # Path from screenshot:
    # properties > 0mP8Ytlc7nvN4KbtPdcV > conversations > KkaTEUxZgkdDtpblwsV3 > messages
    
    prop_id = "0mP8Ytlc7nvN4KbtPdcV"
    conv_id = "KkaTEUxZgkdDtpblwsV3"
    
    messages_ref = db.collection("properties").document(prop_id)\
                     .collection("conversations").document(conv_id)\
                     .collection("messages")
    
    msg_path = f"properties/{prop_id}/conversations/{conv_id}/messages"
    print(f"Reading from: {msg_path}")
    
    messages = list(messages_ref.limit(1).stream())
    
    if not messages:
        print("No messages found in this specific path!")
        # Debug: check if conversation exists
        conv_doc = db.collection("properties").document(prop_id)\
                     .collection("conversations").document(conv_id).get()
        print(f"Conversation doc exists? {conv_doc.exists}")
        if conv_doc.exists:
             print(f"Conversation fields: {sorted(conv_doc.to_dict().keys())}")
        exit(0)
    
    msg = messages[0]
    print(f"Found message: {msg.id}")
    
    fields = sorted(msg.to_dict().keys())
    print("MESSAGES FIELDS:")
    print(json.dumps(fields, indent=2))
    
    with open("messages_structure.json", "w") as f:
        json.dump(fields, f)

except Exception as e:
    print(f"Error: {e}")
