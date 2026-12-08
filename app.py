"""Punto de entrada: `python app.py` y abre http://127.0.0.1:5050"""
from backend import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5050)
