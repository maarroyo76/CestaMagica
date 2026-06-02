# Cesta Mágica — E-commerce

Tienda online construida con **Django 5.2** para Comercializadora Cesta Mágica. Soporta catálogo de productos, carrito persistente, gestión de pedidos con pago via **Webpay (Transbank)**, cupones de descuento y panel de administración para staff.

---

## Tabla de contenidos

1. [Stack tecnológico](#stack-tecnológico)
2. [Arquitectura de la aplicación](#arquitectura-de-la-aplicación)
3. [Modelos de datos](#modelos-de-datos)
4. [Módulos (apps)](#módulos-apps)
5. [Flujo de compra](#flujo-de-compra)
6. [Roles y permisos](#roles-y-permisos)
7. [Configuración del entorno](#configuración-del-entorno)
8. [Variables de entorno](#variables-de-entorno)
9. [Instalación local](#instalación-local)
10. [Estructura de directorios](#estructura-de-directorios)
11. [Despliegue en producción](#despliegue-en-producción)

---

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| Framework | Django 5.2 |
| Autenticación | django-allauth 65.3 |
| API REST | Django REST Framework 3.16 |
| Pagos | Transbank SDK 6.0 (Webpay Plus) |
| Archivos estáticos | WhiteNoise 6.8 |
| Generación de PDF | ReportLab 4.4 |
| Imágenes | Pillow 11.1 |
| Carga masiva Excel | openpyxl 3.1 |
| Variables de entorno | python-decouple 3.8 |
| Servidor producción | Gunicorn 23.0 |
| Base de datos dev | SQLite |
| Base de datos prod | PostgreSQL (psycopg2-binary, opcional) |
| Storage prod | AWS S3 (django-storages + boto3, opcional) |

---

## Arquitectura de la aplicación

```
cestamagica_rebuild/
├── config/          # Configuración central de Django (settings, urls, wsgi/asgi)
├── accounts/        # Usuarios, perfiles y direcciones de despacho
├── catalog/         # Productos, categorías, marcas y descuentos generales
├── cart/            # Carrito persistente (DB + sesión anónima)
├── orders/          # Pedidos, pagos Webpay, PDF, gestión staff
├── coupons/         # Cupones de descuento por código
├── templates/       # Plantillas HTML globales
├── static/          # CSS, JS, imágenes estáticas
└── media/           # Imágenes subidas (productos, avatares)
```

Cada app sigue la convención: `models.py` → `services.py` → `views.py` → `urls.py`. La lógica de negocio reside en `services.py`, manteniendo las vistas delgadas.

---

## Modelos de datos

### `accounts`

| Modelo | Descripción |
|---|---|
| `UserProfile` | Extiende el User de Django con `telefono`, `role` (admin/staff/cliente) y `avatar`. Relación OneToOne. |
| `DireccionDespacho` | Dirección postal del usuario. Soporta múltiples direcciones; una puede marcarse como principal. |

### `catalog`

| Modelo | Descripción |
|---|---|
| `Categoria` | Categoría de producto con slug auto-generado. |
| `Marca` | Marca del producto con slug auto-generado. |
| `Producto` | Producto con precio, stock, imagen, `destacado` e integración con descuentos. Expone `precio_final` y `stock_vendible` (reserva 3 unidades). |
| `DescuentoGeneral` | Descuento porcentual aplicable a producto, categoría o marca, con fechas opcionales. |

### `cart`

| Modelo | Descripción |
|---|---|
| `Cart` | Carrito único por usuario autenticado o por `session_key` para anónimos. |
| `CartItem` | Línea de carrito (`Cart` + `Producto` + cantidad). El subtotal usa `precio_final`. |

### `orders`

| Modelo | Descripción |
|---|---|
| `Pedido` | Pedido con UUID como PK, código legible aleatorio, estado (PEND/PAG/PRE/RET/ENT/CAN), método de retiro (retiro/delivery), token Webpay y referencia a cupón. |
| `DetallePedido` | Snapshot del precio al momento de compra (`precio_unitario` inmutable). |

### `coupons`

| Modelo | Descripción |
|---|---|
| `Cupon` | Código de descuento tipo `pct` (porcentaje) o `envio_gratis`, con límite de usos, fecha de expiración y monto mínimo. |
| `UsoCupon` | Registro de qué usuario usó qué cupón en qué pedido. Garantiza un uso por usuario. |

---

## Módulos (apps)

### `accounts`
- Registro e inicio de sesión con **django-allauth** (username o email).
- Verificación de email opcional.
- Gestión de perfil y múltiples **direcciones de despacho**.
- `StaffRequiredMixin` para proteger vistas de gestión.
- Señal `post_save` crea `UserProfile` automáticamente al crear un `User`.
- Envío de emails de bienvenida.

### `catalog`
- Listado, búsqueda y filtrado de productos por categoría y marca.
- Vista de detalle por slug.
- `ProductoManager` con queryset personalizado: `disponibles()`, `destacados()`, `buscar()`.
- Descuentos generales aplicados dinámicamente en `Producto.precio_final`.
- Carga masiva de productos desde Excel (openpyxl).
- Panel de gestión del catálogo para staff.

### `cart`
- Carrito persistente en base de datos.
- `CartService`: `get_or_create_cart`, `agregar`, `actualizar`, `eliminar`, `vaciar`.
- `cart_context` inyecta el carrito en todos los templates via `context_processors`.
- Señal que fusiona el carrito anónimo al iniciar sesión.

### `orders`
- Confirmación de pedido: valida stock, reserva unidades, aplica cupón.
- Integración con **Webpay Plus** (Transbank): `iniciar_pago` → redirige a Transbank → `webpay_retorno`.
- Manejo de pago aprobado, rechazado y cancelado por el usuario.
- Descarga de **PDF del pedido** generado con ReportLab (con logo).
- Historial de pedidos del cliente.
- **Recomprar**: agrega ítems de un pedido anterior al carrito actual.
- Panel de gestión de pedidos para staff con filtros por estado y fecha.
- Cambio de estado de pedido desde el panel.
- Emails transaccionales: confirmación de pedido y pago aprobado.

### `coupons`
- Validación de cupón: activo, no expirado, usos disponibles, monto mínimo, no usado por el mismo usuario.
- Aplicación en checkout: descuenta del total y registra uso.
- `CuponService.validar()` / `CuponService.aplicar()`.

---

## Flujo de compra

```
1. Cliente navega el catálogo
       ↓
2. Agrega productos al carrito (anónimo o autenticado)
       ↓
3. Inicia sesión (si es anónimo, el carrito se fusiona)
       ↓
4. Confirmar pedido (POST /orders/confirmar/)
   - Selecciona retiro en tienda o delivery (+ dirección)
   - Aplica cupón (opcional)
   - Se reserva el stock, se crea el Pedido en estado PEND
   - Se envía email de confirmación
       ↓
5. Resumen del pedido (GET /orders/resumen/<uuid>/)
       ↓
6. Iniciar pago (POST /orders/pago/<uuid>/)
   - Crea transacción en Webpay Plus
   - Redirige al formulario de pago de Transbank
       ↓
7. Webpay retorno (GET /orders/webpay/retorno/)
   - AUTHORIZED → estado PAG, email de pago aprobado
   - Rechazado / Cancelado → restaura stock, estado CAN
       ↓
8. Página de éxito + descarga opcional de PDF
```

---

## Roles y permisos

| Rol | Descripción | Acceso extra |
|---|---|---|
| `cliente` | Usuario registrado | Historial, perfil, direcciones |
| `staff` | Personal de tienda | Panel de pedidos, gestión de catálogo |
| `admin` | Administrador | Todo lo anterior + Django Admin completo |

Los roles se almacenan en `UserProfile.role`. Los permisos reales se gestionan con **Django Groups**. La protección de vistas usa `StaffRequiredMixin` (class-based) o verificación manual del perfil (function-based).

---

## Configuración del entorno

### Webpay (Transbank)

En desarrollo se usan las **credenciales de integración** incluidas por defecto. No requieren configuración adicional.

Para producción se deben obtener credenciales reales de Transbank y configurar:
```
WEBPAY_ENV=production
WEBPAY_COMMERCE_CODE=<codigo_real>
WEBPAY_API_KEY=<api_key_real>
```

---

## Variables de entorno

Copiar `.env` y ajustar los valores. El archivo es leído por `python-decouple`.

| Variable | Descripción | Valor por defecto |
|---|---|---|
| `SECRET_KEY` | Clave secreta de Django | `dev-secret-key-...` |
| `DEBUG` | Modo debug | `True` |
| `ALLOWED_HOSTS` | Hosts permitidos (separados por coma) | `localhost,127.0.0.1` |
| `DJANGO_LOG_LEVEL` | Nivel de logging de Django | `WARNING` |
| `WEBPAY_COMMERCE_CODE` | Código de comercio Transbank | `597055555532` (integración) |
| `WEBPAY_API_KEY` | API key Transbank | `579B532A7...` (integración) |
| `WEBPAY_ENV` | Entorno Transbank (`integration` / `production`) | `integration` |
| `EMAIL_BACKEND` | Backend de email | `console` (dev) |
| `EMAIL_HOST` | Servidor SMTP | `smtp.gmail.com` |
| `EMAIL_PORT` | Puerto SMTP | `587` |
| `EMAIL_USE_TLS` | Usar TLS | `True` |
| `EMAIL_HOST_USER` | Cuenta de email | — |
| `EMAIL_HOST_PASSWORD` | Contraseña / App Password | — |
| `DEFAULT_FROM_EMAIL` | Remitente por defecto | `Cesta Mágica <...>` |

---

## Instalación local

```bash
# 1. Clonar el repositorio
git clone github.com/maarroyo76/CestaMagica
cd CestaMagica

# 2. Crear y activar entorno virtual
python -m venv venv
source venv/bin/activate        # Linux/macOS
# venv\Scripts\activate         # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env .env.local
# Editar .env con los valores necesarios

# 5. Aplicar migraciones
python manage.py migrate

# 6. Crear superusuario
python manage.py createsuperuser

# 7. (Opcional) Cargar datos de prueba
python manage.py loaddata fixtures/initial_data.json

# 8. Iniciar servidor de desarrollo
python manage.py runserver
```

La aplicación queda disponible en `http://localhost:8000`.

El panel de administración de Django está en `http://localhost:8000/admin/`.

---

## Estructura de directorios

```
cestamagica_rebuild/
│
├── config/
│   ├── settings.py          # Configuración central
│   ├── urls.py              # Router principal
│   ├── wsgi.py
│   └── asgi.py
│
├── accounts/
│   ├── models.py            # UserProfile, DireccionDespacho
│   ├── views.py             # Perfil, direcciones
│   ├── forms.py             # DireccionDespachoForm
│   ├── services.py          # Lógica de negocio de usuarios
│   ├── signals.py           # Creación automática de UserProfile
│   ├── emails.py            # Email de bienvenida
│   └── mixins.py            # StaffRequiredMixin
│
├── catalog/
│   ├── models.py            # Producto, Categoria, Marca, DescuentoGeneral
│   ├── views.py             # Listado, detalle, búsqueda, gestión
│   ├── forms.py             # Formularios de producto
│   └── services.py          # Carga masiva Excel
│
├── cart/
│   ├── models.py            # Cart, CartItem
│   ├── services.py          # CartService
│   ├── context_processors.py
│   └── signals.py           # Fusión de carrito anónimo al login
│
├── orders/
│   ├── models.py            # Pedido, DetallePedido
│   ├── views.py             # Checkout, Webpay, PDF, gestión staff
│   ├── services.py          # OrderService
│   ├── emails.py            # Confirmación y pago aprobado
│   └── utils.py             # Generación de PDF con ReportLab
│
├── coupons/
│   ├── models.py            # Cupon, UsoCupon
│   ├── views.py             # Validación AJAX de cupón
│   └── services.py          # CuponService
│
├── templates/
│   └── base.html            # Layout base
│
├── static/                  # Archivos estáticos
├── media/                   # Archivos subidos
├── requirements.txt
├── manage.py
└── .env                     # Variables de entorno (no commitear en prod)
```

---

## Despliegue en producción

1. **Base de datos**: Cambiar a PostgreSQL descomentando `psycopg2-binary` en `requirements.txt` y configurando `DATABASES` en `settings.py`.

2. **Storage de medios**: Descomentar `django-storages` y `boto3` para usar AWS S3.

3. **Variables críticas**:
   ```
   SECRET_KEY=<clave-generada-aleatoriamente>
   DEBUG=False
   ALLOWED_HOSTS=tudominio.cl,www.tudominio.cl
   WEBPAY_ENV=production
   EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
   ```

4. **Archivos estáticos**:
   ```bash
   python manage.py collectstatic
   ```

5. **Servidor**: Usar Gunicorn detrás de Nginx.
   ```bash
   gunicorn config.wsgi:application --bind 0.0.0.0:8000
   ```

6. **Seguridad**: Con `DEBUG=False`, Django activa automáticamente HTTPS redirect, HSTS (1 año), cookies seguras y cabeceras defensivas (configuradas en `settings.py`).

> **Advertencia**: Nunca commitear el archivo `.env` con credenciales reales a un repositorio. Agregar `.env` a `.gitignore`.
