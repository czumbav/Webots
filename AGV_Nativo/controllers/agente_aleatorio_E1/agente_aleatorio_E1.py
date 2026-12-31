"""Controlador E1 del almacén. Iniciar desde el campo controller del robot."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "motor"))
from operador import ejecutar

if __name__ == "__main__":
    ejecutar("E1")
