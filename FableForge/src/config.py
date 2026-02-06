import os
from dotenv import load_dotenv

class GameConfig:
    """
    Central configuration for FableForge.
    Handles environment variables and file paths.
    """
    def __init__(self):
        # Load environment variables
        self.project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.config_path = os.path.join(self.project_root, 'config', '.env')
        load_dotenv(self.config_path)

        # API Settings
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        self.thinking_level = os.getenv("THINKING_LEVEL")
        
        # Game Settings
        self.use_gui = os.getenv("USE_GUI", "false").lower() == "true"
        self.language = os.getenv("LANGUAGE", "EN").upper()
        
        # Image Generation Settings
        self.enable_images = os.getenv("ENABLE_IMAGES", "false").lower() == "true"
        self.image_model = os.getenv("IMAGE_MODEL", "imagen-4.0-generate-001")
        self.image_style = os.getenv("IMAGE_STYLE", "Fantasy art, detailed, atmospheric, cinematic lighting, high quality, detailed, atmospheric, 8k")

        # Paths
        self.saves_dir = os.path.join(self.project_root, "saves")
        self.config_dir = os.path.join(self.project_root, "config")
        self.prompts_dir = os.path.join(self.config_dir, "prompts")
        self.campaigns_dir = os.path.join(self.config_dir, "campaigns")
        
        # Ensure directories exist
        os.makedirs(self.saves_dir, exist_ok=True)

    def get_prompt_path(self, prompt_name):
        """Get the correct prompt file path based on language."""
        filename = f"{prompt_name}_zh.txt" if self.language == "ZH" else f"{prompt_name}.txt"
        return os.path.join(self.prompts_dir, filename)

    def get_campaign_path(self, campaign_name):
        """Get the correct campaign file path based on language."""
        filename = f"{campaign_name}_zh.txt" if self.language == "ZH" else f"{campaign_name}.txt"
        return os.path.join(self.campaigns_dir, filename)
