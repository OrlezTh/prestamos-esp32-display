# Prestamos-Esp32

Sistema de gestión de préstamos con tres partes: una **API REST** (FastAPI + SQLite), un **panel web** para cargar y consultar préstamos, y un **ESP32 con pantalla OLED** que muestra el resumen en tiempo real.

```
Panel web ──► API FastAPI + SQLite ◄── ESP32 + OLED (GET /resumen cada 30 s)
```

## Qué muestra el display

- Cantidad de préstamos activos y vencidos
- Total prestado pendiente de cobro
- Próximo vencimiento (cliente y fecha)

## Estructura

```
backend/    API (FastAPI), requirements.txt, Dockerfile
web/        Panel web (HTML/CSS/JS, sin dependencias)
firmware/   Sketch de Arduino para el ESP32
docs/       Esquema de conexión
```

## Cómo correrlo

### Con Docker

```bash
docker compose up --build
```

Panel en <http://localhost:8000>, documentación interactiva de la API en <http://localhost:8000/docs>. Los datos se guardan en un volumen y sobreviven a los reinicios.

### Sin Docker

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r backend/requirements.txt
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

`--host 0.0.0.0` es necesario para que el ESP32 pueda alcanzar la API desde la red local.

## Firmware (ESP32)

1. Instalá en el Arduino IDE el soporte de placas ESP32 y las librerías **Adafruit SSD1306**, **Adafruit GFX** y **ArduinoJson (v7)**.
2. En `firmware/prestamos_display/`, copiá `secrets.example.h` como `secrets.h` y completá WiFi y la IP de tu PC.
3. Conectá el display según [`docs/conexion.md`](docs/conexion.md).
4. Seleccioná "ESP32 Dev Module", compilá y subí.

## Endpoints

| Método | Ruta                       | Descripción                          |
|--------|----------------------------|--------------------------------------|
| GET    | `/prestamos`               | Lista los préstamos                  |
| POST   | `/prestamos`               | Crea un préstamo                     |
| PUT    | `/prestamos/{id}`          | Edita un préstamo                    |
| PATCH  | `/prestamos/{id}/pagar`    | Marca un préstamo como pagado        |
| DELETE | `/prestamos/{id}`          | Elimina un préstamo                  |
| GET    | `/resumen`                 | Resumen que consume el ESP32         |

Ejemplo de `POST /prestamos`:

```json
{ "cliente": "Juan Pérez", "monto": 50000, "vencimiento": "2026-12-15" }
```

## Stack

Python · FastAPI · SQLite · Docker · HTML/CSS/JavaScript · C++ (Arduino) · ESP32

## Próximos pasos

- Autenticación para la API
- Tests automatizados
- Aviso físico (LED/buzzer) para préstamos vencidos
