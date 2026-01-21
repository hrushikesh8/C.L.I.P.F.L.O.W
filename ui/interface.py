import customtkinter as ctk
import pyperclip
import os
import importlib.util
import glob
import json
from PIL import Image
from backend.database import DatabaseManager
from backend.monitor import ClipboardMonitor
from tkinter import filedialog, messagebox 
import threading

CONFIG_FILE = "config.json"

class ClipboardApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("ClipFlow - Ultimate Edition")
        self.geometry("1000x700")
        self.configure(fg_color="#131417") 

        # --- STATE MANAGEMENT ---
        self.current_editor = None        # Single Editor Window
        self.current_action_palette = None # Single Action Window
        self.is_monitoring = True
        self.active_category_btn = None   # To track which sidebar button is active
        
        self.config_data = self.load_config()
        if self.config_data.get("stay_on_top", False):
            self.attributes("-topmost", True)

        self.protocol("WM_DELETE_WINDOW", self.withdraw)
        self.bind("<Escape>", lambda e: self.withdraw()) 

        self.db = DatabaseManager()
        self.monitor = ClipboardMonitor(self.db, self.on_clipboard_change)
        self.monitor.start()
        
        self.current_category = "All"
        self.display_limit = int(self.config_data.get("history_limit", 100))

        # --- CONTAINER FOR PAGES ---
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)

        self.tab_view = ctk.CTkTabview(self.container, fg_color="transparent")
        self.tab_home = self.tab_view.add("My Clips")
        self.tab_settings = self.tab_view.add("Settings")
        
        self.editor_page = ctk.CTkFrame(self.container, fg_color="#131417")

        self.build_home_tab()
        self.build_settings_tab()
        self.build_editor_page_layout()

        self.tab_view.pack(fill="both", expand=True, padx=10, pady=10)
        self.refresh_ui()

    # ======================================================
    #   MONITORING BUTTON LOGIC
    # ======================================================
    def toggle_monitoring(self):
        self.is_monitoring = not self.is_monitoring
        if self.is_monitoring:
            self.monitor_btn.configure(text="Monitoring: ON", fg_color="#2E7D32", hover_color="#1B5E20")
        else:
            self.monitor_btn.configure(text="Monitoring: OFF", fg_color="#D32F2F", hover_color="#B71C1C")

    def on_clipboard_change(self):
        if self.is_monitoring:
            self.safe_refresh()

    # ======================================================
    #   SETTINGS TAB
    # ======================================================
    def build_settings_tab(self):
        container = ctk.CTkScrollableFrame(self.tab_settings, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(container, text="App Preferences", font=("Arial", 24, "bold"), text_color="#E0E0E0").pack(anchor="w", padx=10, pady=(10, 20))

        # --- VISUALS ---
        self.create_setting_section(container, "Visuals")
        
        theme_frame = ctk.CTkFrame(container, fg_color="#202124")
        theme_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(theme_frame, text="Theme Mode", font=("Arial", 13, "bold"), text_color="#DDD").pack(side="left", padx=20, pady=15)
        theme_switch = ctk.CTkSegmentedButton(theme_frame, values=["Dark", "Light"], command=lambda v: self.update_setting("theme", v))
        theme_switch.set(self.config_data["theme"])
        theme_switch.pack(side="right", padx=20)

        top_frame = ctk.CTkFrame(container, fg_color="#202124")
        top_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(top_frame, text="Always on Top", font=("Arial", 13, "bold"), text_color="#DDD").pack(side="left", padx=20, pady=15)
        stay_switch = ctk.CTkSwitch(top_frame, text="", command=lambda: self.update_setting("stay_on_top", stay_switch.get()))
        if self.config_data["stay_on_top"]: stay_switch.select()
        stay_switch.pack(side="right", padx=20)

        # --- BEHAVIOR ---
        self.create_setting_section(container, "Behavior")

        copy_frame = ctk.CTkFrame(container, fg_color="#202124")
        copy_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(copy_frame, text="Auto-Copy on Click", font=("Arial", 13, "bold"), text_color="#DDD").pack(side="left", padx=20, pady=15)
        copy_switch = ctk.CTkSwitch(copy_frame, text="", command=lambda: self.update_setting("auto_copy", copy_switch.get()))
        if self.config_data["auto_copy"]: copy_switch.select()
        copy_switch.pack(side="right", padx=20)

        del_frame = ctk.CTkFrame(container, fg_color="#202124")
        del_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(del_frame, text="Confirm before Delete", font=("Arial", 13, "bold"), text_color="#DDD").pack(side="left", padx=20, pady=15)
        del_switch = ctk.CTkSwitch(del_frame, text="", command=lambda: self.update_setting("confirm_delete", del_switch.get()))
        if self.config_data.get("confirm_delete", False): del_switch.select()
        del_switch.pack(side="right", padx=20)

        # --- STORAGE ---
        self.create_setting_section(container, "Storage & Data")

        limit_frame = ctk.CTkFrame(container, fg_color="#202124")
        limit_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(limit_frame, text="Max Clips to Show", font=("Arial", 13, "bold"), text_color="#DDD").pack(side="left", padx=20, pady=15)
        
        limit_slider = ctk.CTkSlider(limit_frame, from_=20, to=500, number_of_steps=24, width=150, command=self.update_limit_label)
        limit_slider.set(self.display_limit)
        limit_slider.pack(side="right", padx=(10, 20))
        
        self.limit_label = ctk.CTkLabel(limit_frame, text=f"{self.display_limit}", width=40)
        self.limit_label.pack(side="right")
        
        limit_slider.bind("<ButtonRelease-1>", lambda e: self.update_setting("history_limit", int(limit_slider.get())))

        export_frame = ctk.CTkFrame(container, fg_color="#202124")
        export_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(export_frame, text="Backup Data", font=("Arial", 13, "bold"), text_color="#DDD").pack(side="left", padx=20, pady=15)
        ctk.CTkButton(export_frame, text="Export JSON", fg_color="#1565C0", width=120, command=self.export_data).pack(side="right", padx=20)

        clear_frame = ctk.CTkFrame(container, fg_color="#202124")
        clear_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(clear_frame, text="Danger Zone", font=("Arial", 13, "bold"), text_color="#D32F2F").pack(side="left", padx=20, pady=15)
        ctk.CTkButton(clear_frame, text="Clear All History", fg_color="#D32F2F", hover_color="#B71C1C", width=120, command=self.clear_all_data).pack(side="right", padx=20)

    def create_setting_section(self, parent, title):
        ctk.CTkLabel(parent, text=title, font=("Arial", 14, "bold"), text_color="#888").pack(anchor="w", padx=15, pady=(20, 5))

    def update_limit_label(self, value):
        self.limit_label.configure(text=str(int(value)))

    def export_data(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
        if not file_path: return
        rows = self.db.fetch_clips("", "All")
        data = [{"id": r[0], "content": r[1], "date": r[2], "type": r[3]} for r in rows]
        with open(file_path, "w") as f:
            json.dump(data, f, indent=4)

    # ======================================================
    #   HOME TAB & SIDEBAR
    # ======================================================
    def build_home_tab(self):
        self.tab_home.grid_columnconfigure(1, weight=1)
        self.tab_home.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self.tab_home, width=180, corner_radius=0, fg_color="#1A1A1A")
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=(0,10))
        
        ctk.CTkLabel(self.sidebar, text="Library", font=("Arial", 20, "bold"), text_color="#E0E0E0").pack(pady=(25, 15))
        
        self.monitor_btn = ctk.CTkButton(self.sidebar, text="Monitoring: ON", fg_color="#2E7D32", hover_color="#1B5E20", 
                                         height=30, command=self.toggle_monitoring)
        self.monitor_btn.pack(padx=15, pady=(0, 20), fill="x")

        self.category_buttons = {} 
        
        self.create_nav_btn("All Clips", "All")
        ctk.CTkFrame(self.sidebar, height=1, fg_color="#333").pack(fill="x", padx=20, pady=10)
        self.create_nav_btn("📝 Text", "Text")
        self.create_nav_btn("📸 Images", "Image")
        self.create_nav_btn("🔗 Links", "Link") 
        self.create_nav_btn("💻 Code", "Code")

        self.main_area = ctk.CTkFrame(self.tab_home, fg_color="transparent")
        self.main_area.grid(row=0, column=1, sticky="nsew")

        top_bar = ctk.CTkFrame(self.main_area, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 10))

        self.search_entry = ctk.CTkEntry(top_bar, placeholder_text="Search clips...", height=40, fg_color="#202124", border_color="#333", text_color="#EEE")
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", self.search_clips)

        ctk.CTkButton(top_bar, text="+ Note", width=100, height=40, fg_color="#1565C0", hover_color="#0D47A1", 
                      command=lambda: self.show_editor(None, "", is_new=True)).pack(side="right")

        self.scroll_frame = ctk.CTkScrollableFrame(self.main_area, label_text="History", fg_color="transparent")
        self.scroll_frame.pack(fill="both", expand=True)

    def create_nav_btn(self, text, category):
        btn = ctk.CTkButton(
            self.sidebar, 
            text=text, 
            fg_color="#2B2B2B",      
            hover_color="#3A3A3A",   
            corner_radius=6,         
            border_width=0, 
            anchor="w",
            height=40, 
            font=("Arial", 13),
            command=lambda: self.change_category(category)
        )
        btn.pack(pady=4, padx=15, fill="x")
        self.category_buttons[category] = btn
        
        if category == "All":
            btn.configure(fg_color="#3A3A3A", border_width=1, border_color="#555")

    # ======================================================
    #   CARD CREATION
    # ======================================================
    def create_card(self, clip_id, content, timestamp, type_, file_path):
        card = ctk.CTkFrame(self.scroll_frame, fg_color="#202124", border_color="#333", border_width=1)
        card.pack(pady=4, padx=5, fill="x")

        if type_ == "image" and file_path and os.path.exists(file_path):
            try:
                pil_img = Image.open(file_path)
                pil_img.thumbnail((40, 40)) 
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(pil_img.width, pil_img.height))
                ctk.CTkLabel(card, image=ctk_img, text="").pack(side="left", padx=10, pady=5)
            except: pass 
        
        first_line = content.split('\n')[0].strip()
        display_text = first_line[:60] + "..." if len(first_line) > 60 else first_line
        if type_ == "image": display_text = "📸 [Image Capture]"
        
        ctk.CTkLabel(card, text=timestamp, text_color="#666", width=60, font=("Arial", 10)).pack(side="left", padx=5)
        
        text_label = ctk.CTkLabel(card, text=display_text, font=("Arial", 13), text_color="#E0E0E0", cursor="hand2", anchor="w")
        text_label.pack(side="left", padx=10, fill="x", expand=True)
        
        if type_ in ["text", "code", "link"]:
             text_label.bind("<Button-1>", lambda e: self.show_editor(clip_id, content))

        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.pack(side="right", padx=10)
        
        if type_ in ["text", "code", "link"]:
            # [NEW COLOR] Electric Indigo/Purple for Actions
            ctk.CTkButton(btn_frame, text="⚡", width=30, height=30, fg_color="#7C4DFF", hover_color="#9575CD",
                          command=lambda: self.open_action_palette(content)).pack(side="left", padx=3)
            ctk.CTkButton(btn_frame, text="Copy", width=50, height=30, fg_color="#333", hover_color="#444", 
                          command=lambda: pyperclip.copy(content)).pack(side="left", padx=3)
        elif type_ == "image":
             ctk.CTkButton(btn_frame, text="Open", width=50, height=30, fg_color="#333", hover_color="#444", 
                           command=lambda: os.startfile(os.path.abspath(file_path))).pack(side="left", padx=3)
        
        ctk.CTkButton(btn_frame, text="✕", width=30, height=30, fg_color="#D32F2F", hover_color="#B71C1C",
                      command=lambda: self.delete_clip_smooth(clip_id, card)).pack(side="left", padx=3)

    # ======================================================
    #   HELPER FUNCTIONS
    # ======================================================
    def load_config(self):
        default_config = {"theme": "Dark", "auto_copy": True, "stay_on_top": False, "confirm_delete": False, "history_limit": 100}
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    return {**default_config, **json.load(f)}
            except: pass
        return default_config

    def save_config(self):
        with open(CONFIG_FILE, "w") as f:
            json.dump(self.config_data, f)

    def update_setting(self, key, value):
        self.config_data[key] = value
        self.save_config()
        if key == "stay_on_top": self.attributes("-topmost", value)
        if key == "theme": ctk.set_appearance_mode(value)
        if key == "history_limit": 
            self.display_limit = int(value)
            self.refresh_ui()

    def delete_clip_smooth(self, clip_id, widget_frame):
        if self.config_data.get("confirm_delete", False):
            if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this clip?"):
                return
        self.db.delete_clip(clip_id)
        widget_frame.destroy()

    def show_home(self):
        self.editor_page.pack_forget()
        self.tab_view.pack(fill="both", expand=True, padx=10, pady=10)
        self.refresh_ui()

    def show_editor(self, clip_id=None, content="", is_new=False):
        self.tab_view.pack_forget()
        self.editor_page.pack(fill="both", expand=True)
        self.editor_title.configure(text="New Note" if is_new else "Edit Clip")
        self.editor_textbox.delete("0.0", "end")
        self.editor_textbox.insert("0.0", content)
        self.editor_save_btn.configure(command=lambda: self.save_editor_content(clip_id, is_new))

    def build_editor_page_layout(self):
        header = ctk.CTkFrame(self.editor_page, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=20)
        ctk.CTkButton(header, text="← Back", width=80, fg_color="transparent", border_width=1, command=self.show_home).pack(side="left")
        self.editor_title = ctk.CTkLabel(header, text="Edit Clip", font=("Arial", 20, "bold"), text_color="#FFF")
        self.editor_title.pack(side="left", padx=20)
        self.editor_textbox = ctk.CTkTextbox(self.editor_page, font=("Consolas", 14), fg_color="#202124", text_color="#E0E0E0")
        self.editor_textbox.pack(fill="both", expand=True, padx=40, pady=(0, 20))
        btn_area = ctk.CTkFrame(self.editor_page, fg_color="transparent")
        btn_area.pack(pady=(0, 20))
        self.editor_save_btn = ctk.CTkButton(btn_area, text="Save Changes", width=200, height=40, fg_color="#2E7D32", hover_color="#1B5E20")
        self.editor_save_btn.pack()

    def save_editor_content(self, clip_id, is_new):
        new_text = self.editor_textbox.get("0.0", "end").strip()
        if not new_text: return
        if is_new: self.db.add_clip(new_text, "text", "")
        else:
            self.db.add_clip(new_text, "text", "") 
        self.show_home()

    def safe_refresh(self):
        if self.state() == "normal": self.after(0, self.refresh_ui)

    def change_category(self, category):
        for cat, btn in self.category_buttons.items():
            if cat == category:
                btn.configure(fg_color="#3A3A3A", border_width=1, border_color="#555")
            else:
                btn.configure(fg_color="#2B2B2B", border_width=0)
        
        self.current_category = category
        self.refresh_ui()

    def search_clips(self, event=None):
        self.refresh_ui(search_query=self.search_entry.get())

    def clear_all_data(self):
        if messagebox.askyesno("Clear All", "Delete ALL history? This cannot be undone."):
            self.db.clear_all()
            self.refresh_ui()

    def refresh_ui(self, search_query=""):
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        rows = self.db.fetch_clips(search_query, self.current_category)
        for i, (clip_id, content, timestamp, type_, file_path) in enumerate(rows):
            if i >= self.display_limit: break
            self.create_card(clip_id, content, timestamp, type_, file_path)
        if len(rows) > self.display_limit:
            ctk.CTkButton(self.scroll_frame, text="Load More...", fg_color="transparent", border_width=1, 
                          command=lambda: [setattr(self, 'display_limit', self.display_limit + 20), self.refresh_ui()]).pack(pady=10)

    # --- ACTION PALETTE (Single Window & New Color) ---
    def open_action_palette(self, content):
        if self.current_action_palette is not None and self.current_action_palette.winfo_exists():
            self.current_action_palette.lift()
            self.current_action_palette.focus()
            return

        palette = ctk.CTkToplevel(self)
        self.current_action_palette = palette
        
        palette.title("Actions")
        palette.geometry("300x350")
        palette.configure(fg_color="#131417")
        palette.attributes("-topmost", True)
        
        def on_close():
            self.current_action_palette = None
            palette.destroy()
        palette.protocol("WM_DELETE_WINDOW", on_close)
        
        ctk.CTkLabel(palette, text="⚡ Actions", font=("Arial", 18, "bold"), text_color="#FFF").pack(pady=15)
        files = glob.glob("actions/*.py")
        if not files: ctk.CTkLabel(palette, text="No plugins found", text_color="gray").pack()
        
        for filepath in files:
            if "__init__" in filepath: continue
            try:
                spec = importlib.util.spec_from_file_location("m", filepath)
                m = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(m)
                if hasattr(m, "execute"):
                    # [NEW COLOR] Electric Indigo/Purple for Action Buttons
                    ctk.CTkButton(palette, text=getattr(m, "LABEL", "Action"), fg_color="#7C4DFF", hover_color="#9575CD", height=40,
                                  command=lambda f=m.execute, w=palette: [on_close(), threading.Thread(target=f, args=(content,), daemon=True).start()]).pack(pady=5, padx=20, fill="x")
            except: pass
        ctk.CTkButton(palette, text="Cancel", fg_color="transparent", border_width=1, command=on_close).pack(pady=20)