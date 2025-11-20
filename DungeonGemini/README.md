# FableForge

[English](README.md) | [中文](README_zh.md)

**FableForge** is an AI-powered text-based D&D engine that uses Google's Gemini models to act as an infinite Dungeon Master. It features a GUI with real-time narrative streaming, automatic AI image generation for scenes, and dynamic game state tracking.

![FableForge GUI](GUI.png)

## Features

*   **AI Dungeon Master**: Powered by Google's Gemini 1.5 Pro, offering infinite storytelling, NPC interactions, and combat scenarios.
*   **Visuals**: Automatic AI image generation (using Gemini Imagen 3) creates atmospheric background illustrations for every scene.
*   **GUI Interface**: A clean, dark-themed graphical interface built with Tkinter.
    *   **Story Window**: Displays the narrative with streaming text over atmospheric backgrounds.
    *   **Game State Panels**: Real-time tracking of Location, Players, Inventory, and World State.
*   **Dynamic World**: The AI tracks time, locations, and NPCs, maintaining a consistent world state.
*   **Save/Load System**: Full campaign saving and loading functionality.

## Prerequisites

*   Python 3.8+
*   A Google Cloud Project with the Gemini API enabled.
*   An API Key for Google Gemini.

## Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/yourusername/FableForge.git
    cd FableForge
    ```

2.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

3.  **Configure Environment**:
    *   Open `config/.env` (or create one based on it).
    *   Add your Google API Key:
        ```env
        GOOGLE_API_KEY=your_api_key_here
        ```
    *   (Optional) Adjust other settings like `IMAGE_MODEL` or `IMAGE_STYLE`.

## Usage

Run the main script to start the game:

```bash
python src/main.py
```

### Gameplay

*   **New Game**: Choose a campaign setting (e.g., "Goblin Ambush") and create your character.
*   **Load Game**: Resume a previous adventure.
*   **Interaction**: Type your actions in the input box. You can do anything you want - fight, talk, explore, or use magic. The AI DM will respond accordingly.
*   **Images**: The game will automatically generate illustrations for new locations and combat encounters. You can toggle the image visibility with the "Hide/Show Image" button.

## Structure

*   `src/`: Source code for the game engine, GUI, and AI clients.
*   `config/`: Configuration files, prompts, and campaign definitions.
*   `saves/`: Saved game data and generated images.
*   `tests/`: Unit tests.

## License

[MIT License](LICENSE)
