"""Put every claim back to waiting: uv run -m backend.reset"""

from backend.database import reset

if __name__ == "__main__":
    reset()
    print("Every claim is waiting.")
