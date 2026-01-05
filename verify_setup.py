import sys
import os

try:
    from src.scanner import Scanner
    from src.backup import BackupManager
    from src.tui import MigrationApp
except ImportError as e:
    print(f"Import Error: {e}")
    sys.exit(1)

print("Imports successful.")

# Test Scanner
try:
    s = Scanner()
    summary = s.get_summary()
    print(f"Scanner Summary: {summary}")
except Exception as e:
    print(f"Scanner Failed: {e}")

# Check restore template
if os.path.exists("restore_template.py"):
    print("restore_template.py found.")
else:
    print("restore_template.py MISSING!")

# Syntax check restore template
import py_compile
try:
    py_compile.compile("restore_template.py", doraise=True)
    print("restore_template.py syntax OK.")
except Exception as e:
    print(f"restore_template.py syntax Error: {e}")

print("Verification complete.")
