from google import genai
import hashlib
import os
import threading
from pathlib import Path

class ImageGenerator:
    def __init__(self, api_key, model_name='imagen-3.0-generate-002', style_prompt=None):
        """Initialize the image generator with Gemini Imagen API"""
        self.client = genai.Client(api_key=api_key, http_options={'api_version': 'v1alpha'})
        self.model_name = model_name
        self.style_prompt = style_prompt or "Fantasy art, detailed, atmospheric, cinematic lighting, high quality digital painting"
        self.last_location = None
        self.last_mode = None
    
    def should_generate_image(self, narrative, mode, location):
        """
        Determine if an image should be generated based on story events.
        
        Triggers:
        - New location (location changed)
        - Combat starts (mode changed to COMBAT)
        - Prologue/intro narrative
        """
        # Check for location change
        location_changed = location != self.last_location and location is not None
        
        # Check for combat start
        combat_started = mode == "COMBAT" and self.last_mode != "COMBAT"
        
        # Update tracking
        self.last_location = location
        self.last_mode = mode
        
        # Generate if location changed or combat started
        return location_changed or combat_started
    
    def generate_scene_image(self, narrative, location, campaign_dir, callback=None):
        """
        Generate an image for the current scene asynchronously.
        
        Args:
            narrative: The DM's narrative text
            location: Current location from gamestate
            campaign_dir: Campaign directory to save images
            callback: Function to call when image is ready (receives image_path)
        """
        def _generate():
            try:
                # Create images directory if it doesn't exist
                images_dir = os.path.join(campaign_dir, "images")
                os.makedirs(images_dir, exist_ok=True)
                
                # Create a hash of the scene for caching
                scene_hash = hashlib.md5(f"{location}_{narrative[:200]}".encode()).hexdigest()
                image_path = os.path.join(images_dir, f"{scene_hash}.png")
                
                # Check if image already exists (cached)
                if os.path.exists(image_path):
                    if callback:
                        callback(image_path)
                    return
                
                # Generate image prompt from narrative
                prompt = self._create_image_prompt(narrative, location)
                
                # Generate image using Gemini Imagen
                response = self.client.models.generate_images(
                    model=self.model_name,
                    prompt=prompt,
                    config={
                        'number_of_images': 1,
                        'aspect_ratio': '16:9',
                        'person_generation': 'allow_adult'
                    }
                )
                
                # Save the generated image
                if response.generated_images:
                    image_data = response.generated_images[0].image.image_bytes
                    with open(image_path, 'wb') as f:
                        f.write(image_data)
                    
                    # Call callback with image path
                    if callback:
                        callback(image_path)
                        
            except Exception as e:
                print(f"Error generating image: {e}")
                # Don't fail the game if image generation fails
                pass
        
        # Run in background thread
        thread = threading.Thread(target=_generate, daemon=True)
        thread.start()
    
    def _create_image_prompt(self, narrative, location):
        """
        Create an optimized image generation prompt from the narrative.
        
        Extracts key visual elements and creates a concise, descriptive prompt.
        """
        # Extract first paragraph or first 300 chars of narrative
        first_part = narrative.split('\n\n')[0] if '\n\n' in narrative else narrative[:300]
        
        # Create prompt emphasizing visual elements with configured style
        prompt = f"""Fantasy D&D scene: {location}. 

{first_part}

Style: {self.style_prompt}
Mood: Immersive and dramatic."""
        
        return prompt
