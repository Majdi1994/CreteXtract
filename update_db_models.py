
import sqlite3
import json
import os

DB_PATH = os.path.join(os.getcwd(), "minimal_modular", "app.db")

def update_config():
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    keys_to_update = {
        "openai_model": ["gpt-5.2"],
        "gemini_model": ["gemini-3-pro-preview"]
    }
    
    # Also check generic 'llm_model' just in case
    extra_keys = ["llm_model"]

    try:
        # First, find what keys exist specifically 
        cur.execute("SELECT key, allowed_values FROM config WHERE key IN ('openai_model', 'gemini_model', 'llm_model')")
        rows = cur.fetchall()
        
        for row in rows:
            key = row['key']
            current_allowed_json = row['allowed_values']
            print(f"Found key: {key}")
            print(f"Current allowed: {current_allowed_json}")
            
            if current_allowed_json:
                allowed_list = json.loads(current_allowed_json)
                
                # Determine which models to add
                models_to_add = keys_to_update.get(key, [])
                
                # Check for generic list which might need all
                if key == "llm_model":
                     models_to_add = ["gpt-5.2", "gemini-3-pro-preview"]

                changed = False
                for model in models_to_add:
                    if model not in allowed_list:
                        print(f"Adding {model} to {key}")
                        allowed_list.append(model)
                        changed = True
                    else:
                        print(f"{model} already in {key}")
                
                if changed:
                    new_allowed_json = json.dumps(allowed_list)
                    cur.execute("UPDATE config SET allowed_values = ? WHERE key = ?", (new_allowed_json, key))
                    print(f"Updated {key}")
                else:
                    print(f"No changes needed for {key}")

        conn.commit()
        print("Database update complete.")

    except Exception as e:
        print(f"Error updating config: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    update_config()
