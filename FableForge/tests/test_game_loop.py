import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from gemini_client import GeminiDM

class TestGameLoop(unittest.TestCase):
    def setUp(self):
        self.dm = GeminiDM("fake_key", "fake_prompt")
        self.dm.client = MagicMock()

    def test_parse_response_narrative(self):
        response_text = """
        <mode>NARRATIVE</mode>
        <narrative>The party gathers.</narrative>
        <gamestate>State 1</gamestate>
        """
        mode, narrative, gamestate = self.dm._parse_response(response_text)
        self.assertEqual(mode, "NARRATIVE")
        self.assertEqual(narrative, "The party gathers.")
        self.assertEqual(gamestate, "State 1")

    def test_parse_response_combat(self):
        response_text = """
        <mode>COMBAT</mode>
        <narrative>The goblin attacks!</narrative>
        <gamestate>State 2</gamestate>
        """
        mode, narrative, gamestate = self.dm._parse_response(response_text)
        self.assertEqual(mode, "COMBAT")
        self.assertEqual(narrative, "The goblin attacks!")
        self.assertEqual(gamestate, "State 2")

    def test_parse_response_missing_mode(self):
        # Should default to NARRATIVE
        response_text = """
        <narrative>Peaceful times.</narrative>
        <gamestate>State 3</gamestate>
        """
        mode, narrative, gamestate = self.dm._parse_response(response_text)
        self.assertEqual(mode, "NARRATIVE")
        self.assertEqual(narrative, "Peaceful times.")

if __name__ == '__main__':
    unittest.main()
