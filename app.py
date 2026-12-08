"""Punto de entrada: `python app.py` y abre http://127.0.0.1:5050

El modo debug solo se activa explícitamente con FLASK_DEBUG=1, porque el
depurador de Werkzeug permite ejecutar código desde el navegador.
"""
import os

from backend import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", port=5050)
