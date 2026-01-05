import shutil
import os
import subprocess
import glob
from typing import List, Dict

class Scanner:
    def __init__(self):
        self.home_path = self._get_real_home()

    def _get_real_home(self):
        sudo_user = os.environ.get("SUDO_USER")
        if sudo_user:
            return os.path.expanduser(f"~{sudo_user}")
        return os.path.expanduser("~")

    def list_apt_packages(self) -> List[str]:
        """List manually installed APT packages."""
        try:
            # comm -23 <(apt-mark showmanual | sort -u) <(gzip -dc /var/log/installer/initial-status.gz | sed -n 's/^Package: //p' | sort -u)
            # Simplified: just apt-mark showmanual for now, filtering can be complex without installer logs
            result = subprocess.run(['apt-mark', 'showmanual'], capture_output=True, text=True)
            return result.stdout.splitlines()
        except FileNotFoundError:
            return []

    def list_flatpak_packages(self) -> List[str]:
        """List installed Flatpak applications."""
        try:
            result = subprocess.run(['flatpak', 'list', '--app', '--columns=application'], capture_output=True, text=True)
            return result.stdout.splitlines()
        except FileNotFoundError:
            return []

    def collect_fonts(self) -> Dict[str, List[str]]:
        """Collect paths to user fonts."""
        paths = []
        home = self._get_real_home()
        user_fonts = os.path.join(home, ".local/share/fonts")
        if os.path.exists(user_fonts):
            paths.append(user_fonts)
        
        # /usr/local/share/fonts is system wide, we might want to backup it too if user added there
        # but usually migration focus on user data. PRD says /usr/local/share/fonts too.
        if os.path.exists("/usr/local/share/fonts"):
            paths.append("/usr/local/share/fonts")
            
        return {"fonts": paths}

    def collect_scripts(self) -> Dict[str, List[str]]:
        """Collect Nautilus scripts."""
        home = self._get_real_home()
        path = os.path.join(home, ".local/share/nautilus/scripts")
        if os.path.exists(path):
            return {"scripts": [path]}
        return {"scripts": []}

    def collect_system_configs(self) -> Dict[str, List[str]]:
        """Collect system configurations."""
        configs = {
            "sources": [],
            "network": [],
            "ssh": [],
            "gpg": []
        }
        
        # APT Sources
        if os.path.exists("/etc/apt/sources.list.d"):
            configs["sources"].append("/etc/apt/sources.list.d")
        
        # Network Connections
        if os.path.exists("/etc/NetworkManager/system-connections"):
            configs["network"].append("/etc/NetworkManager/system-connections")
            
        # SSH
        home = self._get_real_home()
        ssh_dir = os.path.join(home, ".ssh")
        if os.path.exists(ssh_dir):
            configs["ssh"].append(ssh_dir)
            
        # GPG
        gpg_dir = os.path.join(home, ".gnupg")
        if os.path.exists(gpg_dir):
            configs["gpg"].append(gpg_dir)
            
        return configs

    def list_home_folders(self) -> List[str]:
        """List visible directories in user home."""
        home = self._get_real_home()
        folders = []
        try:
            for item in os.listdir(home):
                path = os.path.join(home, item)
                if os.path.isdir(path) and not item.startswith("."):
                    folders.append(path)
        except Exception:
            pass
        return sorted(folders)

        return sorted(folders)

    def _get_size(self, path: str) -> int:
        """Calculate size of a directory or file in bytes."""
        total = 0
        try:
            if os.path.isfile(path):
                return os.path.getsize(path)
            for dirpath, dirnames, filenames in os.walk(path):
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    # skip if it is symbolic link
                    if not os.path.islink(fp):
                        total += os.path.getsize(fp)
        except Exception:
            pass
        return total

    def get_summary(self) -> Dict:
        """Return a summary of items found with counts and sizes."""
        # Calculate sizes
        fonts = self.collect_fonts()["fonts"]
        fonts_size = sum(self._get_size(p) for p in fonts)
        
        scripts = self.collect_scripts()["scripts"]
        scripts_size = sum(self._get_size(p) for p in scripts)
        
        sys_configs = self.collect_system_configs()
        
        # Breakdown configs
        config_stats = {}
        for key, paths in sys_configs.items():
            config_stats[key] = {
                "count": len(paths),
                "size": sum(self._get_size(p) for p in paths)
            }

        home_folders = self.list_home_folders()
        home_size = sum(self._get_size(p) for p in home_folders)

        return {
            "apt": {"count": len(self.list_apt_packages()), "size": 0},
            "flatpak": {"count": len(self.list_flatpak_packages()), "size": 0},
            "fonts": {"count": len(fonts), "size": fonts_size},
            "scripts": {"count": len(scripts), "size": scripts_size},
            "sys_configs": config_stats,
            "home_folders": {"count": len(home_folders), "size": home_size}
        }

    def get_home_folder_stats(self) -> List[Dict]:
        """Return detailed stats for each home folder."""
        stats = []
        for path in self.list_home_folders():
            size = self._get_size(path)
            stats.append({
                "path": path,
                "name": os.path.basename(path),
                "size": size
            })
        return stats

    def get_home_folder_stats(self) -> List[Dict]:
        """Return detailed stats for each home folder."""
        stats = []
        for path in self.list_home_folders():
            size = self._get_size(path)
            stats.append({
                "path": path,
                "name": os.path.basename(path),
                "size": size
            })
        return stats
