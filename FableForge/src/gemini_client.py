from google import genai
from google.genai import types
import re
import os
from typing import Optional, Tuple, List, Dict, Any, Callable

class GeminiDM:
    """
    Handles interaction with the Gemini API for the Dungeon Master role.
    """
    def __init__(self, api_key: str, system_prompt: str, model_name: str = 'gemini-1.5-flash', thinking_level: Optional[int] = None):
        self.client = genai.Client(api_key=api_key, http_options={'api_version': 'v1alpha'})
        self.model_name = model_name
        self.system_prompt = system_prompt
        self.thinking_level = thinking_level

    def process_turn(self, current_state: str, action: str, narrative_history: Optional[List[Dict[str, str]]] = None, stream_callback: Optional[Callable[[str], None]] = None) -> Tuple[str, str, str]:
        """
        Sends the current state and player action to Gemini and parses the response.

        Args:
            current_state: The current text representation of the game state.
            action: The action taken by the player(s).
            narrative_history: List of dicts with 'action' and 'narrative' keys (last N turns).
            stream_callback: Optional function to call with streaming text chunks (ONLY narrative, no XML).

        Returns:
            Tuple containing (mode, narrative, gamestate).
        """
        prompt = self.system_prompt + "\n\n"
        
        # Build context from narrative history
        if narrative_history and len(narrative_history) > 0:
            prompt += "[RECENT HISTORY]\n"
            prompt += "The following are the last few exchanges to provide context:\n\n"
            for i, exchange in enumerate(narrative_history, 1):
                if exchange.get("action") and exchange.get("narrative"):
                    prompt += f"Turn {i}:\n"
                    prompt += f"Action: {exchange['action']}\n"
                    prompt += f"Result: {exchange['narrative']}\n\n"
            prompt += "---\n\n"
            
        prompt += f"[CURRENT STATE]\n{current_state}\n\n[ACTION]\n{action}"
        
        config = {
            'safety_settings': [
                {'category': 'HARM_CATEGORY_HATE_SPEECH', 'threshold': 'BLOCK_NONE'},
                {'category': 'HARM_CATEGORY_DANGEROUS_CONTENT', 'threshold': 'BLOCK_NONE'},
                {'category': 'HARM_CATEGORY_SEXUALLY_EXPLICIT', 'threshold': 'BLOCK_NONE'},
                {'category': 'HARM_CATEGORY_HARASSMENT', 'threshold': 'BLOCK_NONE'},
            ]
        }
        if self.thinking_level:
            config['thinking_config'] = {'include_thoughts': True} 
        
        from file_manager import log_debug
        
        try:
            log_debug(f"REQUEST (DM):\nModel: {self.model_name}\nPrompt:\n{prompt}")
            
            # Use streaming if callback provided
            if stream_callback:
                full_text = ""
                buffer = ""
                in_narrative = False
                
                response_stream = self.client.models.generate_content_stream(
                    model=self.model_name,
                    contents=prompt,
                    config=config if config else None
                )
                
                # Stream in real-time, filtering XML tags
                for chunk in response_stream:
                    if chunk.text:
                        full_text += chunk.text
                        buffer += chunk.text
                        
                        # Process buffer to extract narrative content
                        while True:
                            if not in_narrative:
                                # Look for opening narrative tag
                                start_idx = buffer.find("<narrative>")
                                if start_idx != -1:
                                    # Found opening tag, enter narrative mode
                                    in_narrative = True
                                    buffer = buffer[start_idx + len("<narrative>"):]
                                else:
                                    # No opening tag yet, keep last 20 chars in case tag is split
                                    if len(buffer) > 20:
                                        buffer = buffer[-20:]
                                    break
                            else:
                                # We're in narrative mode, look for closing tag
                                end_idx = buffer.find("</narrative>")
                                if end_idx != -1:
                                    # Found closing tag, stream content before it
                                    if end_idx > 0:
                                        stream_callback(buffer[:end_idx])
                                    in_narrative = False
                                    buffer = buffer[end_idx + len("</narrative>"):]
                                else:
                                    # No closing tag yet, stream all but last 20 chars
                                    if len(buffer) > 20:
                                        stream_callback(buffer[:-20])
                                        buffer = buffer[-20:]
                                    break
                
                # Stream any remaining narrative content
                if in_narrative and buffer:
                    stream_callback(buffer)
                
                log_debug(f"RESPONSE (DM):\n{full_text}")
                return self._parse_response(full_text)
            else:
                # Non-streaming mode
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=config if config else None
                )
                log_debug(f"RESPONSE (DM):\n{response.text}")
                return self._parse_response(response.text)
        except Exception as e:
            log_debug(f"ERROR (DM):\n{e}")
            return "ERROR", f"Error: {e}", current_state

    def _parse_response(self, response_text: str) -> Tuple[str, str, str]:
        """
        Parses the DM's response to extract mode, narrative, and updated game state.
        """
        # Extract mode
        mode_match = re.search(r'<mode>(.*?)</mode>', response_text, re.DOTALL | re.IGNORECASE)
        mode = mode_match.group(1).strip().upper() if mode_match else "NARRATIVE"
        
        # Extract narrative (content between <narrative> tags)
        narrative_match = re.search(r'<narrative>(.*?)</narrative>', response_text, re.DOTALL | re.IGNORECASE)
        narrative = narrative_match.group(1).strip() if narrative_match else "No narrative provided."
        
        # Extract gamestate (content between <gamestate> tags)
        gamestate_match = re.search(r'<gamestate>(.*?)</gamestate>', response_text, re.DOTALL | re.IGNORECASE)
        gamestate = gamestate_match.group(1).strip() if gamestate_match else "No gamestate update."
        
        return mode, narrative, gamestate

class GeminiPlayer:
    def __init__(self, api_key, system_prompt, model_name='gemini-1.5-flash'):
        self.client = genai.Client(api_key=api_key, http_options={'api_version': 'v1alpha'})
        self.model_name = model_name
        self.system_prompt = system_prompt

    def get_action(self, game_state):
        """
        Generates an action for an AI player.
        """
        full_prompt = f"{self.system_prompt}\n\n[CURRENT GAME STATE]\n{game_state}"
        from file_manager import log_debug
        try:
            log_debug(f"REQUEST (AI Player):\nModel: {self.model_name}\nPrompt:\n{full_prompt}")
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=full_prompt
            )
            log_debug(f"RESPONSE (AI Player):\n{response.text}")
            return response.text.strip()
        except Exception as e:
            log_debug(f"ERROR (AI Player):\n{e}")
            return f"Error generating action: {e}"
