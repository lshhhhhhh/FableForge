import tkinter as tk
from gui import DungeonGUI

class GUIInput:
    """Input provider that uses the GUI"""
    def __init__(self, gui):
        self.gui = gui
    
    def get_input(self, player_name, game_state):
        """Get input from GUI"""
        prompt = f"{player_name}'s action:"
        return self.gui.get_input(prompt)
