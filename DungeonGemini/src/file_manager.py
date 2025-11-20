import os

def read_file(filepath):
    """Reads content from a file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return None

def write_file(filepath, content):
    """Writes content to a file, overwriting it."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

def append_file(filepath, content):
    """Appends content to a file."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'a', encoding='utf-8') as f:
        f.write(content + "\n")

def load_prompt(name, config_dir):
    """Reads a prompt file from the config directory."""
    filepath = os.path.join(config_dir, f"{name}.txt")
    return read_file(filepath)

def save_gamestate(campaign_dir, state_text):
    """Overwrites gamestate.txt in the campaign directory."""
    filepath = os.path.join(campaign_dir, "gamestate.txt")
    write_file(filepath, state_text)

def append_history(campaign_dir, text):
    """Appends text to history.txt in the campaign directory."""
    filepath = os.path.join(campaign_dir, "history.txt")
    append_file(filepath, text)

def read_gamestate(campaign_dir):
    """Reads gamestate.txt from the campaign directory."""
    filepath = os.path.join(campaign_dir, "gamestate.txt")
    return read_file(filepath)

def read_history(campaign_dir):
    """Reads history.txt from the campaign directory."""
    filepath = os.path.join(campaign_dir, "history.txt")
    return read_file(filepath)

def log_debug(content):
    """Appends content to debug_gemini.log in the project root."""
    # Assuming project root is two levels up from src/file_manager.py
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    filepath = os.path.join(project_root, "debug_gemini.log")
    
    import datetime
    timestamp = datetime.datetime.now().isoformat()
    entry = f"\n[{timestamp}]\n{content}\n{'-'*80}\n"
    
    with open(filepath, 'a', encoding='utf-8') as f:
        f.write(entry)
