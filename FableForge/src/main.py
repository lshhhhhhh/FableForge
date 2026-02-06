"""
FableForge - Text-based D&D Game with AI Dungeon Master

Usage:
  Set USE_GUI=true in config/.env to enable GUI mode
  Set USE_GUI=false for console mode (default)
"""

from config import GameConfig
from interfaces import ConsoleUI, GraphicalUI
from game import GameEngine

def main():
    # 1. Load Configuration
    config = GameConfig()
    
    # 2. Initialize User Interface
    if config.use_gui:
        ui = GraphicalUI()
    else:
        ui = ConsoleUI()
        
    # 3. Initialize Game Engine
    game = GameEngine(config, ui)
    
    # 4. Start Game
    # The UI handles the loop execution (main thread vs separate thread)
    ui.start(game.run)

if __name__ == "__main__":
    main()
