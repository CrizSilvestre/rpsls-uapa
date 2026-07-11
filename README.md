# Piedra · Papel · Tijeras · Lagarto · Spock (RPSLS) — POO

Proyecto de la Unidad IV · MBD-107 (Programación en Python). Transforma el juego
procedimental de 3 opciones en una solución orientada a objetos de 5 opciones,
con registro y análisis de datos con **pandas** y una **interfaz web** en HTML/CSS.

![Interfaz web del juego](docs/captura.png)

*La elección de la máquina se muestra como una ruleta giratoria que frena al elegir; el resultado lo decide el servidor al azar.*

## Estructura

| Archivo | Descripción |
|---|---|
| `Sarmiento_Criz_MBD107_U4_Juego.py` | Núcleo POO: 5 clases, `REGLAS` (dict anidado), pandas, 25 pruebas, 5 mejoras. Entregable oficial. |
| `app.py` | Servidor Flask que reutiliza las clases del núcleo. |
| `templates/index.html`, `static/style.css`, `static/app.js` | Interfaz web visual. |
| `generar_diagramas.py` | Genera `diagrama_clases.png` y `diagrama_secuencia.png` (offline). |
| `requirements.txt` | Dependencias. |

## Instalación

```bash
pip install -r requirements.txt
```

## Uso

**Interfaz web (recomendada):**
```bash
python app.py
# abrir http://127.0.0.1:5050
```

**Consola:**
```bash
python Sarmiento_Criz_MBD107_U4_Juego.py
```

**Solo pruebas (25 casos + entradas inválidas):**
```bash
python Sarmiento_Criz_MBD107_U4_Juego.py --test
```

**Regenerar diagramas UML:**
```bash
python generar_diagramas.py
```

## Diseño OOP

![Diagrama de clases UML](diagrama_clases.png)

- **`ReglasJuego`** — opciones válidas y `REGLAS` como diccionario anidado; una
  sola `determinar_resultado()` resuelve las 10 combinaciones sin cadenas de `if/elif`.
- **`Jugador`** (base) → **`JugadorHumano`**, **`JugadorMaquina`**, **`JugadorWeb`**
  (herencia). Cada uno implementa `elegir()` de forma distinta → **polimorfismo**.
- **`Juego`** — **compone** un jugador, una máquina y unas reglas; coordina rondas,
  historial (CSV con 8 campos), análisis con pandas y las mejoras.

## Mejoras implementadas (5)

1. Número de rondas configurable (al mejor de N).
2. Abreviaturas inequívocas (`p`, `pa`, `t`, `l`, `s`) en consola.
3. Estadísticas históricas: el CSV acumula partidas en vez de sobrescribir.
4. Exportación del resumen a Excel (`resumen.xlsx`).
5. Gráfico de barras de las opciones más usadas (`opciones_jugador.png`).
