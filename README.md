# InterpolarVideos

Script en Python para interpolar videos y hacerlos mas fluidos, aumentando
sus fotogramas por segundo (FPS) a 60 o mas (120, etc.), sin necesidad de
GPU dedicada ni modelos de inteligencia artificial pesados. Usa el filtro
`minterpolate` de **FFmpeg**, que estima el movimiento entre fotogramas y
genera fotogramas intermedios reales (no solo duplica/mezcla frames).

## Requisitos

- [Miniconda](https://docs.conda.io/en/latest/miniconda.html) instalado.
- [Visual Studio Code](https://code.visualstudio.com/) con la extension
  oficial de Python (opcional, pero recomendado para ejecutar el script
  comodamente).
- FFmpeg (se instala automaticamente al crear el entorno de conda, ver mas
  abajo).

## Instalacion (entorno de Miniconda)

1. Clona este repositorio y abre la carpeta en VS Code:

   ```bash
   git clone https://github.com/nosea4009-hash/InterpolarVideos.git
   cd InterpolarVideos
   code .
   ```

2. Crea el entorno de conda a partir del archivo `environment.yml`
   incluido (esto instala Python 3.11 y FFmpeg):

   ```bash
   conda env create -f environment.yml
   ```

3. Activa el entorno:

   ```bash
   conda activate interpolar-videos
   ```

4. En VS Code, selecciona este entorno como interprete de Python:
   - Abre la paleta de comandos (`Ctrl+Shift+P` / `Cmd+Shift+P`).
   - Escribe y selecciona **"Python: Select Interpreter"**.
   - Elige el interprete llamado `interpolar-videos` (o la ruta que
     contenga `envs/interpolar-videos`).

> Si ya tienes un entorno de conda propio y solo quieres agregar FFmpeg,
> puedes omitir el paso 2 y ejecutar en su lugar:
> `conda install -c conda-forge ffmpeg`

## Uso basico

Con el entorno activado, ejecuta desde la terminal de VS Code (o cualquier
terminal):

```bash
python interpolate_video.py -i entrada.mp4 -o salida_60fps.mp4 --fps 60
```

Esto genera `salida_60fps.mp4` con el mismo contenido que `entrada.mp4`,
pero interpolado a 60 FPS.

Si no indicas `-o`, el script crea automaticamente un archivo llamado
`<nombre_original>_60fps.mp4` en la misma carpeta que el video de entrada:

```bash
python interpolate_video.py -i entrada.mp4 --fps 60
```

## Opciones disponibles

| Opcion | Descripcion | Valor por defecto |
|---|---|---|
| `-i`, `--input` | Ruta del video de entrada (obligatorio). | - |
| `-o`, `--output` | Ruta del video de salida. | `<entrada>_<fps>fps.mp4` |
| `--fps` | FPS objetivo (60, 120, etc.). | `60` |
| `--mi-mode` | Metodo de interpolacion: `mci` (estimacion de movimiento real, mas fluido), `blend` (mezcla de frames, rapido) o `dup` (duplicar frames). | `mci` |
| `--mc-mode` | Compensacion de movimiento (solo aplica con `--mi-mode mci`): `obmc` o `aobmc`. | `obmc` |
| `--me-mode` | Estimacion de movimiento (solo aplica con `--mi-mode mci`): `bidir` o `bilat`. | `bilat` |
| `--me-method` | Metodo de busqueda de vectores de movimiento (solo aplica con `--mi-mode mci`). | `umh` |
| `--search-param` | Precision de la busqueda de movimiento (mas alto = mas calidad, mas lento). | `32` |
| `--scene-threshold` | Umbral de deteccion de cambios de escena, para no interpolar entre escenas distintas. | `10.0` |
| `--crf` | Calidad de compresion H.264 (menor = mejor calidad, mas peso). | `18` |
| `--preset` | Velocidad de codificacion de libx264 (`ultrafast` ... `veryslow`). | `medium` |
| `--no-audio` | Si se indica, descarta el audio en la salida. | (incluye audio) |
| `--hwaccel` | Acelerador de hardware para decodificar (`cuda`, `qsv`, `videotoolbox`, etc.). | ninguno |
| `--overwrite` | Sobrescribe el archivo de salida si ya existe. | desactivado |

Para ver todas las opciones desde la terminal:

```bash
python interpolate_video.py --help
```

## Ejemplos

Interpolar a 120 FPS con maxima calidad (mas lento):

```bash
python interpolate_video.py -i clip.mp4 --fps 120 --search-param 64 --preset slow
```

Interpolar rapido, priorizando velocidad sobre calidad (mezcla de frames en
lugar de estimacion de movimiento real):

```bash
python interpolate_video.py -i clip.mp4 --fps 60 --mi-mode blend --preset veryfast
```

Interpolar sin conservar el audio y sobrescribiendo el archivo de salida:

```bash
python interpolate_video.py -i clip.mp4 -o clip_60fps.mp4 --fps 60 --no-audio --overwrite
```

## Notas y consejos

- **Tiempo de proceso:** la interpolacion de movimiento (`mi_mode=mci`) es
  intensiva en CPU. Un video de varios minutos puede tardar bastante mas
  tiempo que su propia duracion en procesarse, dependiendo del hardware.
  Si necesitas resultados mas rapidos, usa `--mc-mode obmc` o un `--preset`
  mas rapido (a costa de algo de calidad/fluidez).
- **Cambios de escena:** el parametro `--scene-threshold` evita que el
  filtro intente "inventar" movimiento entre dos escenas completamente
  distintas (por ejemplo, un corte de camara). Si notas artefactos raros
  justo en los cortes, prueba a bajar este valor.
- **Aceleracion por hardware:** `--hwaccel` solo acelera la
  *decodificacion* del video de entrada; la generacion de fotogramas
  intermedios (`minterpolate`) siempre se ejecuta en CPU, ya que FFmpeg no
  ofrece una implementacion por GPU de este filtro.
- **Formatos soportados:** el script funciona con cualquier formato que
  FFmpeg pueda leer (MP4, MOV, MKV, AVI, etc.). La salida siempre se
  codifica en H.264 (`libx264`) dentro de un contenedor `.mp4` para
  maxima compatibilidad.
