import time
import threading
import pyperclip
from PIL import ImageGrab
import os
import uuid

class ClipboardMonitor:
    def __init__(self, db_manager, callback=None):
        self.db = db_manager
        self.callback = callback
        self.last_text = ""
        self.last_image_hash = None
        self.running = True
        
        # Create images folder if missing
        if not os.path.exists("clips_images"):
            os.makedirs("clips_images")

    def start(self):
        thread = threading.Thread(target=self.monitor_loop)
        thread.daemon = True
        thread.start()

    def monitor_loop(self):
        while self.running:
            try:
                # --- CHECK TEXT ---
                try:
                    current_text = pyperclip.paste()
                except:
                    current_text = ""

                if current_text and current_text != self.last_text:
                    self.last_text = current_text
                    
                    # Detect if it's a URL or Code
                    type_ = "text"
                    if current_text.startswith("http"): type_ = "link"
                    elif "def " in current_text or "import " in current_text or "{" in current_text: type_ = "code"

                    self.db.add_clip(current_text, type_, "")
                    if self.callback: self.callback()

                # --- CHECK IMAGE ---
                try:
                    img = ImageGrab.grabclipboard()
                    if img:
                        # Convert to RGB to avoid hash errors
                        if img.mode != "RGB":
                            img = img.convert("RGB")
                            
                        # Simple check to see if it's a new image (using bytes)
                        img_bytes = img.tobytes()
                        if img_bytes != self.last_image_hash:
                            self.last_image_hash = img_bytes
                            
                            # Save Image
                            filename = f"clips_images/{uuid.uuid4()}.png"
                            img.save(filename, "PNG")
                            
                            # Save to DB
                            self.db.add_clip("", "image", filename)
                            if self.callback: self.callback()
                except Exception as e:
                    # Silently ignore image errors to prevent crashes
                    pass

            except Exception as e:
                print(f"Monitor Error: {e}")
            
            time.sleep(0.5)

    def stop(self):
        self.running = False