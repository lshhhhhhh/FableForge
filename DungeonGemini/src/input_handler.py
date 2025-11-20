from abc import ABC, abstractmethod
from gemini_client import GeminiPlayer

class InputProvider(ABC):
    @abstractmethod
    def get_input(self, player_name, game_state=None):
        pass

class ConsoleInput(InputProvider):
    def get_input(self, player_name, game_state=None):
        return input(f"{player_name}: ")

class AIInput(InputProvider):
    def __init__(self, api_key, system_prompt, model_name='gemini-1.5-flash'):
        self.player_agent = GeminiPlayer(api_key, system_prompt, model_name)

    def get_input(self, player_name, game_state=None):
        print(f"{player_name} (AI) is thinking...")
        action = self.player_agent.get_action(game_state)
        print(f"{player_name}: {action}")
        return action
