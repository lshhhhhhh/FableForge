import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import queue

class DungeonGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("DungeonGemini")
        self.root.geometry("1400x900")  # Larger window for image background
        
        # Queue for thread-safe communication
        self.output_queue = queue.Queue()
        self.input_queue = queue.Queue()
        
        # Image state
        self.current_image = None
        self.image_visible = True
        self.background_label = None
        
        # Configure colors
        bg_color = "#1e1e1e"
        text_color = "#d4d4d4"
        input_bg = "#2d2d2d"
        button_color = "#0e639c"
        panel_bg = "#252526"
        
        self.root.configure(bg=bg_color)
        
        # Title Label
        title_label = tk.Label(
            root, 
            text="🎲 DungeonGemini",
            font=("Arial", 20, "bold"),
            bg=bg_color,
            fg="#4ec9b0"
        )
        title_label.pack(pady=10)
        
        # Main container with left (narrative) and right (game state) panels
        main_container = tk.Frame(root, bg=bg_color)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        
        # Left panel - Narrative with image background
        left_panel = tk.Frame(main_container, bg=bg_color)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 5))
        
        # Header with title and image toggle button
        header_frame = tk.Frame(left_panel, bg=bg_color)
        header_frame.pack(fill=tk.X, anchor="w")
        
        tk.Label(
            header_frame,
            text="📖 Story",
            font=("Arial", 12, "bold"),
            bg=bg_color,
            fg=text_color
        ).pack(side=tk.LEFT)
        
        self.toggle_image_btn = tk.Button(
            header_frame,
            text="🖼️ Hide Image",
            command=self.toggle_image,
            font=("Arial", 9),
            bg="#2d2d2d",
            fg=text_color,
            relief=tk.FLAT,
            padx=10,
            pady=2
        )
        self.toggle_image_btn.pack(side=tk.RIGHT, padx=5)
        
        # Canvas for background image
        self.narrative_canvas = tk.Canvas(
            left_panel,
            bg=input_bg,
            highlightthickness=0
        )
        self.narrative_canvas.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbar for narrative
        narrative_scrollbar = tk.Scrollbar(
            self.narrative_canvas,
            orient=tk.VERTICAL,
            command=self.narrative_canvas.yview
        )
        narrative_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Text widget on top of canvas
        self.narrative_display = tk.Text(
            self.narrative_canvas,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg=input_bg,
            fg=text_color,
            insertbackground=text_color,
            relief=tk.FLAT,
            padx=10,
            pady=10,
            yscrollcommand=narrative_scrollbar.set
        )
        
        # Create window in canvas for text widget
        self.narrative_window = self.narrative_canvas.create_window(
            0, 0,
            anchor="nw",
            window=self.narrative_display
        )
        
        # Configure scrolling
        self.narrative_display.bind('<Configure>', self._on_narrative_configure)
        self.narrative_canvas.bind('<Configure>', self._on_canvas_configure)
        
        self.narrative_display.config(state=tk.DISABLED)
        
        # Right panel - Game State (split into 3 sections)
        right_panel = tk.Frame(main_container, bg=panel_bg, width=350)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(5, 10))
        right_panel.pack_propagate(False)
        
        # Location section
        tk.Label(
            right_panel,
            text="📍 Location",
            font=("Arial", 11, "bold"),
            bg=panel_bg,
            fg=text_color
        ).pack(anchor="w", padx=10, pady=(10, 2))
        
        self.location_display = scrolledtext.ScrolledText(
            right_panel,
            wrap=tk.WORD,
            font=("Consolas", 9),
            bg=input_bg,
            fg=text_color,
            relief=tk.FLAT,
            padx=8,
            pady=5,
            height=3
        )
        self.location_display.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.location_display.config(state=tk.DISABLED)
        
        # Players section
        tk.Label(
            right_panel,
            text="👥 Players",
            font=("Arial", 11, "bold"),
            bg=panel_bg,
            fg=text_color
        ).pack(anchor="w", padx=10, pady=(5, 2))
        
        self.players_display = scrolledtext.ScrolledText(
            right_panel,
            wrap=tk.WORD,
            font=("Consolas", 9),
            bg=input_bg,
            fg=text_color,
            relief=tk.FLAT,
            padx=8,
            pady=5,
            height=12
        )
        self.players_display.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.players_display.config(state=tk.DISABLED)
        
        # Summary section
        tk.Label(
            right_panel,
            text="📜 Summary",
            font=("Arial", 11, "bold"),
            bg=panel_bg,
            fg=text_color
        ).pack(anchor="w", padx=10, pady=(5, 2))
        
        self.summary_display = scrolledtext.ScrolledText(
            right_panel,
            wrap=tk.WORD,
            font=("Consolas", 9),
            bg=input_bg,
            fg=text_color,
            relief=tk.FLAT,
            padx=8,
            pady=5,
            height=8
        )
        self.summary_display.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 5))
        self.summary_display.config(state=tk.DISABLED)
        
        # Input Frame
        input_frame = tk.Frame(root, bg=bg_color)
        input_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(
            input_frame,
            text="⚔️ Your Action:",
            font=("Arial", 11, "bold"),
            bg=bg_color,
            fg=text_color
        ).pack(anchor="w")
        
        # Input field
        self.input_field = tk.Entry(
            input_frame,
            font=("Consolas", 11),
            bg=input_bg,
            fg=text_color,
            insertbackground=text_color,
            relief=tk.FLAT
        )
        self.input_field.pack(fill=tk.X, pady=5, ipady=8)
        self.input_field.bind("<Return>", lambda e: self.submit_action())
        
        # Button Frame
        button_frame = tk.Frame(root, bg=bg_color)
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.submit_button = tk.Button(
            button_frame,
            text="Submit Action",
            command=self.submit_action,
            font=("Arial", 10, "bold"),
            bg=button_color,
            fg="white",
            relief=tk.FLAT,
            padx=20,
            pady=8
        )
        self.submit_button.pack(side=tk.LEFT, padx=5)
        
        quit_button = tk.Button(
            button_frame,
            text="Quit Game",
            command=self.quit_game,
            font=("Arial", 10),
            bg="#d13438",
            fg="white",
            relief=tk.FLAT,
            padx=20,
            pady=8
        )
        quit_button.pack(side=tk.RIGHT, padx=5)
        
        # Status label
        self.status_label = tk.Label(
            root,
            text="Ready",
            font=("Arial", 9),
            bg=bg_color,
            fg="#858585"
        )
        self.status_label.pack(pady=5)
        
        # Start checking for output updates
        self.check_output_queue()
    
    def append_narrative(self, text, tag="normal"):
        """Thread-safe method to append text to narrative display"""
        self.narrative_display.config(state=tk.NORMAL)
        self.narrative_display.insert(tk.END, text + "\n\n")
        
        if tag == "dm":
            # Highlight DM responses
            start_idx = self.narrative_display.index("end-2c linestart")
            self.narrative_display.tag_add("dm", start_idx, "end-2c")
            self.narrative_display.tag_config("dm", foreground="#4ec9b0")
        elif tag == "system":
            start_idx = self.narrative_display.index("end-2c linestart")
            self.narrative_display.tag_add("system", start_idx, "end-2c")
            self.narrative_display.tag_config("system", foreground="#858585")
        
        self.narrative_display.see(tk.END)
        self.narrative_display.config(state=tk.DISABLED)
    
    def append_streaming_text(self, text):
        """Append streaming text chunk to narrative display"""
        self.narrative_display.config(state=tk.NORMAL)
        self.narrative_display.insert(tk.END, text)
        self.narrative_display.see(tk.END)
        self.narrative_display.config(state=tk.DISABLED)
    
    def start_dm_response(self):
        """Start a new DM response block"""
        self.narrative_display.config(state=tk.NORMAL)
        self.narrative_display.insert(tk.END, "\n" + "*"*20 + " DM " + "*"*20 + "\n")
        # Mark start position for DM tag
        self.dm_start_idx = self.narrative_display.index("end-1c")
        self.narrative_display.config(state=tk.DISABLED)
    
    
    def _on_narrative_configure(self, event):
        """Update scroll region when text changes"""
        self.narrative_canvas.configure(scrollregion=self.narrative_canvas.bbox("all"))
    
    def _on_canvas_configure(self, event):
        """Resize text widget when canvas resizes"""
        self.narrative_canvas.itemconfig(self.narrative_window, width=event.width)
    
    def toggle_image(self):
        """Toggle image visibility"""
        self.image_visible = not self.image_visible
        
        if self.image_visible:
            self.toggle_image_btn.config(text="🖼️ Hide Image")
            if self.current_image:
                self._show_background_image()
        else:
            self.toggle_image_btn.config(text="🖼️ Show Image")
            self._hide_background_image()
    
    def _show_background_image(self):
        """Show the background image"""
        if self.current_image and self.background_label:
            self.narrative_canvas.itemconfig(self.background_label, state='normal')
            # Make text background semi-transparent by using a lighter background
            self.narrative_display.config(bg="#2d2d2d")
    
    def _hide_background_image(self):
        """Hide the background image"""
        if self.background_label:
            self.narrative_canvas.itemconfig(self.background_label, state='hidden')
        # Restore solid background
        self.narrative_display.config(bg="#2d2d2d")
    
    def display_image(self, image_path):
        """Display an image as background in the Story canvas"""
        try:
            from PIL import Image, ImageTk
            
            # Load image
            img = Image.open(image_path)
            
            # Get canvas size
            canvas_width = self.narrative_canvas.winfo_width()
            canvas_height = self.narrative_canvas.winfo_height()
            
            # If canvas not yet sized, use default
            if canvas_width <= 1:
                canvas_width = 800
                canvas_height = 600
            
            # Resize image to fit canvas while maintaining aspect ratio
            img_ratio = img.width / img.height
            canvas_ratio = canvas_width / canvas_height
            
            if img_ratio > canvas_ratio:
                # Image is wider
                new_width = canvas_width
                new_height = int(canvas_width / img_ratio)
            else:
                # Image is taller
                new_height = canvas_height
                new_width = int(canvas_height * img_ratio)
            
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Apply slight darkening for better text readability
            from PIL import ImageEnhance
            enhancer = ImageEnhance.Brightness(img)
            img = enhancer.enhance(0.6)  # Darken to 60%
            
            # Convert to PhotoImage
            photo = ImageTk.PhotoImage(img)
            
            # Remove old background if exists
            if self.background_label:
                self.narrative_canvas.delete(self.background_label)
            
            # Add image to canvas background
            self.background_label = self.narrative_canvas.create_image(
                canvas_width // 2,
                canvas_height // 2,
                image=photo,
                anchor="center"
            )
            
            # Lower image to background
            self.narrative_canvas.tag_lower(self.background_label)
            
            # Keep reference
            self.current_image = photo
            
            # Make text background semi-transparent
            if self.image_visible:
                self.narrative_display.config(bg="#1e1e1ecc")  # Semi-transparent
            
        except Exception as e:
            print(f"Error displaying image: {e}")
            pass

    
    def submit_action(self):
        """Handle action submission"""
        action = self.input_field.get()
        # Allow empty input (for defaults)
        
        # Display user's action
        if action.strip():
            self.append_narrative(f">>> {action}", tag="system")
        else:
            self.append_narrative(f">>> [Enter]", tag="system")
        
        # Send to game logic
        self.input_queue.put(action)
        
        # Clear input field
        self.input_field.delete(0, tk.END)
        
        # Disable input while processing
        self.set_waiting(True)
    
    def set_waiting(self, waiting):
        """Enable/disable input while waiting for DM"""
        if waiting:
            self.input_field.config(state=tk.DISABLED)
            self.submit_button.config(state=tk.DISABLED)
            self.status_label.config(text="DM is thinking...")
        else:
            self.input_field.config(state=tk.NORMAL)
            self.submit_button.config(state=tk.NORMAL)
            self.status_label.config(text="Ready")
            self.input_field.focus()
    
    def check_output_queue(self):
        """Check for messages from game logic"""
        try:
            while True:
                msg_type, content = self.output_queue.get_nowait()
                
                if msg_type == "narrative":
                    self.append_narrative(content, tag="dm")
                    self.set_waiting(False)
                elif msg_type == "system":
                    self.append_narrative(content, tag="system")
                elif msg_type == "error":
                    messagebox.showerror("Error", content)
                    self.set_waiting(False)
                    
        except queue.Empty:
            pass
        
        # Schedule next check
        self.root.after(100, self.check_output_queue)
    
    def quit_game(self):
        """Handle quit action"""
        if messagebox.askyesno("Quit", "Are you sure you want to quit?"):
            self.root.quit()
    
    def get_input(self, prompt=""):
        """Get input from user (blocking)"""
        if prompt:
            self.output_queue.put(("system", prompt))
        
        # Make sure input is enabled
        self.set_waiting(False)
        
        # Wait for input
        action = self.input_queue.get()
        return action
    
    def display_output(self, text, is_dm=False):
        """Display output to user"""
        tag = "dm" if is_dm else "system"
        self.output_queue.put(("narrative" if is_dm else "system", text))
        
        # Only set waiting if it's a DM response
        if is_dm:
            # DM finished, enable input
            self.set_waiting(False)
    
    def update_gamestate(self, gamestate_text):
        """Update the game state panels with parsed sections"""
        # Parse the game state into sections
        lines = gamestate_text.split('\n')
        
        location_lines = []
        player_lines = []
        summary_lines = []
        current_section = None
        current_player = []
        
        for line in lines:
            # Location and time
            if line.startswith("LOCATION:") or line.startswith("TIME:"):
                location_lines.append(line)
            # Section headers
            elif "PLAYERS" in line or "ACTIVE PLAYERS" in line:
                current_section = "players"
            elif "WORLD STATE" in line or line.startswith("WORLD STATE:"):
                current_section = "summary"
            elif "NON-PLAYER CHARACTERS" in line or "NPCS" in line:
                current_section = "npcs"
            # Content parsing
            elif current_section == "players":
                stripped = line.strip()
                if stripped.startswith("- Name:") or stripped.startswith("-") and "Name:" in stripped:
                    # New player starts
                    if current_player:
                        player_lines.append('\n'.join(current_player))
                    current_player = [line]
                elif stripped and current_player:
                    # Continuation of current player
                    # Check if it's a valid attribute line
                    if any(attr in stripped for attr in ["Race:", "Class:", "Level:", "HP:", "Inventory:"]):
                        current_player.append(line)
                    elif not stripped.startswith("-"):
                        # Might be continuation of previous line (like inventory)
                        current_player.append(line)
                elif not stripped and current_player:
                    # Empty line marks end of player
                    player_lines.append('\n'.join(current_player))
                    current_player = []
            elif current_section == "summary" and line.strip():
                summary_lines.append(line)
            elif current_section == "npcs" and line.strip():
                # Add NPCs to summary section for now
                summary_lines.append(line)
        
        # Add last player if exists
        if current_player:
            player_lines.append('\n'.join(current_player))
        
        # Update Location display
        self.location_display.config(state=tk.NORMAL)
        self.location_display.delete(1.0, tk.END)
        if location_lines:
            self.location_display.insert(tk.END, '\n'.join(location_lines))
        self.location_display.config(state=tk.DISABLED)
        
        # Update Players display
        self.players_display.config(state=tk.NORMAL)
        self.players_display.delete(1.0, tk.END)
        if player_lines:
            for i, player in enumerate(player_lines):
                if i > 0:
                    self.players_display.insert(tk.END, "\n" + "─"*30 + "\n")
                self.players_display.insert(tk.END, player)
        self.players_display.config(state=tk.DISABLED)
        
        # Update Summary display
        self.summary_display.config(state=tk.NORMAL)
        self.summary_display.delete(1.0, tk.END)
        if summary_lines:
            self.summary_display.insert(tk.END, '\n'.join(summary_lines))
        self.summary_display.config(state=tk.DISABLED)

