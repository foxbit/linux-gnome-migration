from textual.app import App, ComposeResult
from textual.containers import Container, Vertical, Horizontal, VerticalScroll
from textual.widgets import Header, Footer, Button, Checkbox, ProgressBar, Label, Input, TabbedContent, TabPane
from textual.screen import Screen
from .scanner import Scanner
from .backup import BackupManager
import threading
import os

class MainScreen(Screen):
    def compose(self) -> ComposeResult:
        self.scanner = Scanner()
        summary = self.scanner.get_summary()
        home_stats = self.scanner.get_home_folder_stats()
        configs = summary['sys_configs']
        
        home_detected = self.scanner.home_path

        def fmt_bytes(b):
            if b == 0: return "0 B"
            mb = b / (1024 * 1024)
            if mb >= 1024:
                return f"{mb/1024:.2f} GB"
            return f"{mb:.2f} MB"

        yield Header()
        
        with Container():
            yield Label(f"Migration Assistant - Backup Detection: {home_detected}", classes="header-info")
            
            with TabbedContent():
                with TabPane("System & Apps"):
                    with VerticalScroll():
                        yield Label("Applications", classes="section-title")
                        yield Checkbox(f"APT Packages ({summary['apt']['count']} items)", value=True, id="apt")
                        yield Checkbox(f"Flatpak Apps ({summary['flatpak']['count']} items)", value=True, id="flatpak")
                        
                        yield Label("Configuration Files", classes="section-title")
                        yield Checkbox(f"APT Sources List ({configs['sources']['count']} files) - {fmt_bytes(configs['sources']['size'])}", value=True, id="sources")
                        yield Checkbox(f"Network Connections ({configs['network']['count']} files) - {fmt_bytes(configs['network']['size'])}", value=True, id="network")
                        yield Checkbox(f"SSH Keys ({configs['ssh']['count']} files) - {fmt_bytes(configs['ssh']['size'])}", value=True, id="ssh")
                        yield Checkbox(f"GPG Keys ({configs['gpg']['count']} files) - {fmt_bytes(configs['gpg']['size'])}", value=True, id="gpg")
                        
                        yield Label("User Tweaks", classes="section-title")
                        yield Checkbox(f"User Fonts ({summary['fonts']['count']} dirs) - {fmt_bytes(summary['fonts']['size'])}", value=True, id="fonts")
                        yield Checkbox(f"Nautilus Scripts ({summary['scripts']['count']} dirs) - {fmt_bytes(summary['scripts']['size'])}", value=True, id="scripts")
                
                with TabPane("Personal Data (Home)"):
                    yield Label(f"Scanning: {home_detected}", classes="sub-info")
                    yield Label("Select folders to include:", classes="help-text")
                    with VerticalScroll(id="home_container"):
                        for item in home_stats:
                            yield Checkbox(f"{item['name']} ({fmt_bytes(item['size'])})", value=True, name="home_folder", classes="home_cb")
                
                with TabPane("Output Settings"):
                    with Vertical():
                        yield Label("Where to save the backup?", classes="section-title")
                        yield Input(placeholder="Output Directory", value=os.getcwd(), id="output_path")
                        yield Label("Ensure you have write permissions to this directory.", classes="warning-text")
            
            with Horizontal(classes="button-row"):
                yield Button("Start Backup", id="backup_btn", variant="success")
                
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "backup_btn":
            home_stats = self.scanner.get_home_folder_stats()
            home_cbs = self.query(Checkbox).filter(".home_cb")
            
            selected_home_folders = []
            for i, cb in enumerate(home_cbs):
                if cb.value:
                    selected_home_folders.append(home_stats[i]['path'])

            selection = {
                "apt": self.query_one("#apt").value,
                "flatpak": self.query_one("#flatpak").value,
                "fonts": self.query_one("#fonts").value,
                "scripts": self.query_one("#scripts").value,
                "sources": self.query_one("#sources").value,
                "network": self.query_one("#network").value,
                "ssh": self.query_one("#ssh").value,
                "gpg": self.query_one("#gpg").value,
                "home_folders": selected_home_folders
            }
            
            output_path = self.query_one("#output_path").value
            self.app.push_screen(ProgressScreen(selection, output_path))

class ProgressScreen(Screen):
    def __init__(self, selection, output_path):
        super().__init__()
        self.selection = selection
        self.output_path = output_path

    def compose(self) -> ComposeResult:
        yield Header()
        yield Container(
            Label("Backup Operation in Progress", classes="title"),
            ProgressBar(total=100, show_eta=False, id="pbar"),
            Label("Initializing...", id="status_label"),
            Button("Done / Exit", id="done_btn", disabled=True)
        )
        yield Footer()

    def on_mount(self):
        self.run_backup()

    def run_backup(self):
        def worker():
            manager = BackupManager(self.output_path)
            
            def progress_callback(msg, val):
                 self.app.call_from_thread(self.update_progress, val, msg)

            try:
                self.app.call_from_thread(self.update_progress, 0, "Starting engine...")
                output = manager.perform_backup(self.selection, progress_callback=progress_callback)
                self.app.call_from_thread(self.finish_backup, f"Success! File created at:\n{output}")
            except Exception as e:
                self.app.call_from_thread(self.finish_backup, f"CRITICAL ERROR: {e}")

        threading.Thread(target=worker).start()

    def update_progress(self, val, msg=None):
        self.query_one("#pbar").update(progress=val)
        if msg:
            self.query_one("#status_label").update(msg)

    def finish_backup(self, message):
        self.query_one("#status_label").update(message)
        self.query_one("#done_btn").disabled = False
        self.query_one("#pbar").update(progress=100)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "done_btn":
            self.app.exit()

class MigrationApp(App):
    CSS = """
    .header-info {
        text-align: center;
        background: $primary;
        color: white;
        padding: 1;
        text-style: bold;
    }
    .sub-info {
        background: $secondary;
        color: white;
        padding: 1;
        margin-bottom: 1;
    }
    .section-title {
        text-style: bold;
        color: $accent;
        margin-top: 1;
        margin-bottom: 1;
    }
    .help-text {
        color: $text-muted;
        margin-bottom: 1;
    }
    .warning-text {
        color: red;
        margin-top: 1;
    }
    .button-row {
        align: center middle;
        height: auto;
        padding: 1;
        dock: bottom;
    }
    #home_container {
        height: 1fr;
    }
    """
    
    def on_mount(self):
        self.push_screen(MainScreen())

if __name__ == "__main__":
    app = MigrationApp()
    app.run()
