# -*- coding: utf-8 -*-
"""Interfaz web (Flask) para el juego RPSLS.

Reutiliza EXACTAMENTE las mismas clases OOP del entregable
(Sarmiento_Criz_MBD107_U4_Juego.py): ReglasJuego, JugadorMaquina, JugadorWeb y
Juego. El servidor solo traduce las peticiones HTTP a llamadas sobre esos
objetos; toda la lógica del juego vive en las clases, no aquí.

Ejecutar:
    pip install flask pandas openpyxl matplotlib
    python app.py
    -> abrir http://127.0.0.1:5000
"""
from __future__ import annotations

import importlib.util
import os
import uuid

from flask import (Flask, jsonify, render_template, request,
                   send_from_directory, session)

# --- Importa las clases desde el archivo entregable (nombre con acentos/guiones)
_RUTA = os.path.join(os.path.dirname(__file__),
                     'Sarmiento_Criz_MBD107_U4_Juego.py')
_spec = importlib.util.spec_from_file_location('juego_rpsls', _RUTA)
juego_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(juego_mod)

ReglasJuego = juego_mod.ReglasJuego
JugadorMaquina = juego_mod.JugadorMaquina
JugadorWeb = juego_mod.JugadorWeb
Juego = juego_mod.Juego

app = Flask(__name__)
app.secret_key = 'rpsls-uapa-mbd107'

DATOS = os.path.join(os.path.dirname(__file__), 'datos')
os.makedirs(DATOS, exist_ok=True)

# Partidas activas en memoria, indexadas por token de sesión del navegador.
PARTIDAS: dict[str, Juego] = {}


def _partida_actual() -> Juego | None:
    """Devuelve la partida asociada a la sesión del navegador, si existe."""
    token = session.get('token')
    return PARTIDAS.get(token) if token else None


def _carpeta_partida() -> str:
    """Carpeta de datos (CSV/Excel/gráfico) de la partida en curso."""
    ruta = os.path.join(DATOS, session['token'])
    os.makedirs(ruta, exist_ok=True)
    return ruta


@app.route('/')
def index():
    """Sirve la interfaz del juego."""
    return render_template('index.html', opciones=ReglasJuego.OPCIONES)


@app.route('/api/nueva', methods=['POST'])
def nueva():
    """Crea una nueva partida con las mismas clases OOP."""
    datos = request.get_json(silent=True) or {}
    nombre = (datos.get('nombre') or 'Jugador').strip()[:20]
    max_rondas = datos.get('max_rondas')  # None = ilimitado (mejora 1)

    token = uuid.uuid4().hex
    session['token'] = token
    PARTIDAS[token] = Juego(JugadorWeb(nombre), JugadorMaquina('Máquina'),
                            ReglasJuego())

    return jsonify({
        'ok': True,
        'nombre': nombre,
        'max_rondas': max_rondas,
        'opciones': ReglasJuego.OPCIONES,
    })


@app.route('/api/jugar', methods=['POST'])
def jugar():
    """Juega una ronda: fija la elección del jugador web y delega en Juego."""
    partida = _partida_actual()
    if partida is None:
        return jsonify({'ok': False, 'error': 'No hay partida activa.'}), 400

    eleccion = (request.get_json(silent=True) or {}).get('eleccion', '')
    try:
        # El setter valida la elección contra las opciones (encapsulación).
        partida.jugador.eleccion = eleccion
    except ValueError as err:
        return jsonify({'ok': False, 'error': str(err)}), 400

    registro = partida.jugar_ronda()  # polimorfismo: elegir() de humano y máquina
    return jsonify({
        'ok': True,
        'ronda': registro,
        'puntaje_jugador': partida.jugador.puntuacion,
        'puntaje_maquina': partida.maquina.puntuacion,
        'nombre_jugador': partida.jugador.nombre,
    })


@app.route('/api/resumen')
def resumen():
    """Guarda el historial con pandas y devuelve el análisis estadístico."""
    partida = _partida_actual()
    if partida is None or not partida.historial:
        return jsonify({'ok': False, 'error': 'No hay rondas para analizar.'}), 400

    carpeta = _carpeta_partida()
    csv = os.path.join(carpeta, 'historial.csv')
    partida.guardar_historial(csv, acumular=False)
    stats = partida.analizar_resultados(csv, exportar_excel=True, graficar=True)
    # Los archivos de mejora se generan en el cwd; los movemos junto al CSV.
    for f in ('resumen.xlsx', 'opciones_jugador.png'):
        if os.path.exists(f):
            os.replace(f, os.path.join(carpeta, f))
    return jsonify({'ok': True, 'stats': stats})


@app.route('/descargar/<archivo>')
def descargar(archivo: str):
    """Descarga el CSV, el Excel o el gráfico generados por la partida."""
    permitidos = {
        'csv': 'historial.csv',
        'excel': 'resumen.xlsx',
        'grafico': 'opciones_jugador.png',
    }
    nombre = permitidos.get(archivo)
    if not nombre or 'token' not in session:
        return 'Archivo no disponible', 404
    carpeta = os.path.join(DATOS, session['token'])
    return send_from_directory(carpeta, nombre, as_attachment=(archivo != 'grafico'))


if __name__ == '__main__':
    app.run(debug=True, port=5050)
