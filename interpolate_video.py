#!/usr/bin/env python3
"""
interpolate_video.py
=====================

Interpola video para aumentar sus FPS (por ejemplo de 24/30 fps a 60 fps
o mas) usando el filtro "minterpolate" de FFmpeg, generando fotogramas
intermedios mediante estimacion de movimiento. El resultado es un video
mucho mas fluido, sin necesidad de GPU ni modelos de IA pesados.

Requisitos:
    - FFmpeg instalado y accesible en el PATH (se instala facilmente con
      conda: `conda install -c conda-forge ffmpeg`)
    - Python 3.9+ (no se necesitan librerias externas de Python)

Uso basico:
    python interpolate_video.py -i entrada.mp4 -o salida.mp4 --fps 60

Uso avanzado (ver todas las opciones):
    python interpolate_video.py --help
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

# Modos de interpolacion de fotogramas del filtro "minterpolate" de FFmpeg.
# "mci" (motion compensated interpolation) genera fotogramas nuevos
# estimando el movimiento real; es el mas lento pero el que da resultados
# mas fluidos. "blend" mezcla fotogramas (mas rapido, menos preciso) y
# "dup" simplemente duplica fotogramas (equivalente a no interpolar).
MI_MODES = ["mci", "blend", "dup"]

# Modo de compensacion de movimiento (solo aplica cuando mi_mode=mci).
MC_MODES = ["obmc", "aobmc"]

# Modo de estimacion de movimiento (solo aplica cuando mi_mode=mci).
ME_MODES = ["bidir", "bilat"]

# Metodo de busqueda de vectores de movimiento (solo aplica cuando mi_mode=mci).
ME_METHODS = ["esa", "tss", "tdls", "ntss", "fss", "ds", "hexbs", "epzs", "umh"]


def check_ffmpeg_available() -> None:
    """Verifica que ffmpeg este instalado y sea accesible desde el PATH."""
    if shutil.which("ffmpeg") is None:
        sys.exit(
            "ERROR: No se encontro 'ffmpeg' en el PATH.\n"
            "Instalalo dentro de tu entorno de Miniconda con:\n"
            "    conda install -c conda-forge ffmpeg\n"
            "o crea el entorno con el archivo environment.yml incluido:\n"
            "    conda env create -f environment.yml"
        )


def build_ffmpeg_command(
    input_path: Path,
    output_path: Path,
    target_fps: int,
    mi_mode: str,
    mc_mode: str,
    me_mode: str,
    me_method: str,
    search_param: int,
    scene_threshold: float,
    crf: int,
    preset: str,
    audio: bool,
    hardware_accel: str | None,
    overwrite: bool,
) -> list[str]:
    """Construye la linea de comandos de ffmpeg para interpolar el video."""

    # Filtro de interpolacion de movimiento. 'mi_mode=mci' genera fotogramas
    # nuevos estimando el movimiento real entre fotogramas (lo mas fluido).
    # 'mc_mode' y 'me_mode'/'me' solo tienen efecto real cuando mi_mode=mci;
    # con 'blend' o 'dup' se ignoran, pero no causan error si se incluyen.
    filter_parts = [
        f"fps={target_fps}",
        f"mi_mode={mi_mode}",
    ]
    if mi_mode == "mci":
        filter_parts += [
            f"mc_mode={mc_mode}",
            f"me_mode={me_mode}",
            f"me={me_method}",
            "vsbmc=1",
            f"search_param={search_param}",
        ]
    filter_parts += [
        "scd=fdiff",
        f"scd_threshold={scene_threshold}",
    ]
    minterpolate = "minterpolate=" + ":".join(filter_parts)

    cmd: list[str] = ["ffmpeg"]

    if overwrite:
        cmd.append("-y")
    else:
        cmd.append("-n")

    if hardware_accel:
        cmd += ["-hwaccel", hardware_accel]

    cmd += ["-i", str(input_path)]

    cmd += ["-vf", minterpolate]

    cmd += ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p"]

    if audio:
        cmd += ["-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-an"]

    cmd.append(str(output_path))
    return cmd


def run_ffmpeg(cmd: list[str]) -> None:
    """Ejecuta el comando de ffmpeg, mostrando la salida en tiempo real."""
    print("Ejecutando:\n  " + " ".join(cmd) + "\n")
    try:
        process = subprocess.run(cmd, check=True)
    except FileNotFoundError:
        sys.exit("ERROR: No se pudo ejecutar ffmpeg. Verifica la instalacion.")
    except subprocess.CalledProcessError as exc:
        sys.exit(f"ERROR: ffmpeg finalizo con codigo de salida {exc.returncode}.")
    else:
        if process.returncode == 0:
            print("\nProceso completado correctamente.")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Interpola un video para aumentar sus FPS y hacerlo mas fluido "
            "usando el filtro minterpolate de FFmpeg."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "-i", "--input", required=True, type=Path, help="Ruta del video de entrada."
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Ruta del video de salida. Por defecto: '<nombre>_60fps.mp4' junto al de entrada.",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=60,
        help="FPS objetivo del video interpolado (60, 120, etc.).",
    )
    parser.add_argument(
        "--mi-mode",
        choices=MI_MODES,
        default="mci",
        help=(
            "Metodo de interpolacion de fotogramas: 'mci' (estimacion de "
            "movimiento real, mas fluido y mas lento), 'blend' (mezcla de "
            "fotogramas, rapido) o 'dup' (duplicar fotogramas, sin interpolar)."
        ),
    )
    parser.add_argument(
        "--mc-mode",
        choices=MC_MODES,
        default="obmc",
        help="Modo de compensacion de movimiento (solo aplica con --mi-mode mci).",
    )
    parser.add_argument(
        "--me-mode",
        choices=ME_MODES,
        default="bilat",
        help="Modo de estimacion de movimiento (solo aplica con --mi-mode mci).",
    )
    parser.add_argument(
        "--me-method",
        choices=ME_METHODS,
        default="umh",
        help="Metodo de busqueda de vectores de movimiento (solo aplica con --mi-mode mci).",
    )
    parser.add_argument(
        "--search-param",
        type=int,
        default=32,
        help="Precision de la busqueda de movimiento. Valores mas altos = mas calidad pero mas lento.",
    )
    parser.add_argument(
        "--scene-threshold",
        type=float,
        default=10.0,
        help="Umbral para detectar cambios de escena (evita interpolar entre escenas distintas).",
    )
    parser.add_argument(
        "--crf",
        type=int,
        default=18,
        help="Factor de calidad constante para libx264 (menor = mejor calidad, mayor tamano).",
    )
    parser.add_argument(
        "--preset",
        default="medium",
        choices=[
            "ultrafast", "superfast", "veryfast", "faster", "fast",
            "medium", "slow", "slower", "veryslow",
        ],
        help="Preset de velocidad/compresion de libx264.",
    )
    parser.add_argument(
        "--no-audio",
        action="store_true",
        help="Descarta la pista de audio en el video de salida.",
    )
    parser.add_argument(
        "--hwaccel",
        default=None,
        help="Acelerador de hardware para la decodificacion (ej: 'cuda', 'videotoolbox', 'qsv').",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Sobrescribe el archivo de salida si ya existe.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)

    check_ffmpeg_available()

    input_path: Path = args.input.expanduser().resolve()
    if not input_path.is_file():
        sys.exit(f"ERROR: No se encontro el archivo de entrada: {input_path}")

    if args.output is not None:
        output_path = args.output.expanduser().resolve()
    else:
        output_path = input_path.with_name(f"{input_path.stem}_{args.fps}fps.mp4")

    if output_path.exists() and not args.overwrite:
        sys.exit(
            f"ERROR: El archivo de salida ya existe: {output_path}\n"
            "Usa --overwrite si deseas sobrescribirlo."
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = build_ffmpeg_command(
        input_path=input_path,
        output_path=output_path,
        target_fps=args.fps,
        mi_mode=args.mi_mode,
        mc_mode=args.mc_mode,
        me_mode=args.me_mode,
        me_method=args.me_method,
        search_param=args.search_param,
        scene_threshold=args.scene_threshold,
        crf=args.crf,
        preset=args.preset,
        audio=not args.no_audio,
        hardware_accel=args.hwaccel,
        overwrite=args.overwrite,
    )

    run_ffmpeg(cmd)
    print(f"\nVideo interpolado guardado en: {output_path}")


if __name__ == "__main__":
    main()
