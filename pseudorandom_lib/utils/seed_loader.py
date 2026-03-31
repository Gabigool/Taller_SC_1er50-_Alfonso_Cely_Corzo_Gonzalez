# Modulo de carga y validacion de semillas para generadores pseudoaleatorios
#
# Soporta tres fuentes de entrada:
#   1. Archivo plano .txt  (una semilla por linea, o separadas por comas/espacios)
#   2. Archivo .csv        (columna llamada 'seed' o 'semilla', o primera columna)
#   3. Ingreso manual      (el usuario escribe semillas en consola una por una)
#
# En todos los casos se aplica la misma validacion:
#   - El valor debe ser convertible a entero
#   - El valor debe ser >= 0  (semillas negativas no tienen sentido para mod 2^g)
#   - Se eliminan duplicados si el usuario lo solicita
#   - Se reportan las entradas invalidas sin abortar la carga completa


import os
import csv


# ─── VALIDACION ───────────────────────────────────────────────────────────────

def _validate_seed(value):
    """
    Intenta convertir 'value' a entero no negativo.

    Parametros:
        value: valor a validar (str, int o float)

    Retorna:
        tuple: (int, None) si es valido, (None, str) con mensaje de error si no lo es
    """
    try:
        seed = int(str(value).strip())
    except (ValueError, TypeError):
        return None, f"'{value}' no es un entero valido"

    if seed < 0:
        return None, f"'{value}' es negativo (las semillas deben ser >= 0)"

    return seed, None


def _process_raw_values(raw_values, remove_duplicates=False):
    """
    Valida una lista de valores crudos y retorna semillas validas con reporte.

    Parametros:
        raw_values        (list): valores sin procesar (strings o numeros)
        remove_duplicates (bool): si True, elimina semillas repetidas

    Retorna:
        dict:
            - seeds   (list[int]) : semillas validas
            - errors  (list[str]) : mensajes de error por entrada invalida
            - total   (int)       : total de entradas procesadas
            - valid   (int)       : cantidad de semillas validas
            - invalid (int)       : cantidad de entradas invalidas
    """
    seeds  = []
    errors = []

    for val in raw_values:
        # ignorar valores vacios (lineas en blanco, celdas vacias)
        if str(val).strip() == "":
            continue

        seed, error = _validate_seed(val)
        if error:
            errors.append(error)
        else:
            seeds.append(seed)

    if remove_duplicates:
        seen  = set()
        unique = []
        for s in seeds:
            if s not in seen:
                seen.add(s)
                unique.append(s)
        seeds = unique

    return {
        "seeds"  : seeds,
        "errors" : errors,
        "total"  : len(raw_values),
        "valid"  : len(seeds),
        "invalid": len(errors),
    }


# ─── CARGA DESDE ARCHIVO .TXT ─────────────────────────────────────────────────

def load_seeds_txt(filepath, remove_duplicates=False):
    """
    Carga semillas desde un archivo de texto plano (.txt).

    Formatos soportados (pueden mezclarse en el mismo archivo):
        - Una semilla por linea:       12345
        - Separadas por comas:         12345, 67890, 11111
        - Separadas por espacios:      12345 67890 11111
        - Separadas por punto y coma:  12345; 67890; 11111

    Las lineas que comienzan con '#' se tratan como comentarios y se ignoran.

    Parametros:
        filepath          (str) : ruta al archivo .txt
        remove_duplicates (bool): si True, elimina semillas repetidas

    Retorna:
        dict: resultado de _process_raw_values con clave adicional 'filepath'

    Lanza:
        FileNotFoundError: si el archivo no existe
        ValueError       : si la extension no es .txt
    """
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"No se encontro el archivo: {filepath}")

    ext = os.path.splitext(filepath)[1].lower()
    if ext != ".txt":
        raise ValueError(f"Se esperaba un archivo .txt, se recibio '{ext}'")

    raw_values = []

    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()

            # ignorar lineas vacias y comentarios
            if not line or line.startswith("#"):
                continue

            # separar por coma, punto y coma o espacios
            # reemplazamos ; y , por espacio y luego dividimos
            line = line.replace(";", " ").replace(",", " ")
            tokens = line.split()
            raw_values.extend(tokens)

    result = _process_raw_values(raw_values, remove_duplicates)
    result["filepath"] = filepath
    return result


# ─── CARGA DESDE ARCHIVO .CSV ─────────────────────────────────────────────────

def load_seeds_csv(filepath, column=None, remove_duplicates=False):
    """
    Carga semillas desde un archivo CSV (.csv).

    Estrategia de busqueda de columna:
        1. Si 'column' se especifica, usa esa columna por nombre
        2. Si no, busca una columna llamada 'seed' o 'semilla' (sin importar mayusculas)
        3. Si tampoco la encuentra, usa la primera columna

    Parametros:
        filepath          (str)       : ruta al archivo .csv
        column            (str | None): nombre de la columna con las semillas
        remove_duplicates (bool)      : si True, elimina semillas repetidas

    Retorna:
        dict: resultado de _process_raw_values con claves adicionales:
              'filepath' y 'column_used'

    Lanza:
        FileNotFoundError: si el archivo no existe
        ValueError       : si la extension no es .csv o la columna no existe
    """
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"No se encontro el archivo: {filepath}")

    ext = os.path.splitext(filepath)[1].lower()
    if ext != ".csv":
        raise ValueError(f"Se esperaba un archivo .csv, se recibio '{ext}'")

    raw_values  = []
    column_used = None

    with open(filepath, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)

        # si el CSV no tiene cabecera, reader.fieldnames sera None
        if reader.fieldnames is None:
            raise ValueError("El archivo CSV esta vacio o no tiene cabecera.")

        headers_lower = [h.lower().strip() for h in reader.fieldnames]

        # determinar que columna usar
        if column is not None:
            # columna especificada por el usuario
            if column not in reader.fieldnames:
                raise ValueError(
                    f"La columna '{column}' no existe en el CSV. "
                    f"Columnas disponibles: {list(reader.fieldnames)}"
                )
            column_used = column

        elif "seed" in headers_lower:
            idx = headers_lower.index("seed")
            column_used = reader.fieldnames[idx]

        elif "semilla" in headers_lower:
            idx = headers_lower.index("semilla")
            column_used = reader.fieldnames[idx]

        else:
            # usar la primera columna como fallback
            column_used = reader.fieldnames[0]

        # leer los valores de la columna seleccionada
        for row in reader:
            val = row.get(column_used, "").strip()
            if val:
                raw_values.append(val)

    result = _process_raw_values(raw_values, remove_duplicates)
    result["filepath"]    = filepath
    result["column_used"] = column_used
    return result


# ─── INGRESO MANUAL POR CONSOLA ───────────────────────────────────────────────

def load_seeds_manual(remove_duplicates=False):
    """
    Solicita al usuario que ingrese semillas manualmente por consola.
    El ingreso termina cuando el usuario escribe 'fin', 'q' o deja la linea vacia.

    Parametros:
        remove_duplicates (bool): si True, elimina semillas repetidas

    Retorna:
        dict: resultado de _process_raw_values
    """
    print("\n  Ingreso manual de semillas")
    print("  Escriba una semilla por linea.")
    print("  Para terminar, escriba 'fin', 'q' o presione Enter sin escribir nada.")
    print("  " + "-" * 45)

    raw_values = []

    while True:
        try:
            entry = input("  Semilla: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  Ingreso interrumpido.")
            break

        # terminar si el usuario escribe fin, q o deja vacio
        if entry.lower() in ("", "fin", "q", "exit", "salir"):
            break

        raw_values.append(entry)

    result = _process_raw_values(raw_values, remove_duplicates)
    return result


# ─── FUNCION UNIFICADA ────────────────────────────────────────────────────────

def load_seeds(source, column=None, remove_duplicates=False):
    """
    Funcion unificada para cargar semillas desde cualquier fuente.

    Parametros:
        source            (str): 'manual', ruta a .txt o ruta a .csv
        column            (str): nombre de columna (solo para CSV)
        remove_duplicates (bool): si True, elimina semillas repetidas

    Retorna:
        dict con claves:
            - seeds   (list[int]): semillas validas listas para usar
            - errors  (list[str]): errores encontrados durante la carga
            - valid   (int)      : cantidad de semillas validas
            - invalid (int)      : cantidad de entradas invalidas
            - total   (int)      : total de entradas procesadas

    Ejemplos de uso:
        result = load_seeds("seeds/semillas.txt")
        result = load_seeds("seeds/semillas.csv", column="seed")
        result = load_seeds("manual")
    """
    if source == "manual":
        return load_seeds_manual(remove_duplicates)

    ext = os.path.splitext(source)[1].lower()

    if ext == ".txt":
        return load_seeds_txt(source, remove_duplicates)
    elif ext == ".csv":
        return load_seeds_csv(source, column, remove_duplicates)
    else:
        raise ValueError(
            f"Fuente no reconocida: '{source}'. "
            f"Use 'manual', una ruta a .txt o una ruta a .csv."
        )


# ─── REPORTE EN CONSOLA ───────────────────────────────────────────────────────

def print_load_report(result):
    """
    Muestra en consola un resumen del resultado de carga de semillas.

    Parametros:
        result (dict): resultado retornado por load_seeds o cualquier funcion de carga
    """
    print("\n" + "=" * 50)
    print("  REPORTE DE CARGA DE SEMILLAS")
    print("=" * 50)

    if "filepath" in result:
        print(f"  Archivo        : {result['filepath']}")
    if "column_used" in result:
        print(f"  Columna usada  : {result['column_used']}")

    print(f"  Entradas leidas: {result['total']}")
    print(f"  Validas        : {result['valid']}")
    print(f"  Invalidas      : {result['invalid']}")

    if result["errors"]:
        print("\n  Errores encontrados:")
        for err in result["errors"]:
            print(f"    - {err}")

    if result["seeds"]:
        preview = result["seeds"][:10]
        suffix  = f" ... ({len(result['seeds']) - 10} mas)" if len(result["seeds"]) > 10 else ""
        print(f"\n  Primeras semillas: {preview}{suffix}")
    else:
        print("\n  No se cargaron semillas validas.")

    print("=" * 50)