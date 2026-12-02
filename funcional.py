from functools import reduce
from typing import NamedTuple


class Asistencia(NamedTuple):
    alumno_id: int
    fecha: str
    presente: bool


def registrar(historial, nueva):
    otros = filter(lambda a: (a.alumno_id, a.fecha) != (nueva.alumno_id, nueva.fecha), historial)
    return (*otros, nueva)


def de_alumno(historial, alumno_id):
    return tuple(filter(lambda a: a.alumno_id == alumno_id, historial))


def porcentaje(historial):
    if not historial:
        return 0.0
    presentes = reduce(lambda total, a: total + int(a.presente), historial, 0)
    return round(100 * presentes / len(historial), 1)


def reporte(historial, ids):
    return dict(map(lambda i: (i, porcentaje(de_alumno(historial, i))), ids))


def en_riesgo(rep, minimo=70):
    return sorted(i for i, p in rep.items() if p < minimo)
