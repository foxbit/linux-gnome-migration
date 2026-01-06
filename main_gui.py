import sys
from src.gui import GnomeMigrationApp

if __name__ == "__main__":
    app = GnomeMigrationApp()
    app.exit_status = app.run(sys.argv)
    sys.exit(app.exit_status)

