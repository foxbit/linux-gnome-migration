import sys
import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, Gio, GLib
import os

class SystemPage(Adw.PreferencesPage):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("System & Apps")
        self.set_icon_name("system-software-install-symbolic")
        
        # Group: Applications
        app_group = Adw.PreferencesGroup(title="Applications")
        self.add(app_group)
        
        self.apt_row = Adw.ActionRow(title="APT Packages", subtitle="Scanning...")
        self.apt_switch = Gtk.Switch(valign=Gtk.Align.CENTER, active=True)
        self.apt_row.add_suffix(self.apt_switch)
        app_group.add(self.apt_row)

        self.flatpak_row = Adw.ActionRow(title="Flatpak Applications", subtitle="Scanning...")
        self.flatpak_switch = Gtk.Switch(valign=Gtk.Align.CENTER, active=True)
        self.flatpak_row.add_suffix(self.flatpak_switch)
        app_group.add(self.flatpak_row)

        # Group: Configurations
        config_group = Adw.PreferencesGroup(title="System Configurations")
        self.add(config_group)

        self.sources_row = Adw.ActionRow(title="APT Sources", subtitle="/etc/apt/sources.list.d")
        self.sources_switch = Gtk.Switch(valign=Gtk.Align.CENTER, active=True)
        self.sources_row.add_suffix(self.sources_switch)
        config_group.add(self.sources_row)

        self.net_row = Adw.ActionRow(title="Network Connections", subtitle="Wi-Fi & VPN profiles")
        self.net_switch = Gtk.Switch(valign=Gtk.Align.CENTER, active=True)
        self.net_row.add_suffix(self.net_switch)
        config_group.add(self.net_row)
        
        self.ssh_row = Adw.ActionRow(title="SSH Keys", subtitle="~/.ssh")
        self.ssh_switch = Gtk.Switch(valign=Gtk.Align.CENTER, active=True)
        self.ssh_row.add_suffix(self.ssh_switch)
        config_group.add(self.ssh_row)

class HomePage(Adw.PreferencesPage):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("Home Data")
        self.set_icon_name("user-home-symbolic")
        
        self.group = Adw.PreferencesGroup(title="My Folders")
        self.group.set_description("Select folders to backup from your Home directory.")
        self.add(self.group)
        
        # Placeholder for dynamic folder list
        self.status = Adw.StatusPage(
            icon_name="folder-search-symbolic",
            title="Waiting for Scan",
            description="Click 'Scan' to list your home folders."
        )
        self.status.set_vexpand(True)
        # We wrap status in a bin because PreferencesGroup expects rows, but we can use a custom Bin inside or just add rows dynamically later.
        # For now, let's just leave the group empty and show a status page if possible? 
        # Actually AdwPreferencesPage expects groups.
        # Let's add a dummy row for now.
        
        self.info_row = Adw.ActionRow(title="Status", subtitle="Pending scan...")
        self.group.add(self.info_row)

class ConfigPage(Adw.PreferencesPage):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("Output")
        self.set_icon_name("drive-harddisk-symbolic")
        
        group = Adw.PreferencesGroup(title="Backup Location")
        self.add(group)
        
        self.path_row = Adw.ActionRow(title="Destination Folder", subtitle="Click to select")
        self.path_row.set_activatable(True)
        self.path_row.add_suffix(Gtk.Image(icon_name="folder-open-symbolic"))
        group.add(self.path_row)

class MainWindow(Adw.ApplicationWindow):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.set_default_size(900, 700)
        self.set_title("Gnome Migration Tool")
        
        # Main Layout
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_content(main_box)
        
        # Header Bar
        self.header = Adw.HeaderBar()
        main_box.append(self.header)
        
        # View Stack (The pages)
        self.stack = Adw.ViewStack()
        self.stack.set_vexpand(True)
        
        # Pages
        self.page_system = SystemPage()
        self.stack.add_titled(self.page_system, "system", "System")
        
        self.page_home = HomePage()
        self.stack.add_titled(self.page_home, "home", "Home Data")
        
        self.page_config = ConfigPage()
        self.stack.add_titled(self.page_config, "config", "Output")
        
        # View Switcher (Bottom Bar for Mobile / Title for Desktop)
        # Using ViewSwitcherTitle inside HeaderBar is cleaner for this app
        self.switcher_title = Adw.ViewSwitcherTitle(stack=self.stack, title="Migration Tool")
        self.header.set_title_widget(self.switcher_title)
        
        main_box.append(self.stack)
        
        # Action Bar at bottom
        action_bar = Gtk.ActionBar()
        main_box.append(action_bar)
        
        self.scan_btn = Gtk.Button(label="Scan System")
        self.scan_btn.add_css_class("suggested-action")
        action_bar.pack_start(self.scan_btn)
        
        self.backup_btn = Gtk.Button(label="Start Backup")
        self.backup_btn.add_css_class("destructive-action") # Or suggested, but distinct
        action_bar.pack_end(self.backup_btn)
        
        # Connect Signals
        self.scan_btn.connect("clicked", self.on_scan_clicked)
        self.backup_btn.connect("clicked", self.on_backup_clicked)

    def on_scan_clicked(self, button):
        # TODO: This blocks the UI. Move to thread later.
        button.set_label("Scanning...")
        button.set_sensitive(False)
        
        # Import here to avoid circular dependencies if any
        from .scanner import Scanner
        import threading
        
        def run_scan():
            scanner = Scanner()
            # Note: Scanner._get_real_home might need adjustment if running as root vs user
            # But for now assuming we run as user for GUI testing
            
            summary = scanner.get_summary()
            home_stats = scanner.get_home_folder_stats()
            
            GLib.idle_add(self.update_ui_with_scan, summary, home_stats)

        threading.Thread(target=run_scan, daemon=True).start()

    def update_ui_with_scan(self, summary, home_stats):
        # Update System Page
        fmt = lambda s: f"{s['count']} items"
        self.page_system.apt_row.set_subtitle(fmt(summary['apt']))
        self.page_system.flatpak_row.set_subtitle(fmt(summary['flatpak']))
        
        configs = summary['sys_configs']
        self.page_system.sources_row.set_subtitle(f"{configs['sources']['count']} files")
        self.page_system.net_row.set_subtitle(f"{configs['network']['count']} connections")
        self.page_system.ssh_row.set_subtitle(f"{configs['ssh']['count']} keys")
        
        # HOME PAGE UPDATE
        # Remove old rows
        # We can't easily iterate children to remove them without internal access. 
        # But we can store the group reference and remove previous added rows if we tracked them.
        # Currently just removing the initial row. Ideally we should clean properly.
        # For this prototype, assuming one scan per session or we just append.
        
        if hasattr(self.page_home, 'info_row'):
             self.page_home.group.remove(self.page_home.info_row)
             del self.page_home.info_row

        def fmt_bytes(b):
            if b == 0: return "0 B"
            mb = b / (1024 * 1024)
            if mb >= 1024:
                return f"{mb/1024:.2f} GB"
            return f"{mb:.2f} MB"

        self.home_switches = []
        for item in home_stats:
            row = Adw.ActionRow(title=item['name'], subtitle=fmt_bytes(item['size']))
            switch = Gtk.Switch(active=True, valign=Gtk.Align.CENTER)
            row.add_suffix(switch)
            self.page_home.group.add(row)
            self.home_switches.append((item['path'], switch))

        self.scan_btn.set_label("Scan Complete")
        self.scan_btn.set_sensitive(True)

    def on_backup_clicked(self, button):
        # 1. Gather Selection
        selected_home = [path for path, switch in self.home_switches if switch.get_active()]
        
        # Helper to safely get active state if attr exists
        def is_active(obj, attr):
            if hasattr(obj, attr):
                return getattr(obj, attr).get_active()
            return False

        selection = {
            "apt": self.page_system.apt_switch.get_active(),
            "flatpak": self.page_system.flatpak_switch.get_active(),
            "sources": self.page_system.sources_switch.get_active(),
            "network": self.page_system.net_switch.get_active(),
            "ssh": self.page_system.ssh_switch.get_active(),
            "gpg": True, # TODO: Add switch
            "fonts": True, # TODO: Add switch
            "scripts": True, # TODO: Add switch
            "home_folders": selected_home
        }
        
        # Correction: I need to verify variable names in SystemPage
        # In SystemPage I defined: apt_switch, flatpak_switch, sources_switch, net_switch, ssh_switch. 
        # I missed separate switches for GPG, Fonts, Scripts in the simplified GUI code.
        # Let's double check SystemPage class content.
        # For now, let's assume default True for missing ones or add them if needed.
        
        # Home Folders
        home_folders = []
        # The structure of page_home.group children (ActionRow) needs to be iterated.
        # Adwaita doesn't make it super easy to iterate children of PreferencesGroup from Python side cleanly 
        # without knowing the internal structure or keeping a reference list.
        # In update_ui_with_scan, I added rows. I should have kept a list of (path, switch) tuples.
        
        # REFACTOR: We need to modify update_ui_with_scan to store references to the switches/paths.
        pass

    # New implementation logic will be injected below to replace the existing incomplete method
    # But first I need to fix the class to store references.
    
    # I will replace the connection logic and update_ui logic to store references.

class GnomeMigrationApp(Adw.Application):
    def __init__(self, **kwargs):
        super().__init__(application_id="com.github.foxbit.gnome_migration",
                         flags=0, **kwargs)

    def do_activate(self):
        win = self.props.active_window
        if not win:
            win = MainWindow(application=self)
        win.present()
