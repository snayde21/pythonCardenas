def es_variable(t):
    return isinstance(t, str) and t.startswith("?")


def resolver_valor(t, s):
    while es_variable(t) and t in s:
        t = s[t]
    return t


def unificar(a, b, s):
    a, b = resolver_valor(a, s), resolver_valor(b, s)
    if a == b:
        return s
    if es_variable(a):
        return {**s, a: b}
    if es_variable(b):
        return {**s, b: a}
    if isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b):
        for x, y in zip(a, b):
            s = unificar(x, y, s)
            if s is None:
                return None
        return s
    return None


def renombrar(t, n):
    if es_variable(t):
        return f"{t}_{n}"
    if isinstance(t, tuple):
        return tuple(renombrar(x, n) for x in t)
    return t


PERMISOS = {
    "administrador": ["gestionar_usuarios", "asignar_roles", "gestionar_alumnos",
                      "consultar_alumnos", "registrar_asistencia", "ver_reportes"],
    "lider": ["consultar_alumnos", "ver_reportes"],
    "entrenador": ["consultar_alumnos", "registrar_asistencia", "ver_reportes"],
    "psicologa": ["consultar_alumnos"],
}
HECHOS = [("permiso", r, a) for r, acciones in PERMISOS.items() for a in acciones]
REGLAS = [(("puede", "?u", "?a"),
           [("activo", "?u"), ("rol", "?u", "?r"), ("permiso", "?r", "?a")])]


def resolver(metas, base, s=None, n=0):
    s = {} if s is None else s
    if not metas:
        yield s
        return
    meta, resto = metas[0], metas[1:]
    for hecho in base + HECHOS:
        s2 = unificar(meta, hecho, s)
        if s2 is not None:
            yield from resolver(resto, base, s2, n + 1)
    for cabeza, cuerpo in REGLAS:
        s2 = unificar(meta, renombrar(cabeza, n), s)
        if s2 is not None:
            yield from resolver([renombrar(c, n) for c in cuerpo] + resto, base, s2, n + 1)


def puede(base, usuario, accion):
    return next(resolver([("puede", usuario, accion)], base), None) is not None


def acciones_de(base, usuario):
    return [resolver_valor("?x", s) for s in resolver([("puede", usuario, "?x")], base)]
