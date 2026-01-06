import sys
import json
import argparse
from src.backup import BackupManager

def main():
    parser = argparse.ArgumentParser(description="Gnome Migration Backup Worker")
    parser.add_argument("--output", required=True, help="Output directory for backup")
    parser.add_argument("--selection", required=True, help="JSON string of selection manifest")
    
    args = parser.parse_args()
    
    output_dir = args.output
    try:
        selection = json.loads(args.selection)
    except json.JSONDecodeError:
        print(json.dumps({"error": "Invalid JSON selection"}))
        sys.exit(1)
        
    def progress_callback(msg, val):
        # Print JSON progress to stdout for the GUI to parse
        print(json.dumps({"progress": val, "message": msg}), flush=True)
        
    manager = BackupManager(output_dir)
    try:
        result_path = manager.perform_backup(selection, progress_callback=progress_callback)
        print(json.dumps({"status": "success", "path": result_path}), flush=True)
    except Exception as e:
        print(json.dumps({"status": "error", "message": str(e)}), flush=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
