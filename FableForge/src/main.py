"""
FableForge - Text-based D&D Game with AI Dungeon Master

Usage:
  Set USE_GUI=true in config/.env to enable GUI mode
  Set USE_GUI=false for console mode (default)
"""

import os
import sys
from dotenv import load_dotenv
from file_manager import load_prompt, save_gamestate, append_history, read_gamestate
from gemini_client import GeminiDM
from input_handler import ConsoleInput, AIInput

# Load environment variables first
load_dotenv(os.path.join(os.path.dirname(__file__), '../config/.env'))
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
THINKING_LEVEL = os.getenv("THINKING_LEVEL")
USE_GUI = os.getenv("USE_GUI", "false").lower() == "true"
ENABLE_IMAGES = os.getenv("ENABLE_IMAGES", "false").lower() == "true"
IMAGE_MODEL = os.getenv("IMAGE_MODEL", "imagen-4.0-generate-001")
IMAGE_STYLE = os.getenv("IMAGE_STYLE", "Fantasy art, detailed, atmospheric, cinematic lighting, high quality, detailed, atmospheric, 8k")

# Import GUI modules if needed
if USE_GUI:
    import tkinter as tk
    from gui import DungeonGUI
    from gui_input import GUIInput
    import threading

# Import image generator if enabled
if ENABLE_IMAGES and USE_GUI:
    from image_generator import ImageGenerator

if not API_KEY:
    print("Error: GEMINI_API_KEY not found in config/.env")
    sys.exit(1)

# Global GUI instance
gui = None
image_gen = None

def output(text, is_dm=False):
    """Unified output function for console or GUI"""
    if USE_GUI and gui:
        gui.display_output(text, is_dm=is_dm)
    else:
        print(text)

def get_user_input(prompt=""):
    """Unified input function for console or GUI"""
    if USE_GUI and gui:
        return gui.get_input(prompt)
    else:
        return input(prompt)

def setup_game():
    """Setup game - ask if new or load, then handle accordingly"""
    output("Welcome to FableForge!")
    
    # Check for existing campaigns
    saves_dir = os.path.join(os.path.dirname(__file__), "../saves")
    existing_campaigns = []
    if os.path.exists(saves_dir):
        existing_campaigns = [d for d in os.listdir(saves_dir) if os.path.isdir(os.path.join(saves_dir, d))]
    
    # Ask: New game or Load game?
    output("\n" + "="*50)
    output("1. Start New Game")
    if existing_campaigns:
        output("2. Load Saved Game")
        choice = get_user_input("\nEnter choice (1/2): ").strip()
    else:
        output("(No saved games found)")
        choice = "1"
    
    if choice == "2" and existing_campaigns:
        # LOAD EXISTING GAME
        output("\nSaved Games:")
        for i, campaign in enumerate(existing_campaigns, 1):
            output(f"  {i}. {campaign}")
        
        selection = get_user_input(f"\nSelect game (1-{len(existing_campaigns)}): ").strip()
        try:
            idx = int(selection) - 1
            if 0 <= idx < len(existing_campaigns):
                campaign_name = existing_campaigns[idx]
                campaign_dir = os.path.join(saves_dir, campaign_name)
                output(f"Loading: {campaign_name}")
                return campaign_dir, True  # Return (dir, is_loading)
            else:
                output("Invalid selection. Starting new game instead.")
        except ValueError:
            output("Invalid input. Starting new game instead.")
    
    # NEW GAME
    output("\n" + "="*50)
    output("Starting New Game")
    
    # Ask for campaign name
    campaign_name = get_user_input("\nEnter campaign name (default: campaign_session_1): ").strip() or "campaign_session_1"
    campaign_dir = os.path.join(saves_dir, campaign_name)
    
    # Check if campaign already exists
    if os.path.exists(campaign_dir):
        overwrite = get_user_input(f"Campaign '{campaign_name}' already exists. Overwrite? (y/n): ").lower()
        if overwrite != 'y':
            output("Cancelled. Exiting.")
            sys.exit(0)
    
    os.makedirs(campaign_dir, exist_ok=True)
    
    # Initialize empty gamestate
    initial_state = "TIME: Start of Adventure\nLOCATION: A mysterious tavern.\n\n[ACTIVE PLAYERS]\n(None yet)\n\n[WORLD STATE]\nThe adventure begins."
    save_gamestate(campaign_dir, initial_state)
    output(f"Created new campaign: {campaign_name}")
    
    return campaign_dir, False  # Return (dir, is_loading)

def run_game():
    """Main game logic (runs in thread if GUI mode)"""
    global gui, image_gen
    
    campaign_dir, is_loading = setup_game()
    config_dir = os.path.join(os.path.dirname(__file__), "../config")
    
    # Localization
    lang_code = os.getenv("LANGUAGE", "EN").upper()
    
    dm_prompt_file = "prompts/prompt_dm"
    ai_player_prompt_file = "prompts/prompt_ai_player"
    
    if lang_code == "ZH":
        if os.path.exists(os.path.join(config_dir, "prompts/prompt_dm_zh.txt")):
            dm_prompt_file = "prompts/prompt_dm_zh"
        if os.path.exists(os.path.join(config_dir, "prompts/prompt_ai_player_zh.txt")):
            ai_player_prompt_file = "prompts/prompt_ai_player_zh"

    # Load Prompts
    dm_prompt = load_prompt(dm_prompt_file, config_dir)
    ai_player_prompt = load_prompt(ai_player_prompt_file, config_dir)
    
    if lang_code == "ZH":
        lang_instruction = "\n\nIMPORTANT: You must respond in Chinese."
        dm_prompt += lang_instruction
        ai_player_prompt += lang_instruction
    elif lang_code != "EN":
        lang_instruction = f"\n\nIMPORTANT: You must respond in {lang_code}."
        dm_prompt += lang_instruction
        ai_player_prompt += lang_instruction
    
    # Initialize DM
    dm = GeminiDM(API_KEY, dm_prompt, model_name=MODEL_NAME, thinking_level=THINKING_LEVEL)
    
    # Initialize Image Generator if enabled
    if ENABLE_IMAGES and USE_GUI:
        image_gen = ImageGenerator(API_KEY, model_name=IMAGE_MODEL, style_prompt=IMAGE_STYLE)
    
    # Campaign selection (for NEW games only)
    campaign_text = ""
    if not is_loading:
        output("\n" + "="*50)
        output("Select Campaign Type:")
        output("1. Random Adventure (Default)")
        output("2. The Goblin's Ransom (Prepared)")
        choice = get_user_input("\nEnter choice (1/2): ").strip()
        
        if choice == "2":
            campaign_file = "campaigns/campaign_goblin_zh.txt" if lang_code == "ZH" else "campaigns/campaign_goblin.txt"
            try:
                with open(os.path.join(config_dir, campaign_file), 'r', encoding='utf-8') as f:
                    campaign_text = f.read()
                output(f"Loaded campaign: The Goblin's Ransom")
            except FileNotFoundError:
                output(f"Error: Could not find {campaign_file}. Using random adventure.")
                campaign_text = ""
    
    # Player Setup
    players = []
    if not is_loading:
        # NEW GAME - Prompt for players
        output("\n" + "="*50)
        output("Player Setup")
        while True:
            player_name = get_user_input("Enter player name (or 'done' to finish): ")
            if player_name.lower() == 'done':
                if len(players) == 0:
                    output("You need at least one player!")
                    continue
                break
            
            player_type = get_user_input(f"Is {player_name} human or AI? (h/a): ").lower()
            if player_type == 'h':
                players.append({'name': player_name, 'input': ConsoleInput() if not USE_GUI else GUIInput(gui)})
            elif player_type == 'a':
                ai_prompt = load_prompt(config_dir, "prompt_ai_player", lang_code)
                players.append({'name': player_name, 'input': AIInput(API_KEY, ai_prompt, model_name=MODEL_NAME)})
            else:
                output("Invalid choice. Please enter 'h' or 'a'.")
    else:
        # LOADING EXISTING GAME - Extract player info from gamestate
        current_state = read_gamestate(campaign_dir)
        
        # Parse player names from gamestate
        import re
        player_matches = re.findall(r'- Name:\s*(.+)', current_state)
        
        for player_name in player_matches:
            player_name = player_name.strip()
            # For loaded games, assume human players
            players.append({'name': player_name, 'input': ConsoleInput() if not USE_GUI else GUIInput(gui)})
        
        if not players:
            output("Error: Could not find players in saved game!")
            sys.exit(1)
        
        output(f"Loaded {len(players)} player(s): {', '.join([p['name'] for p in players])}")

    # Initialize narrative history
    from file_manager import read_history
    from collections import deque
    
    history = read_history(campaign_dir)
    
    # Track last 5 narrative exchanges for context
    CONTEXT_HISTORY_SIZE = 5
    narrative_history = deque(maxlen=CONTEXT_HISTORY_SIZE)
    
    if not is_loading:
        # NEW GAME - Generate prologue
        output("\nDM is preparing the introduction...")
        current_state = read_gamestate(campaign_dir)
        
        # Inject players into the state
        player_list_str = "\n".join([f"- Name: {p['name']}" for p in players])
        current_state = current_state.replace("(None yet)", player_list_str)
        
        # Create intro action
        player_desc = ", ".join([f"{p['name']}" for p in players])
        
        if campaign_text:
            intro_action = (
                f"The players ({player_desc}) are starting a specific campaign.\n"
                f"[CAMPAIGN INFO]\n{campaign_text}\n\n"
                "Please generate a Race and Class for each player based on their name and vibe if not already defined, "
                "and describe the starting scene based on the Campaign Info."
            )
        else:
            intro_action = (
                f"The adventure begins. The players ({player_desc}) have gathered. "
                "Please generate a Race and Class for each player based on their name and vibe, "
                "and describe the starting scene."
            )
        
        # Streaming callback for GUI
        def stream_callback(text):
            if USE_GUI and gui:
                gui.append_streaming_text(text)
        
        # Start DM response in GUI
        if USE_GUI and gui:
            gui.start_dm_response()
        
        mode, narrative, new_state = dm.process_turn(
            current_state, 
            intro_action,
            stream_callback=stream_callback if USE_GUI else None
        )
        narrative_history.append({"action": intro_action, "narrative": narrative})
        
        if not USE_GUI:
            output("\n" + "*"*20 + " PROLOGUE " + "*"*20)
            output(narrative, is_dm=True)
        else:
            gui.append_narrative("", tag="system")
        
        save_gamestate(campaign_dir, new_state)
        
        # Update GUI game state panel with initial state
        if USE_GUI and gui:
            gui.update_gamestate(new_state)
        
        # Generate image for prologue
        if ENABLE_IMAGES and image_gen and USE_GUI:
            location = new_state.split('LOCATION:')[1].split('\n')[0].strip() if 'LOCATION:' in new_state else "Unknown"
            image_gen.generate_scene_image(narrative, location, campaign_dir, callback=lambda path: gui.display_image(path))
        
        append_history(campaign_dir, f"[Prologue]\nDM: {narrative}\n")
    else:
        # LOAD EXISTING GAME
        output("\nResuming campaign...")
        lines = history.splitlines()
        narrative_lines = []
        capture = False
        
        for line in reversed(lines):
            if line.startswith("DM:"):
                capture = True
                narrative_lines.insert(0, line[4:].strip())
            elif capture:
                if line.startswith("[") or line.startswith("Action:"):
                    break
                narrative_lines.insert(0, line)
        
        if narrative_lines:
            last_narrative = "\n".join(narrative_lines).strip()
            output("\n" + "*"*20 + " PREVIOUSLY " + "*"*20)
            output(last_narrative, is_dm=True)
        
        # Rebuild narrative history from history file
        exchanges = []
        current_exchange = {"action": None, "narrative": None}
        
        for line in lines:
            if line.startswith("Action:"):
                if current_exchange["action"] or current_exchange["narrative"]:
                    exchanges.append(current_exchange)
                current_exchange = {"action": line[8:].strip(), "narrative": None}
            elif line.startswith("DM:"):
                narrative_text = line[4:].strip()
                idx = lines.index(line)
                while idx + 1 < len(lines) and not lines[idx + 1].startswith(("Action:", "[", "DM:")):
                    idx += 1
                    narrative_text += "\n" + lines[idx]
                current_exchange["narrative"] = narrative_text
        
        if current_exchange["action"] or current_exchange["narrative"]:
            exchanges.append(current_exchange)
        
        for exchange in exchanges[-CONTEXT_HISTORY_SIZE:]:
            if exchange["action"] and exchange["narrative"]:
                narrative_history.append(exchange)
        
        # Update GUI with current state
        if USE_GUI and gui:
            current_state = read_gamestate(campaign_dir)
            gui.update_gamestate(current_state)

    # Game Loop
    mode = "NARRATIVE"
    while True:
        current_state = read_gamestate(campaign_dir)
        
        if mode == "COMBAT":
            output("\n[COMBAT MODE] - Individual Turns")
            for player in players:
                output(f"\n--- {player['name']}'s Turn ---")
                action = player['input'].get_input(player['name'], current_state)
                
                if action.lower() == 'quit':
                    if not USE_GUI:
                        output("Quitting game.")
                    sys.exit(0)
                    
                if not USE_GUI:
                    output("DM is processing...")
                
                # Streaming callback
                def stream_callback(text):
                    if USE_GUI and gui:
                        gui.append_streaming_text(text)
                
                if USE_GUI and gui:
                    gui.start_dm_response()
                
                mode, narrative, new_state = dm.process_turn(
                    current_state, 
                    f"{player['name']}: {action}", 
                    narrative_history=list(narrative_history),
                    stream_callback=stream_callback if USE_GUI else None
                )
                narrative_history.append({"action": f"{player['name']}: {action}", "narrative": narrative})
                
                if not USE_GUI:
                    output("\n" + "*"*20 + " NARRATIVE " + "*"*20)
                    output(narrative, is_dm=True)
                else:
                    gui.append_narrative("", tag="system")
                
                save_gamestate(campaign_dir, new_state)
                current_state = new_state
                
                # Update GUI game state panel
                if USE_GUI and gui:
                    gui.update_gamestate(new_state)
                
                # Generate image for every turn
                if ENABLE_IMAGES and image_gen and USE_GUI:
                    location = new_state.split('LOCATION:')[1].split('\n')[0].strip() if 'LOCATION:' in new_state else "Unknown"
                    image_gen.generate_scene_image(narrative, location, campaign_dir, callback=lambda path: gui.display_image(path))
                
                history_entry = f"[Turn - {player['name']}]\nAction: {action}\nDM: {narrative}\n"
                append_history(campaign_dir, history_entry)
                
                if mode != "COMBAT":
                    output("\n[Combat Ended]")
                    break
        else:
            output("\n[NARRATIVE MODE] - Collective Action")
            action = get_user_input("Group Action: ")
            
            if action.lower() in ['quit', 'exit']:
                if not USE_GUI:
                    output("Saving and exiting...")
                break
            
            if not USE_GUI:
                output("DM is thinking...")
            
            # Streaming callback
            def stream_callback(text):
                if USE_GUI and gui:
                    gui.append_streaming_text(text)
            
            if USE_GUI and gui:
                gui.start_dm_response()
            
            mode, narrative, new_state = dm.process_turn(
                current_state, 
                f"Group Action: {action}", 
                narrative_history=list(narrative_history),
                stream_callback=stream_callback if USE_GUI else None
            )
            narrative_history.append({"action": f"Group Action: {action}", "narrative": narrative})
            
            if not USE_GUI:
                output("\n" + "*"*20 + " DM " + "*"*20)
                output(narrative, is_dm=True)
            else:
                gui.append_narrative("", tag="system")
            
            save_gamestate(campaign_dir, new_state)
            
            # Update GUI game state panel
            if USE_GUI and gui:
                gui.update_gamestate(new_state)
            
            # Generate image for every turn
            if ENABLE_IMAGES and image_gen and USE_GUI:
                location = new_state.split('LOCATION:')[1].split('\n')[0].strip() if 'LOCATION:' in new_state else "Unknown"
                image_gen.generate_scene_image(narrative, location, campaign_dir, callback=lambda path: gui.display_image(path))
            
            append_history(campaign_dir, f"Action: {action}\nDM: {narrative}\n")

def main():
    global gui
    
    if USE_GUI:
        # Create GUI and run game in thread
        root = tk.Tk()
        gui = DungeonGUI(root)
        
        # Start game logic in separate thread
        game_thread = threading.Thread(target=run_game, daemon=True)
        game_thread.start()
        
        # Run GUI main loop
        root.mainloop()
    else:
        # Run in console mode
        run_game()

if __name__ == "__main__":
    main()
