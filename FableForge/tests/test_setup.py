import os
import sys

def check_file(filepath):
    if os.path.exists(filepath):
        print(f"[PASS] Found {filepath}")
        return True
    else:
        print(f"[FAIL] Missing {filepath}")
        return False

def test_imports():
    try:
        from src import file_manager
        from src import gemini_client
        from src import input_handler
        from src import main
        print("[PASS] All modules imported successfully")
        return True
    except ImportError as e:
        print(f"[FAIL] Import error: {e}")
        return False
    except Exception as e:
        print(f"[FAIL] Unexpected error during import: {e}")
        return False

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.join(base_dir, "..")
    
    print("--- Verifying File Structure ---")
    files_to_check = [
        "config/prompt_dm.txt",
        "config/prompt_ai_player.txt",
        "config/.env",
        "src/file_manager.py",
        "src/gemini_client.py",
        "src/input_handler.py",
        "src/main.py"
    ]
    
    all_files_exist = True
    for f in files_to_check:
        if not check_file(os.path.join(project_root, f)):
            all_files_exist = False
            
    print("\n--- Verifying Imports ---")
    sys.path.append(project_root)
    imports_ok = test_imports()
    
    if all_files_exist and imports_ok:
        print("\n[SUCCESS] Project structure and imports verified.")
    else:
        print("\n[FAILURE] Some checks failed.")

if __name__ == "__main__":
    main()
