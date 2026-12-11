"""Registro de la conversión: mensajes, avisos y errores por etapa (una etapa que falla no detiene el resto)."""
import contextlib, datetime, os, sys, traceback


class Registro:
    def __init__(self, ruta=None, salida=print, detallado=False):
        self.ruta = ruta
        self.salida = salida
        self.detallado = detallado
        self.avisos = []          # [{"etapa", "mensaje"}]
        self.lineas = []
        self.tty = sys.stdout.isatty()

    def __call__(self, *a, fin="\n"):
        texto = " ".join(str(x) for x in a)
        if fin == "\r":           # progreso: solo en terminal interactiva
            if self.tty:
                self.salida(texto, end="\r", flush=True)
            return
        self.lineas.append(texto)
        self.salida(texto)

    def aviso(self, etapa, mensaje):
        self.avisos.append({"etapa": etapa, "mensaje": mensaje})
        self.lineas.append(f"AVISO [{etapa}] {mensaje}")
        self.salida(f"  ⚠ {etapa}: {mensaje}")

    @contextlib.contextmanager
    def etapa(self, nombre):
        """Ejecuta una etapa; si falla, se anota el error con su traza en el registro y se sigue."""
        try:
            yield
        except KeyboardInterrupt:
            raise
        except Exception as e:  # noqa: BLE001
            self.aviso(nombre, f"la etapa ha fallado y se ha omitido ({type(e).__name__}: {e})")
            self.lineas.append(traceback.format_exc())
            if self.detallado:
                traceback.print_exc()

    def guardar(self):
        if not self.ruta:
            return
        os.makedirs(os.path.dirname(self.ruta), exist_ok=True)
        with open(self.ruta, "a", encoding="utf-8") as f:
            f.write(f"\n===== {datetime.datetime.now():%Y-%m-%d %H:%M:%S} =====\n")
            f.write("\n".join(self.lineas) + "\n")
