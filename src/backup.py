import os
import tarfile
import json
import shutil
import datetime
from .scanner import Scanner

class BackupManager:
    def __init__(self, output_dir: str = "."):
        self.output_dir = output_dir
        self.scanner = Scanner()
        self.timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.work_dir = f"/tmp/gnome_migration_{self.timestamp}"

    def _prepare_directories(self):
        """Create the temporary directory structure."""
        os.makedirs(self.work_dir, exist_ok=True)
        os.makedirs(os.path.join(self.work_dir, "apps"), exist_ok=True)
        os.makedirs(os.path.join(self.work_dir, "configs"), exist_ok=True)
        os.makedirs(os.path.join(self.work_dir, "security"), exist_ok=True)
        os.makedirs(os.path.join(self.work_dir, "data"), exist_ok=True)

    def perform_backup(self, selection: dict, description: str = "Gnome Migration Backup", progress_callback=None):
        """
        Execute the backup process based on user selection.
        """
        def update(msg, step_val):
            if progress_callback:
                progress_callback(msg, step_val)

        update("Preparing directories...", 5)
        self._prepare_directories()
        
        manifest = {
            "version": "1.0",
            "date": self.timestamp,
            "description": description,
            "contents": selection
        }

        # Apps
        if selection.get('apt'):
            update("Backing up APT package list...", 10)
            apt_pkgs = self.scanner.list_apt_packages()
            with open(os.path.join(self.work_dir, "apps/apt_list.txt"), "w") as f:
                f.write("\n".join(apt_pkgs))
        
        if selection.get('flatpak'):
            update("Backing up Flatpak application list...", 15)
            flatpak_pkgs = self.scanner.list_flatpak_packages()
            with open(os.path.join(self.work_dir, "apps/flatpak_list.txt"), "w") as f:
                f.write("\n".join(flatpak_pkgs))

        # Configs (System)
        sys_configs = self.scanner.collect_system_configs()
        if selection.get('sources'):
            update("Backing up APT Sources...", 20)
            for path in sys_configs['sources']:
                dest = os.path.join(self.work_dir, "configs", "sources.list.d")
                if os.path.isdir(path):
                    shutil.copytree(path, dest, dirs_exist_ok=True)
        
        if selection.get('network'):
            update("Backing up Network Connections...", 25)
            for path in sys_configs['network']:
                # Requires sudo usually
                dest = os.path.join(self.work_dir, "configs", "system-connections")
                if os.path.isdir(path):
                    try:
                        shutil.copytree(path, dest, dirs_exist_ok=True)
                    except PermissionError:
                        print(f"Warning: Permission denied copying {path}")

        # Security
        if selection.get('ssh'):
            update("Backing up SSH Keys...", 30)
            for path in sys_configs['ssh']:
                dest = os.path.join(self.work_dir, "security", ".ssh")
                if os.path.isdir(path):
                    shutil.copytree(path, dest, dirs_exist_ok=True)

        if selection.get('gpg'):
            update("Backing up GPG Keys...", 35)
            for path in sys_configs['gpg']:
                dest = os.path.join(self.work_dir, "security", ".gnupg")
                if os.path.isdir(path):
                    shutil.copytree(path, dest, dirs_exist_ok=True)

        # Data (Fonts, Scripts) - Tar them into data/
        data_files = []
        if selection.get('fonts'):
            update("Archiving Fonts...", 40)
            fonts = self.scanner.collect_fonts()['fonts']
            for i, path in enumerate(fonts):
                name = f"fonts_{i}.tar.gz"
                with tarfile.open(os.path.join(self.work_dir, "data", name), "w:gz") as tar:
                    tar.add(path, arcname=os.path.basename(path))
                data_files.append({"type": "fonts", "file": name, "original_path": path})

        if selection.get('scripts'):
            update("Archiving Nautilus Scripts...", 45)
            scripts = self.scanner.collect_scripts()['scripts']
            for i, path in enumerate(scripts):
                name = f"scripts_{i}.tar.gz"
                with tarfile.open(os.path.join(self.work_dir, "data", name), "w:gz") as tar:
                    tar.add(path, arcname=os.path.basename(path))
                data_files.append({"type": "scripts", "file": name, "original_path": path})

        if selection.get('home_folders'):
            total_folders = len(selection['home_folders'])
            for i, path in enumerate(selection['home_folders']):
                folder_name = os.path.basename(path)
                # Calculate progress from 50% to 90% based on folders
                progress = 50 + int((i / total_folders) * 40)
                update(f"Archiving {folder_name}...", progress)
                
                name = f"home_{folder_name}_{i}.tar.gz"
                try:
                    with tarfile.open(os.path.join(self.work_dir, "data", name), "w:gz") as tar:
                        tar.add(path, arcname=folder_name)
                    data_files.append({"type": "home_folder", "file": name, "original_path": path, "folder_name": folder_name})
                except Exception as e:
                    print(f"Error packing {folder_name}: {e}")

        
        manifest['data_files'] = data_files

        # Write Manifest
        update("Writing Manifest...", 92)
        with open(os.path.join(self.work_dir, "manifest.json"), "w") as f:
            json.dump(manifest, f, indent=4)

        # Copy Restore Script
        restore_src = "restore_template.py"
        if os.path.exists(restore_src):
            shutil.copy(restore_src, os.path.join(self.work_dir, "restore.py"))

        # Create Final Package
        update("Creating Final Archive...", 95)
        output_filename = f"migration_backup_{self.timestamp}.tar.gz"
        output_path = os.path.join(self.output_dir, output_filename)
        
        with tarfile.open(output_path, "w:gz") as tar:
            tar.add(self.work_dir, arcname=os.path.basename(self.work_dir))
        
        # Cleanup
        update("Cleaning up...", 98)
        shutil.rmtree(self.work_dir)
        
        # Set permissions 600
        os.chmod(output_path, 0o600)

        # Fix ownership if running as sudo
        sudo_uid = os.environ.get("SUDO_UID")
        sudo_gid = os.environ.get("SUDO_GID")
        if sudo_uid and sudo_gid:
            os.chown(output_path, int(sudo_uid), int(sudo_gid))
        
        update("Done!", 100)
        return output_path
