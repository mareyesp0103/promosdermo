# Promociones PDV

Guía móvil de promociones mensuales para el equipo de impulso en punto de venta. Permite buscar productos por código o nombre, ver la mecánica, la vigencia y la cadena de cada promoción, y priorizar por venta y por laboratorio, con vistas para Todas, Medicity y Económicas.

La app está protegida con contraseña: los datos van cifrados dentro de `index.html` (AES-256) y solo se muestran después de ingresar la clave. **La contraseña no se guarda en este repositorio.** Compártela con el equipo por un canal distinto al enlace.

## Contenido

| Archivo | Qué es |
|---|---|
| `index.html` | La app publicada, con los datos del mes cifrados. Es lo único que ve el equipo. |
| `robots.txt` | Pide a los buscadores que no indexen el sitio. |
| `herramientas/` | Scripts para generar el `index.html` de cada mes a partir del Excel. |
| `herramientas/plantilla/` | Diseño de la app y logos (sin datos). |

## Publicar con GitHub Pages

1. Sube el contenido de esta carpeta a un repositorio (botón **Add file → Upload files** en GitHub, o con `git`).
2. En el repositorio, ve a **Settings → Pages**.
3. En **Build and deployment**, elige **Deploy from a branch**, rama `main` y carpeta `/ (root)`. Guarda.
4. En uno o dos minutos el enlace aparece en esa misma página, con la forma `https://USUARIO.github.io/NOMBRE-DEL-REPO/`.

Cada vez que se reemplaza `index.html` en la rama `main`, el enlace muestra la versión nueva y la contraseña anterior deja de funcionar.

## Actualizar cada mes

Requiere Python 3.10 o superior.

```bash
pip install -r herramientas/requirements.txt
python herramientas/actualizar.py "C:/ruta/al/Excel_FEBRERO_2027.xlsx" --anio 2027 --mes 2 --clave "NuevaClave"
```

Esto reemplaza `index.html` en la raíz. Luego súbelo a GitHub (o haz commit y push).

Reglas importantes:

- **Nunca subas el Excel ni un archivo `data.json` al repositorio.** El `.gitignore` los bloquea si usas `git`, pero al subir por la web hay que cuidarlo a mano.
- No escribas la contraseña en el README, en los mensajes de commit ni en ningún archivo del repositorio.
- Usa una clave nueva cada mes, y que sea larga: una frase de tres o cuatro palabras es más segura que una palabra con números.

## Cómo lee el Excel

- **Cadena:** `TODAS` y `ECO-MEDI` aplican a Medicity y Económicas; `MEDICITY`/`MEDI` solo a Medicity; `ECONÓMICAS` solo a Económicas.
- **Mecánica:** valores menores a 1 son porcentaje de descuento (0.30 = 30 %). Valores mayores a 1 se leen como precio especial, salvo que superen el PVP, en cuyo caso se leen como porcentaje (35 = 35 %).
- **Prioridad de productos:** venta de 3 meses de la cadena elegida. A = primer 50 % de la venta acumulada, B = hasta 80 %, C = resto, "Sin histórico" = sin venta.
- **Prioridad de laboratorios:** 1 = hasta 60 % de la venta acumulada, 2 = hasta 85 %, 3 = resto.
- Campañas y vigencias con nombres parecidos se unifican (por ejemplo, "SKIN CARE DAY", "SKINCARE DAYS" → Skin Care Days). Las filas duplicadas exactas se descartan.
