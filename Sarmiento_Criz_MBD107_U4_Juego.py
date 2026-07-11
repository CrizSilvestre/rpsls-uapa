# -*- coding: utf-8 -*-
"""
Piedra, Papel, Tijeras, Lagarto y Spock (RPSLS) — Diseño Orientado a Objetos.

Asignatura : Programación en Python · MBD-107-S02
Unidad     : IV · Programación Orientada a Objetos e Importación de Datos
Autor      : Criz Silvestre Sarmiento
Facilitador: Luis Eduardo Bayonet Robles, PhD

Este módulo transforma el juego procedimental de 3 opciones (Piedra, Papel,
Tijeras) en una solución OOP completa de 5 opciones. Contiene:

    - ReglasJuego .... reglas del juego (REGLAS como dict anidado, sin if/elif).
    - Jugador ........ clase base con nombre, puntuación y última elección.
    - JugadorHumano .. lee y valida la entrada por consola (con abreviaturas).
    - JugadorMaquina . elige aleatoriamente.
    - JugadorWeb ..... recibe la elección desde la interfaz web (mejora).
    - Juego .......... coordina rondas, historial (pandas/CSV) y análisis.

Se puede ejecutar de tres formas:
    python Sarmiento_Criz_MBD107_U4_Juego.py            -> partida por consola
    python Sarmiento_Criz_MBD107_U4_Juego.py --test     -> 25 pruebas + inválidas
    (o importar las clases desde la app web app.py)
"""
from __future__ import annotations

import os
import random
import sys
from datetime import datetime

import pandas as pd


# ─────────────────────────────────────────────────────────────────────────────
# 1) REGLAS DEL JUEGO
# ─────────────────────────────────────────────────────────────────────────────
class ReglasJuego:
    """Encapsula las opciones válidas y las reglas de victoria del juego.

    En lugar de comparar cada par con if/elif (que crecería a ~20 ramas con
    5 opciones), las reglas se modelan como un diccionario anidado: cada opción
    apunta a las dos opciones que vence, junto con el verbo de la regla. Agregar
    una opción nueva solo requiere una entrada más en el dict — no reescribir
    la lógica de comparación.

    Attributes de clase:
        OPCIONES (list[str]): opciones válidas en el juego.
        REGLAS (dict): cada clave es una opción; su valor es un dict con las
            opciones a las que vence, mapeadas al verbo de la regla.
    """

    OPCIONES: list[str] = ['piedra', 'papel', 'tijeras', 'lagarto', 'spock']

    REGLAS: dict[str, dict[str, str]] = {
        'piedra':  {'tijeras': 'aplasta', 'lagarto': 'aplasta'},
        'papel':   {'piedra': 'cubre', 'spock': 'desautoriza'},
        'tijeras': {'papel': 'corta', 'lagarto': 'decapita'},
        'lagarto': {'spock': 'envenena', 'papel': 'devora'},
        'spock':   {'tijeras': 'rompe', 'piedra': 'vaporiza'},
    }

    def determinar_resultado(self, jugador: str, maquina: str) -> tuple[str, str]:
        """Compara dos elecciones y retorna (resultado, descripcion).

        Args:
            jugador: elección del jugador humano/web.
            maquina: elección de la máquina.

        Returns:
            tuple: ('Gana jugador' | 'Gana máquina' | 'Empate',
                    descripción tipo 'Spock vaporiza a Piedra').
        """
        if jugador == maquina:
            return ('Empate', 'Empate')

        # ¿La elección de la máquina está entre las que vence el jugador?
        if maquina in self.REGLAS[jugador]:
            verbo = self.REGLAS[jugador][maquina]
            return ('Gana jugador', f'{jugador.capitalize()} {verbo} a {maquina}')

        # En cualquier otro caso gana la máquina; recuperamos su verbo.
        verbo = self.REGLAS[maquina][jugador]
        return ('Gana máquina', f'{maquina.capitalize()} {verbo} a {jugador}')


# ─────────────────────────────────────────────────────────────────────────────
# 2) JERARQUÍA DE JUGADORES  (herencia + polimorfismo)
# ─────────────────────────────────────────────────────────────────────────────
class Jugador:
    """Clase base: almacena nombre, puntuación y última elección.

    Las subclases deben implementar elegir() según su tipo. La puntuación es de
    solo lectura desde fuera (encapsulación); solo se modifica con sumar_punto().
    La elección expone getter y setter con validación contra las opciones.

    Attributes:
        nombre (str): nombre del jugador.
        _puntuacion (int): puntos acumulados (privado, solo lectura pública).
        _eleccion (str | None): última elección realizada.
    """

    def __init__(self, nombre: str) -> None:
        self.nombre = nombre
        self._puntuacion: int = 0
        self._eleccion: str | None = None

    @property
    def puntuacion(self) -> int:
        """Puntuación acumulada (solo lectura desde fuera de la clase)."""
        return self._puntuacion

    @property
    def eleccion(self) -> str | None:
        """Última elección realizada."""
        return self._eleccion

    @eleccion.setter
    def eleccion(self, valor: str) -> None:
        """Asigna la elección validándola contra las opciones del juego.

        Raises:
            ValueError: si el valor no es una opción válida.
        """
        if not isinstance(valor, str):
            raise ValueError('La elección debe ser un texto.')
        valor = valor.strip().lower()
        if valor not in ReglasJuego.OPCIONES:
            raise ValueError(f"'{valor}' no es una opción válida.")
        self._eleccion = valor

    def elegir(self, opciones: list[str]) -> str:
        """Retorna la elección del jugador. Las subclases deben implementarla."""
        raise NotImplementedError(
            f"{type(self).__name__} debe implementar elegir()"
        )

    def sumar_punto(self) -> None:
        """Incrementa la puntuación en 1."""
        self._puntuacion += 1

    def __str__(self) -> str:
        return f"{self.nombre} — puntaje: {self._puntuacion}"


class JugadorHumano(Jugador):
    """Solicita, normaliza y valida la elección del usuario por consola.

    Mejora sobre el código base (que aceptaba cualquier texto sin avisar):
    valida la entrada y acepta abreviaturas inequívocas.
    """

    # Mejora 2 — abreviaturas inequívocas.
    ABREVIATURAS: dict[str, str] = {
        'p': 'piedra', 'pa': 'papel', 't': 'tijeras', 'l': 'lagarto', 's': 'spock',
    }

    def elegir(self, opciones: list[str]) -> str:
        """Pide la jugada hasta recibir una opción válida.

        Acepta el nombre completo o una abreviatura (p, pa, t, l, s), sin
        distinguir mayúsculas ni espacios extra.

        Returns:
            str: elección normalizada.
        """
        opciones_str = ', '.join(opciones)
        while True:
            entrada = input(f'Elige [{opciones_str}] (o salir): ').strip().lower()
            if entrada == 'salir':
                raise KeyboardInterrupt
            entrada = self.ABREVIATURAS.get(entrada, entrada)
            if entrada in opciones:
                self._eleccion = entrada
                return entrada
            print(f'  ✗ "{entrada}" no es válida. Intenta de nuevo.')


class JugadorMaquina(Jugador):
    """Selecciona aleatoriamente con random.choice()."""

    def elegir(self, opciones: list[str]) -> str:
        """Retorna una opción aleatoria de la lista recibida."""
        self._eleccion = random.choice(opciones)
        return self._eleccion


class JugadorWeb(Jugador):
    """Jugador controlado desde la interfaz web (mejora).

    La elección se fija previamente mediante la propiedad `eleccion` (con su
    validación) desde el servidor Flask; elegir() simplemente la devuelve. Añade
    un tercer tipo de jugador que Juego trata de forma idéntica (polimorfismo).
    """

    def elegir(self, opciones: list[str]) -> str:
        """Devuelve la elección fijada desde la web.

        Raises:
            ValueError: si no se fijó una elección antes de la ronda.
        """
        if self._eleccion is None:
            raise ValueError('No se recibió la elección del jugador web.')
        return self._eleccion


# ─────────────────────────────────────────────────────────────────────────────
# 3) COORDINADOR DE LA PARTIDA  (composición)
# ─────────────────────────────────────────────────────────────────────────────
class Juego:
    """Coordina el ciclo de vida completo de una partida.

    Responsabilidades: iniciar, ejecutar rondas, actualizar el marcador,
    almacenar el historial y presentar resultados. NO conoce la lógica de
    comparación (delegada en ReglasJuego) ni cómo elige cada jugador
    (delegado polimórficamente en Jugador.elegir()).

    Composición: tiene un jugador, una máquina y unas reglas — no hereda de
    ninguno ("tiene un", no "es un").
    """

    def __init__(self, jugador: Jugador, maquina: Jugador,
                 reglas: ReglasJuego) -> None:
        self._jugador = jugador
        self._maquina = maquina
        self._reglas = reglas
        self._historial: list[dict] = []
        self._num_ronda: int = 0

    # --- Acceso de solo lectura a los componentes (encapsulación) -------------
    @property
    def jugador(self) -> Jugador:
        """Jugador humano/web de la partida."""
        return self._jugador

    @property
    def maquina(self) -> Jugador:
        """Jugador máquina de la partida."""
        return self._maquina

    @property
    def historial(self) -> list[dict]:
        """Copia del historial acumulado de rondas."""
        return list(self._historial)

    # --- Lógica de la partida -------------------------------------------------
    def jugar_ronda(self) -> dict:
        """Ejecuta una ronda completa y devuelve su registro.

        Solicita las jugadas (llamando elegir() de la MISMA forma para humano y
        máquina: polimorfismo), delega la comparación en ReglasJuego, actualiza
        la puntuación y agrega un registro con los 8 campos al historial.

        Returns:
            dict: el registro de la ronda (8 campos).
        """
        self._num_ronda += 1

        # Polimorfismo: idéntica llamada, comportamiento distinto por subclase.
        elec_j = self._jugador.elegir(self._reglas.OPCIONES)
        elec_m = self._maquina.elegir(self._reglas.OPCIONES)

        resultado, descripcion = self._reglas.determinar_resultado(elec_j, elec_m)

        if resultado == 'Gana jugador':
            self._jugador.sumar_punto()
        elif resultado == 'Gana máquina':
            self._maquina.sumar_punto()

        registro = {
            'ronda': self._num_ronda,
            'fecha_hora': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'eleccion_jugador': elec_j,
            'eleccion_maquina': elec_m,
            'regla_aplicada': descripcion,
            'resultado': resultado,
            'puntaje_jugador': self._jugador.puntuacion,
            'puntaje_maquina': self._maquina.puntuacion,
        }
        self._historial.append(registro)
        return registro

    def iniciar(self, max_rondas: int | None = None) -> None:
        """Bucle principal por consola.

        Args:
            max_rondas: si se indica (mejora 1), termina automáticamente al
                alcanzar ese número de rondas; si es None, pregunta tras cada
                ronda si se desea continuar.
        """
        print(f'\nBienvenido/a, {self._jugador.nombre}!')
        print('Escribe "salir" en cualquier momento para terminar.\n')
        try:
            while True:
                registro = self.jugar_ronda()
                print(f"\n  Ronda {registro['ronda']}: "
                      f"{self._jugador.nombre} eligió {registro['eleccion_jugador']} | "
                      f"Máquina eligió {registro['eleccion_maquina']}")
                print(f"  → {registro['regla_aplicada']}  ({registro['resultado']})")
                print(f"  Marcador: {self._jugador.nombre} {self._jugador.puntuacion} "
                      f"— {self._maquina.puntuacion} Máquina")

                if max_rondas is not None and self._num_ronda >= max_rondas:
                    print(f"\nSe alcanzaron las {max_rondas} rondas.")
                    break
                if max_rondas is None:
                    seguir = input('\n¿Otra ronda? (s/n): ').strip().lower()
                    if seguir in ('n', 'no', 'salir'):
                        break
        except KeyboardInterrupt:
            print('\nPartida interrumpida.')
        finally:
            if self._historial:
                self.guardar_historial()
                self.analizar_resultados()

    # --- Registro y análisis con pandas ---------------------------------------
    def guardar_historial(self, ruta: str = 'historial.csv',
                          acumular: bool = True) -> None:
        """Exporta el historial de rondas a un archivo CSV.

        Mejora 3 (estadísticas históricas): si `acumular` es True y el archivo
        ya existe, agrega las rondas nuevas al final en lugar de sobrescribir,
        de modo que se conserva el historial de partidas anteriores.

        Args:
            ruta: nombre del archivo de salida.
            acumular: si True, agrega al CSV existente; si False, lo sobrescribe.
        """
        df = pd.DataFrame(self._historial)
        existe = os.path.exists(ruta)
        if acumular and existe:
            df.to_csv(ruta, mode='a', index=False, header=False, encoding='utf-8')
        else:
            df.to_csv(ruta, index=False, encoding='utf-8')
        print(f"\n✓ Historial guardado ({len(df)} rondas) en '{ruta}'.")

    def analizar_resultados(self, ruta: str = 'historial.csv',
                            exportar_excel: bool = True,
                            graficar: bool = True) -> dict:
        """Importa el CSV con pandas y presenta/retorna un resumen estadístico.

        Muestra total de rondas, victorias del jugador y de la máquina, empates,
        porcentajes y la opción más usada por cada jugador.

        Args:
            ruta: archivo CSV a analizar.
            exportar_excel: mejora 4 — también exporta el resumen a resumen.xlsx.
            graficar: mejora 5 — genera un gráfico de barras de opciones usadas.

        Returns:
            dict: el resumen estadístico (para consumo de la interfaz web).
        """
        df = pd.read_csv(ruta)
        total = len(df)
        victorias_j = int((df['resultado'] == 'Gana jugador').sum())
        victorias_m = int((df['resultado'] == 'Gana máquina').sum())
        empates = total - victorias_j - victorias_m

        opcion_jugador = df['eleccion_jugador'].value_counts().idxmax()
        opcion_maquina = df['eleccion_maquina'].value_counts().idxmax()

        print(f"\n{'=' * 45}")
        print("RESUMEN DE LA PARTIDA")
        print(f"{'=' * 45}")
        print(f"Total de rondas         : {total}")
        print(f"Victorias del jugador   : {victorias_j} ({victorias_j / total:.0%})")
        print(f"Victorias de la máquina : {victorias_m} ({victorias_m / total:.0%})")
        print(f"Empates                 : {empates} ({empates / total:.0%})")
        print(f"Opción más usada (jug.) : {opcion_jugador}")
        print(f"Opción más usada (máq.) : {opcion_maquina}")

        resumen = {
            'total_rondas': total,
            'victorias_jugador': victorias_j,
            'victorias_maquina': victorias_m,
            'empates': empates,
            'pct_jugador': round(victorias_j / total * 100, 1),
            'pct_maquina': round(victorias_m / total * 100, 1),
            'pct_empates': round(empates / total * 100, 1),
            'opcion_top_jugador': opcion_jugador,
            'opcion_top_maquina': opcion_maquina,
            'conteo_jugador': df['eleccion_jugador'].value_counts().to_dict(),
        }

        if exportar_excel:
            self._exportar_excel(resumen)
        if graficar:
            self._graficar_opciones(df)

        return resumen

    def _exportar_excel(self, resumen: dict, ruta: str = 'resumen.xlsx') -> None:
        """Mejora 4 — exporta el resumen estadístico a un archivo Excel."""
        filas = [{'métrica': k, 'valor': v} for k, v in resumen.items()
                 if k != 'conteo_jugador']
        try:
            pd.DataFrame(filas).to_excel(ruta, index=False)
            print(f"✓ Resumen exportado a '{ruta}'.")
        except Exception as err:  # openpyxl podría faltar
            print(f"  (No se pudo exportar a Excel: {err})")

    def _graficar_opciones(self, df: "pd.DataFrame",
                           ruta: str = 'opciones_jugador.png') -> None:
        """Mejora 5 — gráfico de barras de las opciones más usadas por el jugador."""
        try:
            import matplotlib
            matplotlib.use('Agg')  # backend sin ventana, para guardar a archivo.
            import matplotlib.pyplot as plt

            conteo = df['eleccion_jugador'].value_counts()
            plt.figure(figsize=(6, 4))
            conteo.plot(kind='bar', color='#E87722')
            plt.title('Opciones más usadas por el jugador')
            plt.xlabel('Opción')
            plt.ylabel('Veces elegida')
            plt.tight_layout()
            plt.savefig(ruta)
            plt.close()
            print(f"✓ Gráfico guardado en '{ruta}'.")
        except Exception as err:
            print(f"  (No se pudo generar el gráfico: {err})")


# ─────────────────────────────────────────────────────────────────────────────
# 4) PRUEBAS AUTOMATIZADAS  (10 ganadoras + 10 inversas + 5 empates + inválidas)
# ─────────────────────────────────────────────────────────────────────────────
def pruebas_completas() -> None:
    """Verifica las 10 combinaciones ganadoras, las 10 inversas, los 5 empates
    y el rechazo de entradas inválidas. Imprime un resumen al finalizar.
    """
    reglas = ReglasJuego()

    # ── 10 combinaciones ganadoras (jugador gana) ────
    assert reglas.determinar_resultado('piedra',  'tijeras')[0] == 'Gana jugador'
    assert reglas.determinar_resultado('piedra',  'lagarto')[0] == 'Gana jugador'
    assert reglas.determinar_resultado('papel',   'piedra')[0] == 'Gana jugador'
    assert reglas.determinar_resultado('papel',   'spock')[0] == 'Gana jugador'
    assert reglas.determinar_resultado('tijeras', 'papel')[0] == 'Gana jugador'
    assert reglas.determinar_resultado('tijeras', 'lagarto')[0] == 'Gana jugador'
    assert reglas.determinar_resultado('lagarto', 'spock')[0] == 'Gana jugador'
    assert reglas.determinar_resultado('lagarto', 'papel')[0] == 'Gana jugador'
    assert reglas.determinar_resultado('spock',   'tijeras')[0] == 'Gana jugador'
    assert reglas.determinar_resultado('spock',   'piedra')[0] == 'Gana jugador'

    # ── 10 combinaciones inversas (máquina gana) ────
    assert reglas.determinar_resultado('tijeras', 'piedra')[0] == 'Gana máquina'
    assert reglas.determinar_resultado('lagarto', 'piedra')[0] == 'Gana máquina'
    assert reglas.determinar_resultado('piedra',  'papel')[0] == 'Gana máquina'
    assert reglas.determinar_resultado('spock',   'papel')[0] == 'Gana máquina'
    assert reglas.determinar_resultado('papel',   'tijeras')[0] == 'Gana máquina'
    assert reglas.determinar_resultado('lagarto', 'tijeras')[0] == 'Gana máquina'
    assert reglas.determinar_resultado('spock',   'lagarto')[0] == 'Gana máquina'
    assert reglas.determinar_resultado('papel',   'lagarto')[0] == 'Gana máquina'
    assert reglas.determinar_resultado('tijeras', 'spock')[0] == 'Gana máquina'
    assert reglas.determinar_resultado('piedra',  'spock')[0] == 'Gana máquina'

    # ── 5 empates ────
    for opcion in ReglasJuego.OPCIONES:
        assert reglas.determinar_resultado(opcion, opcion)[0] == 'Empate'

    # ── Validación de entradas inválidas (setter con validación) ────
    jugador = JugadorMaquina('Test')
    for invalida in ['roca', '', ' PIEDRA ', 'spork']:
        try:
            jugador.eleccion = invalida
            # ' PIEDRA ' se normaliza a 'piedra' (válida); no debe fallar.
            assert invalida.strip().lower() in ReglasJuego.OPCIONES
        except ValueError:
            assert invalida.strip().lower() not in ReglasJuego.OPCIONES

    print('\n✓ 25 pruebas pasaron correctamente (10 + 10 + 5) '
          '+ validación de entradas inválidas.')


# ─────────────────────────────────────────────────────────────────────────────
# 5) PUNTO DE ENTRADA
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    if '--test' in sys.argv:
        pruebas_completas()
    else:
        pruebas_completas()  # se ejecutan siempre antes de jugar (no romper lo que funciona)
        reglas = ReglasJuego()
        humano = JugadorHumano(input('\nTu nombre: ') or 'Jugador')
        maquina = JugadorMaquina('Máquina')
        partida = Juego(humano, maquina, reglas)
        partida.iniciar()
