"""
DungeonGemini - Text-based D&D Game with AI Dungeon Master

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
IMAGE_STYLE = os.getenv("IMAGE_STYLE", "Fantasy art, detailed, atmospheric, cinematic lighting, high quality digital painting")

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
    output("Welcome to DungeonGemini!")
    
    # List existing campaigns
    saves_dir = os.path.join(os.path.dirname(__file__), "../saves")
    if os.path.exists(saves_dir):
        campaigns = [d for d in os.listdir(saves_dir) if os.path.isdir(os.path.join(saves_dir, d))]
        if campaigns:
            output("\nExisting campaigns:")
            for i, campaign in enumerate(campaigns, 1):
                output(f"  {i}. {campaign}")
    
    campaign_name = get_user_input("\nEnter campaign name (default: campaign_session_1): ") or "campaign_session_1"
    campaign_dir = os.path.join(os.path.dirname(__file__), f"../saves/{campaign_name}")
    os.makedirs(campaign_dir, exist_ok=True)
    
    # Initialize gamestate if it doesn't exist
    if not read_gamestate(campaign_dir):
        initial_state = "TIME: Start of Adventure\nLOCATION: A mysterious tavern.\n\n[ACTIVE PLAYERS]\n(None yet)\n\n[WORLD STATE]\nThe adventure begins."
        save_gamestate(campaign_dir, initial_state)
        output("Created new campaign.")
    else:
        output("Loaded existing campaign.")
        
    return campaign_dir

def run_game():
    """Main game logic (runs in thread if GUI mode)"""
    global gui, image_gen
    
    campaign_dir = setup_game()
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
        return

    # Initial Narration for new games
    from file_manager import read_history
    from collections import deque
    
    history = read_history(campaign_dir)
    
    # Track last 5 narrative exchanges for context
    CONTEXT_HISTORY_SIZE = 5
    narrative_history = deque(maxlen=CONTEXT_HISTORY_SIZE)
    
    if not history:
        output("\nDM is preparing the introduction...")
        current_state = read_gamestate(campaign_dir)
        
        # Inject players into the state
        player_list_str = "\n".join([f"- {p['name']}" for p in players])
        current_state = current_state.replace("(None yet)", player_list_str)
        
        # Campaign Selection
        output("\nSelect a Campaign:")
        output("1. Random Adventure (Default)")
        output("2. The Goblin's Ransom (Prepared)")
        choice = get_user_input("Enter choice (1/2): ").strip()
        
        campaign_text = ""
        if choice == "2":
            campaign_file = "campaigns/campaign_goblin_zh.txt" if lang_code == "ZH" else "campaigns/campaign_goblin.txt"
            try:
                with open(os.path.join(config_dir, campaign_file), 'r', encoding='utf-8') as f:
                    campaign_text = f.read()
                output(f"Loaded campaign: {campaign_file}")
            except FileNotFoundError:
                output(f"Error: Could not find {campaign_file}. Falling back to random.")
        
        # Create intro action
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
                
                # Generate image if major event
                if ENABLE_IMAGES and image_gen and USE_GUI:
                    location = new_state.split('LOCATION:')[1].split('\n')[0].strip() if 'LOCATION:' in new_state else "Unknown"
                    if image_gen.should_generate_image(narrative, mode, location):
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
            
            # Generate image if major event
            if ENABLE_IMAGES and image_gen and USE_GUI:
                location = new_state.split('LOCATION:')[1].split('\n')[0].strip() if 'LOCATION:' in new_state else "Unknown"
                if image_gen.should_generate_image(narrative, mode, location):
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
