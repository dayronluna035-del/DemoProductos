# DemoProductos · Nova Store

CRUD de productos con login. Backend en **Python (Flask)** con arquitectura orientada a objetos y frontend en **HTML + CSS + JavaScript (clases ES6)**, sin frameworks.

> Los datos viven **solo en memoria**: al refrescar la página el inventario vuelve a los productos iniciales.

## Ejecutar en macOS

Requisitos: Python 3.9 o superior (`python3 --version`).

```bash
cd DemoProductos
python3 -m venv .venv              # crea el entorno virtual (solo la primera vez)
source .venv/bin/activate          # actívalo
pip install -r requirements.txt    # instala Flask (solo la primera vez)
python app.py                      # arranca el servidor
```

Abre **http://127.0.0.1:5050** en el navegador.

Credenciales de la demo: usuario `admin`, contraseña `admin123`.

Para detener el servidor pulsa `Ctrl + C` en la terminal.

## Estructura

```
app.py                   # punto de entrada
backend/
  __init__.py            # DemoProductosApp: ensambla dependencias y crea Flask
  models.py              # Entidades: User, Product (dataclasses)
  repositories.py        # ProductRepository (abstracto) + InMemoryProductRepository, InMemoryUserRepository
  validators.py          # ProductValidator
  services.py            # AuthService, SessionManager, UserSession, ProductService
  exceptions.py          # AppError -> ValidationError, NotFoundError, AuthenticationError
  api.py                 # BaseController -> AuthController, ProductController
  seed.py                # usuarios demo, categorías y productos iniciales
templates/index.html     # vistas de login y panel
static/css/styles.css    # diseño (glassmorphism, gradientes, animaciones)
static/js/app.js         # App, ApiClient, ProductStore, vistas y componentes
```

## API

| Método | Ruta                    | Descripción                          |
|--------|-------------------------|--------------------------------------|
| POST   | `/api/login`            | Devuelve un token                    |
| POST   | `/api/logout`           | Cierra la sesión                     |
| GET    | `/api/me`               | Usuario de la sesión                 |
| GET    | `/api/categories`       | Categorías disponibles               |
| GET    | `/api/products`         | Lista productos                      |
| POST   | `/api/products`         | Crea un producto                     |
| PUT    | `/api/products/<id>`    | Actualiza un producto                |
| DELETE | `/api/products/<id>`    | Elimina un producto                  |
| POST   | `/api/products/reset`   | Restaura los productos iniciales     |

Las rutas de productos requieren la cabecera `Authorization: Bearer <token>`.
