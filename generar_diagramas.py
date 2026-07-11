# -*- coding: utf-8 -*-
"""Genera los diagramas UML (clases y secuencia) como PNG, sin dependencias
externas ni servicios en línea: solo matplotlib. Ejecutar: python generar_diagramas.py
"""
from __future__ import annotations

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, PathPatch, Polygon, Rectangle
from matplotlib.path import Path

AZUL = '#1F3864'
NARANJA = '#E87722'
CLARO = '#F4F7FC'
BORDE = '#33496f'


def clase(ax, x, y, w, titulo, atributos, metodos):
    """Dibuja una caja de clase UML con 3 compartimentos."""
    h_tit = 0.5
    h_at = 0.34 * max(len(atributos), 1)
    h_me = 0.34 * max(len(metodos), 1)
    h = h_tit + h_at + h_me
    top = y
    # Cuerpo
    ax.add_patch(Rectangle((x, top - h), w, h, facecolor=CLARO,
                           edgecolor=BORDE, linewidth=1.4, zorder=2))
    # Título
    ax.add_patch(Rectangle((x, top - h_tit), w, h_tit, facecolor=AZUL,
                           edgecolor=BORDE, linewidth=1.4, zorder=3))
    ax.text(x + w / 2, top - h_tit / 2, titulo, color='white', ha='center',
            va='center', fontsize=10.5, fontweight='bold', zorder=4)
    # Atributos
    ya = top - h_tit
    ax.plot([x, x + w], [ya - h_at, ya - h_at], color=BORDE, lw=1)
    for i, a in enumerate(atributos):
        ax.text(x + 0.12, ya - 0.22 - i * 0.34, a, ha='left', va='center',
                fontsize=8.2, family='monospace', color='#12305a', zorder=4)
    # Métodos
    ym = ya - h_at
    for i, m in enumerate(metodos):
        ax.text(x + 0.12, ym - 0.22 - i * 0.34, m, ha='left', va='center',
                fontsize=8.2, family='monospace', color='#7a3d00', zorder=4)
    return {'x': x, 'y': top, 'w': w, 'h': h, 'cx': x + w / 2, 'bottom': top - h}


def herencia(ax, hijo, padre):
    """Flecha de herencia: hijo -> padre con triángulo hueco."""
    x0, y0 = hijo['cx'], hijo['y']
    x1, y1 = padre['cx'], padre['bottom']
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle='-', color=AZUL, lw=1.3))
    tri = Polygon([[x1 - 0.13, y1 - 0.22], [x1 + 0.13, y1 - 0.22], [x1, y1]],
                  closed=True, facecolor='white', edgecolor=AZUL, lw=1.3, zorder=5)
    ax.add_patch(tri)


def composicion(ax, puntos, etiqueta, lbl_xy):
    """Línea de composición ortogonal con diamante en el primer punto ('todo').

    Args:
        puntos: lista de (x, y) waypoints; puntos[0] es el lado del 'todo'.
        etiqueta: texto de la relación.
        lbl_xy: (x, y) donde colocar la etiqueta.
    """
    xs = [p[0] for p in puntos]
    ys = [p[1] for p in puntos]
    ax.plot(xs, ys, color=NARANJA, lw=1.3, zorder=4,
            solid_capstyle='round')
    # Diamante relleno en el extremo del 'todo'.
    x0, y0 = puntos[0]
    x1, y1 = puntos[1]
    import math
    ang = math.atan2(y1 - y0, x1 - x0)
    d = 0.17
    cx, cy = x0 + math.cos(ang) * d, y0 + math.sin(ang) * d
    px, py = -math.sin(ang) * d * 0.6, math.cos(ang) * d * 0.6
    dia = Polygon([[x0, y0], [cx + px, cy + py], [x0 + math.cos(ang) * 2 * d,
                   y0 + math.sin(ang) * 2 * d], [cx - px, cy - py]],
                  closed=True, facecolor=NARANJA, edgecolor=NARANJA, zorder=5)
    ax.add_patch(dia)
    ax.text(lbl_xy[0], lbl_xy[1], etiqueta, fontsize=7.8, color=NARANJA,
            style='italic', ha='center')


def diagrama_clases():
    fig, ax = plt.subplots(figsize=(13, 9.5))
    ax.set_xlim(0, 14); ax.set_ylim(0, 12); ax.axis('off')
    ax.text(7, 11.7, 'Diagrama de clases — RPSLS (POO)', ha='center',
            fontsize=14, fontweight='bold', color=AZUL)

    jugador = clase(ax, 5, 11.4, 4,
                    'Jugador',
                    ['+ str nombre', '- int _puntuacion', '- str _eleccion',
                     '+ int puntuacion «prop»', '+ str eleccion «prop»'],
                    ['+ elegir(opciones) str', '+ sumar_punto() void'])

    humano = clase(ax, 0.3, 7.6, 3.7, 'JugadorHumano',
                   ['+ dict ABREVIATURAS $'], ['+ elegir(opciones) str'])
    maquina = clase(ax, 5.15, 7.6, 3.5, 'JugadorMaquina',
                    [], ['+ elegir(opciones) str'])
    web = clase(ax, 10.0, 7.6, 3.7, 'JugadorWeb',
                [], ['+ elegir(opciones) str'])

    reglas = clase(ax, 0.3, 4.5, 4.4, 'ReglasJuego',
                   ['+ list OPCIONES $', '+ dict REGLAS $'],
                   ['+ determinar_resultado(j, m) tuple'])
    juego = clase(ax, 7.0, 5.0, 5.8, 'Juego',
                  ['- Jugador _jugador', '- Jugador _maquina',
                   '- ReglasJuego _reglas', '- list _historial', '- int _num_ronda'],
                  ['+ jugar_ronda() dict', '+ guardar_historial(ruta) void',
                   '+ analizar_resultados(ruta) dict', '+ iniciar(max_rondas) void'])

    herencia(ax, humano, jugador)
    herencia(ax, maquina, jugador)
    herencia(ax, web, jugador)

    # Composición Juego -> Jugador: sube por el margen derecho (evita cajas).
    jtx = juego['cx']                       # x centro de Juego
    composicion(ax, [(jtx, juego['y']), (jtx, 9.9),
                     (jugador['x'] + jugador['w'], 9.9)],
                'compone «1» jugador\ny «1» maquina', (jtx + 1.4, 9.6))
    # Composición Juego -> ReglasJuego: horizontal por la zona libre inferior.
    composicion(ax, [(juego['x'], juego['y'] - 1.2),
                     (reglas['x'] + reglas['w'], reglas['y'] - 0.6)],
                'compone «1»', (5.9, 3.1))

    # Leyenda
    ax.text(0.3, 2.2, '△  herencia  («es un»)', color=AZUL, fontsize=9.5)
    ax.text(0.3, 1.7, '◆  composición  («tiene un»)', color=NARANJA, fontsize=9.5)
    ax.text(0.3, 1.2, '$ = miembro de clase     «prop» = @property',
            color='#555', fontsize=8.5)

    plt.tight_layout()
    plt.savefig('diagrama_clases.png', dpi=150, bbox_inches='tight')
    plt.close()
    print('✓ diagrama_clases.png')


def diagrama_secuencia():
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.set_xlim(0, 12); ax.set_ylim(0, 11); ax.axis('off')
    ax.text(6, 10.6, 'Diagrama de secuencia — una ronda', ha='center',
            fontsize=14, fontweight='bold', color=AZUL)

    actores = [('usuario', 1), ('juego: Juego', 3.5), ('humano: JugadorWeb', 6),
               ('maquina: JugadorMaquina', 8.5), ('reglas: ReglasJuego', 11)]
    for nombre, x in actores:
        ax.add_patch(Rectangle((x - 0.85, 9.5), 1.7, 0.55, facecolor=AZUL,
                               edgecolor=BORDE, zorder=3))
        ax.text(x, 9.77, nombre, ha='center', va='center', color='white',
                fontsize=8, fontweight='bold', zorder=4)
        ax.plot([x, x], [1.2, 9.5], color='#9fb0c9', ls='--', lw=1, zorder=1)

    xs = {n: x for n, x in actores}
    U, J, H, M, R = (xs['usuario'], xs['juego: Juego'], xs['humano: JugadorWeb'],
                     xs['maquina: JugadorMaquina'], xs['reglas: ReglasJuego'])

    def msg(y, x0, x1, txt, dashed=False):
        ax.annotate('', xy=(x1, y), xytext=(x0, y),
                    arrowprops=dict(arrowstyle='->', color='#333',
                                    lw=1.2, ls='--' if dashed else '-'))
        mid = (x0 + x1) / 2
        ax.text(mid, y + 0.12, txt, ha='center', fontsize=7.6, color='#222')

    msg(9.0, U, J, 'jugar_ronda()')
    msg(8.3, J, H, 'elegir(opciones)')
    msg(7.7, H, J, '"spock"', dashed=True)
    msg(7.0, J, M, 'elegir(opciones)')
    msg(6.4, M, J, '"piedra" (aleatorio)', dashed=True)
    msg(5.7, J, R, 'determinar_resultado("spock","piedra")')
    msg(5.1, R, J, '("Gana jugador", "Spock vaporiza a piedra")', dashed=True)
    msg(4.4, J, H, 'sumar_punto()')
    msg(3.7, J, U, 'registro (8 campos) + marcador', dashed=True)

    ax.add_patch(Rectangle((J - 1.6, 2.2), 3.2, 0.9, facecolor='#FFF3E6',
                           edgecolor=NARANJA, zorder=2))
    ax.text(J, 2.85, 'al terminar la partida:', ha='center', fontsize=7.5,
            color=NARANJA, style='italic')
    ax.text(J, 2.5, "guardar_historial() · analizar_resultados()", ha='center',
            fontsize=7.5, color='#7a3d00')

    plt.tight_layout()
    plt.savefig('diagrama_secuencia.png', dpi=150, bbox_inches='tight')
    plt.close()
    print('✓ diagrama_secuencia.png')


if __name__ == '__main__':
    diagrama_clases()
    diagrama_secuencia()
