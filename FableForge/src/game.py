import os
import sys
import threading
from collections import deque

from config import GameConfig
from interfaces import UserInterface, GraphicalUI
from gemini_client import GeminiDM, GeminiPlayer
from file_manager import load_prompt, save_gamestate, append_history, read_gamestate, read_history
from input_handler import ConsoleInput, AIInput
from gui_input import GUIInput

class GameEngine:
    """
    Core game engine for FableForge.
    Manages game state, user interaction, and AI integration.
    """
    def __init__(self, config: GameConfig, ui: UserInterface):
        self.config = config
        self.ui = ui
        self.dm = None
        self.image_gen = None
        self.campaign_dir = None
        self.players = []
        self.narrative_history = deque(maxlen=5)
        self.is_loading = False

    def setup(self):
        """Initialize game components and settings."""
        self.ui.output("Welcome to FableForge!")
        
        # Initialize DM
        self._init_dm()
        
        # Initialize Image Generator if enabled
        if self.config.enable_images and self.config.use_gui:
            from image_generator import ImageGenerator
            self.image_gen = ImageGenerator(
                self.config.api_key, 
                model_name=self.config.image_model, 
                style_prompt=self.config.image_style
            )

        # Setup Campaign
        self.campaign_dir, self.is_loading = self._setup_campaign()
        
        # Setup Players
        self._setup_players()
        
        # Initialize History
        self._init_history()

    def _init_dm(self):
        """Initialize the Dungeon Master AI."""
        dm_prompt_name = "prompt_dm"
        ai_player_prompt_name = "prompt_ai_player"
        
        # Load prompts using config helper
        dm_prompt = load_prompt(self.config.get_prompt_path(dm_prompt_name), "") # Path is full path now
        # Note: load_prompt in file_manager expects (name, config_dir) OR just path if we change it.
        # Let's check file_manager.py. It does: os.path.join(config_dir, f"{name}.txt")
        # We should probably just pass the name and config dir to load_prompt, 
        # OR read the file directly here since config gives us the full path.
        # Let's use read_file from file_manager for flexibility.
        from file_manager import read_file
        dm_prompt = read_file(self.config.get_prompt_path(dm_prompt_name))
        
        # Add language instruction
        if self.config.language != "EN":
            lang_instruction = f"\n\nIMPORTANT: You must respond in {self.config.language}."
            dm_prompt += lang_instruction

        self.dm = GeminiDM(
            self.config.api_key, 
            dm_prompt, 
            model_name=self.config.model_name, 
            thinking_level=self.config.thinking_level
        )

    def _setup_campaign(self):
        """Handle campaign selection/creation."""
        existing_campaigns = []
        if os.path.exists(self.config.saves_dir):
            existing_campaigns = [d for d in os.listdir(self.config.saves_dir) 
                                if os.path.isdir(os.path.join(self.config.saves_dir, d))]
        
        self.ui.output("\n" + "="*50)
        self.ui.output("1. Start New Game")
        if existing_campaigns:
            self.ui.output("2. Load Saved Game")
            choice = self.ui.get_input("\nEnter choice (1/2): ").strip()
        else:
            self.ui.output("(No saved games found)")
            choice = "1"
            
        if choice == "2" and existing_campaigns:
            return self._load_existing_campaign(existing_campaigns)
        else:
            return self._create_new_campaign()

    def _load_existing_campaign(self, existing_campaigns):
        self.ui.output("\nSaved Games:")
        for i, campaign in enumerate(existing_campaigns, 1):
            self.ui.output(f"  {i}. {campaign}")
        
        selection = self.ui.get_input(f"\nSelect game (1-{len(existing_campaigns)}): ").strip()
        try:
            idx = int(selection) - 1
            if 0 <= idx < len(existing_campaigns):
                campaign_name = existing_campaigns[idx]
                campaign_dir = os.path.join(self.config.saves_dir, campaign_name)
                self.ui.output(f"Loading: {campaign_name}")
                return campaign_dir, True
        except ValueError:
            pass
            
        self.ui.output("Invalid selection. Starting new game instead.")
        return self._create_new_campaign()

    def _create_new_campaign(self):
        self.ui.output("\n" + "="*50)
        self.ui.output("Starting New Game")
        
        campaign_name = self.ui.get_input("\nEnter campaign name (default: campaign_session_1): ").strip() or "campaign_session_1"
        campaign_dir = os.path.join(self.config.saves_dir, campaign_name)
        
        if os.path.exists(campaign_dir):
            overwrite = self.ui.get_input(f"Campaign '{campaign_name}' already exists. Overwrite? (y/n): ").lower()
            if overwrite != 'y':
                self.ui.output("Cancelled. Exiting.")
                sys.exit(0)
        
        os.makedirs(campaign_dir, exist_ok=True)
        
        initial_state = "TIME: Start of Adventure\nLOCATION: A mysterious tavern.\n\n[ACTIVE PLAYERS]\n(None yet)\n\n[WORLD STATE]\nThe adventure begins."
        save_gamestate(campaign_dir, initial_state)
        self.ui.output(f"Created new campaign: {campaign_name}")
        
        return campaign_dir, False

    def _setup_players(self):
        """Setup players for new or loaded game."""
        if not self.is_loading:
            self._setup_new_players()
        else:
            self._load_players()

    def _setup_new_players(self):
        self.ui.output("\n" + "="*50)
        self.ui.output("Player Setup")
        while True:
            player_name = self.ui.get_input("Enter player name (or 'done' to finish): ")
            if player_name.lower() == 'done':
                if len(self.players) == 0:
                    self.ui.output("You need at least one player!")
                    continue
                break
            
            player_type = self.ui.get_input(f"Is {player_name} human or AI? (h/a): ").lower()
            if player_type == 'h':
                input_handler = ConsoleInput() if not self.config.use_gui else GUIInput(self.ui.gui)
                self.players.append({'name': player_name, 'input': input_handler})
            elif player_type == 'a':
                # Load AI prompt
                from file_manager import read_file
                ai_prompt = read_file(self.config.get_prompt_path("prompt_ai_player"))
                if self.config.language != "EN":
                    ai_prompt += f"\n\nIMPORTANT: You must respond in {self.config.language}."
                
                self.players.append({
                    'name': player_name, 
                    'input': AIInput(self.config.api_key, ai_prompt, model_name=self.config.model_name)
                })
            else:
                self.ui.output("Invalid choice. Please enter 'h' or 'a'.")

    def _load_players(self):
        current_state = read_gamestate(self.campaign_dir)
        import re
        player_matches = re.findall(r'- Name:\s*(.+)', current_state)
        
        for player_name in player_matches:
            player_name = player_name.strip()
            # For loaded games, assume human players for now (simplification)
            # Ideally we'd store player type in metadata
            input_handler = ConsoleInput() if not self.config.use_gui else GUIInput(self.ui.gui)
            self.players.append({'name': player_name, 'input': input_handler})
        
        if not self.players:
            self.ui.output("Error: Could not find players in saved game!")
            sys.exit(1)
        
        self.ui.output(f"Loaded {len(self.players)} player(s): {', '.join([p['name'] for p in self.players])}")

    def _init_history(self):
        """Initialize or load narrative history."""
        if not self.is_loading:
            self._generate_prologue()
        else:
            self._load_history()

    def _generate_prologue(self):
        self.ui.output("\nDM is preparing the introduction...")
        current_state = read_gamestate(self.campaign_dir)
        
        # Inject players
        player_list_str = "\n".join([f"- Name: {p['name']}" for p in self.players])
        current_state = current_state.replace("(None yet)", player_list_str)
        
        player_desc = ", ".join([f"{p['name']}" for p in self.players])
        
        # Check for campaign selection
        campaign_text = ""
        self.ui.output("\n" + "="*50)
        self.ui.output("Select Campaign Type:")
        self.ui.output("1. Random Adventure (Default)")
        self.ui.output("2. The Goblin's Ransom (Prepared)")
        choice = self.ui.get_input("\nEnter choice (1/2): ").strip()
        
        if choice == "2":
            from file_manager import read_file
            campaign_path = self.config.get_campaign_path("campaign_goblin")
            campaign_text = read_file(campaign_path)
            if campaign_text:
                self.ui.output(f"Loaded campaign: The Goblin's Ransom")
            else:
                self.ui.output(f"Error: Could not find campaign file. Using random adventure.")
        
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
            
        self._process_turn(current_state, intro_action, is_prologue=True)

    def _load_history(self):
        self.ui.output("\nResuming campaign...")
        history = read_history(self.campaign_dir)
        if not history:
            return

        # Parse history for context
        lines = history.splitlines()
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
            
        for exchange in exchanges[-5:]:
            if exchange["action"] and exchange["narrative"]:
                self.narrative_history.append(exchange)
        
        # Show last narrative
        if exchanges:
            last = exchanges[-1]
            if last.get("narrative"):
                self.ui.output("\n" + "*"*20 + " PREVIOUSLY " + "*"*20)
                self.ui.output(last["narrative"], is_dm=True)

        # Update GUI state
        if isinstance(self.ui, GraphicalUI):
            current_state = read_gamestate(self.campaign_dir)
            self.ui.update_gamestate(current_state)

    def run(self):
        """Main game loop."""
        self.setup()
        
        mode = "NARRATIVE"
        while True:
            current_state = read_gamestate(self.campaign_dir)
            
            if mode == "COMBAT":
                mode = self._handle_combat_round(current_state)
            else:
                mode = self._handle_narrative_round(current_state)

    def _handle_combat_round(self, current_state):
        self.ui.output("\n[COMBAT MODE] - Individual Turns")
        for player in self.players:
            self.ui.output(f"\n--- {player['name']}'s Turn ---")
            action = player['input'].get_input(player['name'], current_state)
            
            if action.lower() == 'quit':
                sys.exit(0)
            
            mode = self._process_turn(current_state, f"{player['name']}: {action}")
            current_state = read_gamestate(self.campaign_dir) # Reload state
            
            if mode != "COMBAT":
                self.ui.output("\n[Combat Ended]")
                return mode
        return "COMBAT"

    def _handle_narrative_round(self, current_state):
        self.ui.output("\n[NARRATIVE MODE] - Collective Action")
        action = self.ui.get_input("Group Action: ")
        
        if action.lower() in ['quit', 'exit']:
            self.ui.output("Saving and exiting...")
            sys.exit(0)
            
        return self._process_turn(current_state, f"Group Action: {action}")

    def _process_turn(self, current_state, action, is_prologue=False):
        if not isinstance(self.ui, GraphicalUI):
            self.ui.output("DM is processing...")
            
        # Prepare streaming callback
        stream_callback = None
        if isinstance(self.ui, GraphicalUI):
            stream_callback = self.ui.append_streaming_text
            self.ui.start_dm_response()
            
        mode, narrative, new_state = self.dm.process_turn(
            current_state,
            action,
            narrative_history=list(self.narrative_history),
            stream_callback=stream_callback
        )
        
        self.narrative_history.append({"action": action, "narrative": narrative})
        
        # Output if not streamed (Console) or if prologue (special handling)
        if not isinstance(self.ui, GraphicalUI):
            header = " PROLOGUE " if is_prologue else " DM " if not "NARRATIVE" in action else " NARRATIVE "
            self.ui.output("\n" + "*"*20 + header + "*"*20)
            self.ui.output(narrative, is_dm=True)
        elif is_prologue:
             # For GUI prologue, we might want a system tag or just let it stream
             pass

        save_gamestate(self.campaign_dir, new_state)
        
        if isinstance(self.ui, GraphicalUI):
            self.ui.update_gamestate(new_state)
            
            if self.image_gen:
                location = new_state.split('LOCATION:')[1].split('\n')[0].strip() if 'LOCATION:' in new_state else "Unknown"
                self.image_gen.generate_scene_image(narrative, location, self.campaign_dir, callback=self.ui.display_image)

        # Log history
        prefix = "[Prologue]\nDM: " if is_prologue else f"Action: {action}\nDM: "
        append_history(self.campaign_dir, f"{prefix}{narrative}\n")
        
        return mode
