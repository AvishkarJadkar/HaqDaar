import os
import sys
# Ensure imports work from project root
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.state import UserProfile

def test_imports():
    """Sanity check to make sure project structure is wired correctly."""
    print("Imports successful!")
    
if __name__ == "__main__":
    test_imports()
