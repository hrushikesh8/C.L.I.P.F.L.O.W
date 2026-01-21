import threading
import customtkinter as ctk

# Metadata for the App
LABEL = "Read Aloud 🔊"

# Global reference to keep the engine alive
current_engine = None

def execute(content):
    """
    Opens a small 'Now Playing' controller window.
    """
    try:
        import pyttsx3
    except ImportError:
        print("Error: pyttsx3 not installed.")
        return

    # Create a small popup window for controls
    control_window = ctk.CTkToplevel()
    control_window.title("Speaking...")
    control_window.geometry("300x150")
    control_window.attributes("-topmost", True) # Keep on top

    # Status Label
    status_label = ctk.CTkLabel(control_window, text="Playing...", font=("Arial", 16, "bold"))
    status_label.pack(pady=(20, 10))

    # --- AUDIO LOGIC ---
    class AudioEngine:
        def __init__(self):
            self.engine = pyttsx3.init()
            self.stop_flag = False

        def speak(self):
            # We break the text into sentences to allow "stopping" in between
            # (pyttsx3 doesn't support true instant pause, but this is the closest workaround)
            sentences = content.replace(".", ".|").replace("?", "?|").replace("!", "!|").split("|")
            
            for sentence in sentences:
                if self.stop_flag: 
                    break
                if sentence.strip():
                    self.engine.say(sentence)
                    self.engine.runAndWait()
            
            # Close window when done naturally
            if not self.stop_flag:
                control_window.after(100, control_window.destroy)

        def stop(self):
            self.stop_flag = True
            try:
                self.engine.stop()
            except: pass

    # Initialize Engine
    audio = AudioEngine()
    
    # Start speaking in a separate thread
    thread = threading.Thread(target=audio.speak)
    thread.daemon = True
    thread.start()

    # --- BUTTONS ---
    btn_frame = ctk.CTkFrame(control_window, fg_color="transparent")
    btn_frame.pack(pady=10)

    def stop_and_close():
        audio.stop()
        status_label.configure(text="Stopping...")
        control_window.destroy()

    # STOP Button (Red)
    ctk.CTkButton(
        btn_frame, 
        text="⏹ Stop", 
        width=80, 
        fg_color="#D32F2F", 
        hover_color="#B71C1C",
        command=stop_and_close
    ).pack(side="left", padx=10)

    # Ensure audio stops if user clicks the window "X"
    control_window.protocol("WM_DELETE_WINDOW", stop_and_close)