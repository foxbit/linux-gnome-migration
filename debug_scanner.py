import os
import sys

# Mocking the _get_real_home logic
sudo_user = os.environ.get("SUDO_USER")
print(f"SUDO_USER: {sudo_user}")
if sudo_user:
    home = os.path.expanduser(f"~{sudo_user}")
else:
    home = os.path.expanduser("~")

print(f"Calculated Home: {home}")

if os.path.exists(home):
    print(f"Contents of {home}:")
    try:
        for item in os.listdir(home):
            path = os.path.join(home, item)
            is_dir = os.path.isdir(path)
            is_hidden = item.startswith(".")
            print(f" - {item}: Dir={is_dir}, Hidden={is_hidden}")
    except Exception as e:
        print(f"Error listing home: {e}")
else:
    print(f"Home directory {home} does not exist!")
