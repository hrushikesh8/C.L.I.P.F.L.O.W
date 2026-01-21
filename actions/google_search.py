import webbrowser

LABEL = "Search on Google"
ICON = "G"  # <--- NEW: This will be the button text

def execute(content):
    url = f"https://www.google.com/search?q={content}"
    webbrowser.open(url)