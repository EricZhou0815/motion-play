import os
import sys

# Ensure local src/ is searched first to avoid site-packages collisions
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

if __name__ == "__main__":
    from main import main
    main()

