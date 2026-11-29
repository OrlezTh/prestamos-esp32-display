# Conexión del display OLED al ESP32

Módulo: OLED 0,96" SSD1306, 128x64, interfaz I2C (4 pines).

| OLED | ESP32 (DevKit) |
|------|----------------|
| VCC  | 3V3            |
| GND  | GND            |
| SDA  | GPIO 21        |
| SCL  | GPIO 22        |

- La dirección I2C más común es `0x3C`. Si la pantalla no enciende, cambiá `OLED_ADDR` a `0x3D` en el firmware.
- Si tu placa usa otros pines I2C, cambiá `PIN_SDA` y `PIN_SCL`.
- La PC (con la API) y el ESP32 tienen que estar en la misma red WiFi.
- Si Windows bloquea la conexión, permití el puerto 8000 en el Firewall (red privada).

> Sumá acá una foto del montaje y un GIF del display actualizándose.
