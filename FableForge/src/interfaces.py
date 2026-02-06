from abc import ABC, abstractmethod
import sys
import threading
import tkinter as tk

class UserInterface(ABC):
    """Abstract base class for user interfaces."""
    
    @abstractmethod
    def output(self, text: str, is_dm: bool = False):
        """Display output to the user."""
        pass

    @abstractmethod
    def get_input(self, prompt: str = "") -> str:
        """Get input from the user."""
        pass
    
    @abstractmethod
    def start(self, game_loop_callback):
        """Start the UI and the game loop."""
        pass

class ConsoleUI(UserInterface):
    """Console-based user interface."""
    
    def output(self, text: str, is_dm: bool = False):
        print(text)

    def get_input(self, prompt: str = "") -> str:
        return input(prompt)
        
    def start(self, game_loop_callback):
        # For console, we just run the game loop directly
        game_loop_callback()

class GraphicalUI(UserInterface):
    """GUI-based user interface using Tkinter."""
    
    def __init__(self):
        self.root = tk.Tk()
        from gui import DungeonGUI
        self.gui = DungeonGUI(self.root)
        self.game_thread = None

    def output(self, text: str, is_dm: bool = False):
        self.gui.display_output(text, is_dm=is_dm)

    def get_input(self, prompt: str = "") -> str:
        return self.gui.get_input(prompt)
        
    def start(self, game_loop_callback):
        # Start game logic in separate thread
        self.game_thread = threading.Thread(target=game_loop_callback, daemon=True)
        self.game_thread.start()
        
        # Run GUI main loop
        self.root.mainloop()

    # Proxy methods for specific GUI features
    def append_streaming_text(self, text: str):
        self.gui.append_streaming_text(text)
        
    def start_dm_response(self):
        self.gui.start_dm_response()
        
    def append_narrative(self, text: str, tag: str = "normal"):
        self.gui.append_narrative(text, tag)
        
    def update_gamestate(self, gamestate: str):
        self.gui.update_gamestate(gamestate)
        
    def display_image(self, image_path: str):
        self.gui.display_image(image_path)
