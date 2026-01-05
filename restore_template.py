#!/usr/bin/env python3
import os
import sys
import json
import shutil
import subprocess
import tarfile
from pathlib import Path

def run_command(cmd, shell=False):
    print(f"Running: {' '.join(cmd) if not shell else cmd}")
    try:
        subprocess.run(cmd, shell=shell, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {e}")

def restore():
    print("Starting restoration process...")
    
    if os.geteuid() != 0:
        print("This script must be run as root (sudo).")
        sys.exit(1)

    # Assume we are inside the extracted backup directory
    base_dir = os.path.dirname(os.path.abspath(__file__))
    manifest_path = os.path.join(base_dir, "manifest.json")
    
    if not os.path.exists(manifest_path):
        print("manifest.json not found!")
        sys.exit(1)
        
    with open(manifest_path, "r") as f:
        manifest = json.load(f)
        
    user_home = os.environ.get("SUDO_USER")
    if user_home:
        user_home = os.path.expanduser(f"~{user_home}")
    else:
        # Fallback if not running via sudo (unlikely due to check above) or root login
        user_home = "/root" 
        
    real_uid = int(os.environ.get("SUDO_UID", 0))
    real_gid = int(os.environ.get("SUDO_GID", 0))

    print(f"Restoring for user home: {user_home}")

    steps = manifest.get("contents", {})

    # 1. Network
    if steps.get("network"):
        print("Restoring Network Connections...")
        net_src = os.path.join(base_dir, "configs", "system-connections")
        if os.path.exists(net_src):
            dest = "/etc/NetworkManager/system-connections/"
            run_command(["cp", "-R", net_src + "/.", dest], shell=True)
            run_command(["chmod", "-R", "600", dest])
            run_command(["systemctl", "restart", "NetworkManager"])

    # 2. Repositores & Sources
    if steps.get("sources"):
        print("Restoring APT Sources...")
        src_dir = os.path.join(base_dir, "configs", "sources.list.d")
        if os.path.exists(src_dir):
            run_command(["cp", "-R", src_dir + "/.", "/etc/apt/sources.list.d/"], shell=True)
            run_command(["apt", "update"])

    # 3. Software
    if steps.get("apt"):
        apt_list = os.path.join(base_dir, "apps", "apt_list.txt")
        if os.path.exists(apt_list):
            print("Installing APT packages...")
            with open(apt_list, "r") as f:
                pkgs = [p.strip() for p in f.read().splitlines() if p.strip()]
            if pkgs:
                # Install in batches or all at once
                cmd = ["apt", "install", "-y"] + pkgs
                run_command(cmd)

    if steps.get("flatpak"):
        flatpak_list = os.path.join(base_dir, "apps", "flatpak_list.txt")
        if os.path.exists(flatpak_list):
            print("Installing Flatpak packages...")
            with open(flatpak_list, "r") as f:
                pkgs = [p.strip() for p in f.read().splitlines() if p.strip()]
            for pkg in pkgs:
                run_command(["flatpak", "install", "-y", pkg])

    # 4. Files
    data_files = manifest.get("data_files", [])
    for item in data_files:
        print(f"Restoring {item['type']}...")
        archive_path = os.path.join(base_dir, "data", item['file'])
        
        # Decide destination based on type
        if item['type'] == 'fonts':
            # Restore to user fonts
            dest = os.path.join(user_home, ".local/share/fonts")
        elif item['type'] == 'scripts':
            dest = os.path.join(user_home, ".local/share/nautilus/scripts")
        elif item['type'] == 'home_folder':
            # Restore to home
            dest = user_home
        else:
            continue
            
        os.makedirs(dest, exist_ok=True)
        # Extract
        with tarfile.open(archive_path, "r:gz") as tar:
            tar.extractall(path=dest)
            
        # Fix permissions
        run_command(["chown", "-R", f"{real_uid}:{real_gid}", dest])

    # 5. Security (SSH/GPG)
    if steps.get("ssh"):
        print("Restoring SSH keys...")
        ssh_src = os.path.join(base_dir, "security", ".ssh")
        if os.path.exists(ssh_src):
            dest = os.path.join(user_home, ".ssh")
            if os.path.exists(dest):
                shutil.rmtree(dest)
            shutil.copytree(ssh_src, dest)
            run_command(["chown", "-R", f"{real_uid}:{real_gid}", dest])
            run_command(["chmod", "700", dest])
            run_command(["chmod", "600", os.path.join(dest, "id_rsa")]) # Rough heuristic, maybe iterate files

    if steps.get("gpg"):
        print("Restoring GPG keys...")
        gpg_src = os.path.join(base_dir, "security", ".gnupg")
        if os.path.exists(gpg_src):
            dest = os.path.join(user_home, ".gnupg")
            if os.path.exists(dest):
                shutil.rmtree(dest)
            shutil.copytree(gpg_src, dest)
            run_command(["chown", "-R", f"{real_uid}:{real_gid}", dest])
            run_command(["chmod", "700", dest])

    print("Restoration Complete!")

if __name__ == "__main__":
    try:
        restore()
    except Exception as e:
        print(f"Restore failed: {e}")
        sys.exit(1)
