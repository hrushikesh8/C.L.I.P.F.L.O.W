import customtkinter as ctk
import os
import keyboard  # Import the library we just installed
from ui.interface import ClipboardApp

def toggle_app():
    """
    This function runs whenever you press the Hotkey.
    It checks if the window is open or hidden, and flips it.
    """
    try:
        if app.winfo_viewable():
            app.withdraw() # If visible -> Hide it
        else:
            app.deiconify()   # If hidden -> Show it
            app.lift()        # Bring it to the top of the screen
            app.focus_force() # Give it keyboard focus so you can type immediately
    except:
        pass

if __name__ == "__main__":
    # 1. Ensure Image Folder Exists
    if not os.path.exists("clips_images"):
        os.makedirs("clips_images")
        
    # 2. Setup Theme
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")
    
    # 3. Create the App
    app = ClipboardApp()
    
    # [OPTIONAL] Uncomment the next line if you want the app to start hidden
    # app.withdraw() 
    
    # 4. Register the Global Hotkey
    # You can change 'ctrl+shift+z' to 'alt+s' or whatever you prefer
    keyboard.add_hotkey('ctrl+shift+z', toggle_app)
    
    print("App is running... Press 'Ctrl+Shift+Z' to toggle!")
    
    # 5. Start the Loop
    app.mainloop()