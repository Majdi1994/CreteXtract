
import sqlite3
import json
import os

DB_PATH = os.path.join(os.getcwd(), "minimal_modular", "app.db")

def fix_config():
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    try:
        # 1. Get the list of models from TRUNCATION_FALLBACK_MODEL which seems populated
        cur.execute("SELECT allowed_values FROM config WHERE key = 'TRUNCATION_FALLBACK_MODEL' AND user_id IS NULL")
        row = cur.fetchone()
        
        if not row or not row['allowed_values']:
            print("Could not find TRUNCATION_FALLBACK_MODEL to copy values from.")
            # Fallback list if DB is empty
            base_models = ["gpt-4o", "gemini-3-pro-preview", "gemini-2.0-flash"]
        else:
            base_models = json.loads(row['allowed_values'])

        print(f"Base models count: {len(base_models)}")
        
        # 2. Add requested models if missing
        new_models = ["gpt-5.2", "gemini-3-pro-preview"]
        for m in new_models:
            if m not in base_models:
                print(f"Adding {m}")
                base_models.append(m)
            else:
                print(f"{m} already present")
        
        # Sort for better UX
        # base_models.sort() 
        
        final_json = json.dumps(base_models)
        
        # 3. Update LLM_MODEL (Global)
        print("Updating LLM_MODEL allowed_values...")
        cur.execute("""
            UPDATE config 
            SET allowed_values = ? 
            WHERE key = 'LLM_MODEL' AND user_id IS NULL
        """, (final_json,))
        
        # 4. Update TRUNCATION_FALLBACK_MODEL (Global)
        print("Updating TRUNCATION_FALLBACK_MODEL allowed_values...")
        cur.execute("""
            UPDATE config 
            SET allowed_values = ? 
            WHERE key = 'TRUNCATION_FALLBACK_MODEL' AND user_id IS NULL
        """, (final_json,))
        
        # 5. Check if 'LLM_PROVIDER' key exists and needs specific models? 
        # Usually LLM parameters are grouped under LLM_MODEL.
        
        conn.commit()
        print("Update successful.")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    fix_config()
