"""Datos iniciales de la demo (se recargan en cada refresco de página)."""

CATEGORIES = ["Tecnología", "Audio", "Gaming", "Hogar", "Accesorios", "Deportes"]

# Credenciales de prueba de la demo
DEMO_USERS = [
    {"username": "admin", "password": "admin123", "name": "Administrador"},
]

SEED_PRODUCTS = [
    {"name": "Laptop Nebula X15", "category": "Tecnología", "price": 1299.99, "stock": 12,
     "description": "Ultrabook con pantalla OLED 15\" y 32GB de RAM.", "emoji": "💻"},
    {"name": "Auriculares Pulse Pro", "category": "Audio", "price": 199.50, "stock": 34,
     "description": "Cancelación de ruido activa y 40h de batería.", "emoji": "🎧"},
    {"name": "Control Vortex Elite", "category": "Gaming", "price": 89.90, "stock": 3,
     "description": "Gatillos hápticos y perfil personalizable.", "emoji": "🎮"},
    {"name": "Lámpara Aurora RGB", "category": "Hogar", "price": 49.00, "stock": 58,
     "description": "16 millones de colores y control por voz.", "emoji": "💡"},
    {"name": "Smartwatch Orbit 3", "category": "Accesorios", "price": 249.00, "stock": 0,
     "description": "GPS, oxímetro y pantalla AMOLED siempre activa.", "emoji": "⌚"},
    {"name": "Bocina Boom Cube", "category": "Audio", "price": 129.99, "stock": 21,
     "description": "Sonido 360° resistente al agua IPX7.", "emoji": "🔊"},
    {"name": "Teclado Mecánico Flux", "category": "Gaming", "price": 139.00, "stock": 17,
     "description": "Switches hot-swap e iluminación por tecla.", "emoji": "⌨️"},
    {"name": "Bicicleta Strada Carbon", "category": "Deportes", "price": 2150.00, "stock": 4,
     "description": "Cuadro de carbono y grupo de 22 velocidades.", "emoji": "🚴"},
]
