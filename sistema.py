import hashlib
import hmac
import json
import os
from datetime import date

import pandas as pd

import funcional as f
import logico as l


def _hash(clave, sal):
    return hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(sal), 200_000).hex()


class Persona:
    def __init__(self, nombre):
        if not nombre.strip():
            raise ValueError("El nombre es obligatorio")
        self.nombre = nombre.strip()


class Usuario(Persona):
    def __init__(self, usuario, nombre, rol, sal, clave_hash, activo=True):
        super().__init__(nombre)
        self.usuario, self.rol, self.sal = usuario, rol, sal
        self.clave_hash, self.activo = clave_hash, activo


class Alumno(Persona):
    def __init__(self, id, nombre, nacimiento, categoria, tutor, telefono):
        super().__init__(nombre)
        date.fromisoformat(nacimiento)
        self.id, self.nacimiento, self.categoria = id, nacimiento, categoria
        self.tutor, self.telefono = tutor, telefono


class Academia:
    def __init__(self, ruta="datos.json"):
        self.ruta, self.usuarios, self.alumnos, self.historial = ruta, {}, {}, ()
        if os.path.exists(ruta):
            with open(ruta, encoding="utf-8") as archivo:
                d = json.load(archivo)
            self.usuarios = {u["usuario"]: Usuario(**u) for u in d["usuarios"]}
            self.alumnos = {a["id"]: Alumno(**a) for a in d["alumnos"]}
            self.historial = tuple(f.Asistencia(*a) for a in d["asistencias"])

    def guardar(self):
        d = {"usuarios": [vars(u) for u in self.usuarios.values()],
             "alumnos": [vars(a) for a in self.alumnos.values()],
             "asistencias": [list(a) for a in self.historial]}
        with open(self.ruta, "w", encoding="utf-8") as archivo:
            json.dump(d, archivo, ensure_ascii=False, indent=2)

    def _base(self):
        base = [("rol", u.usuario, u.rol) for u in self.usuarios.values()]
        return base + [("activo", u.usuario) for u in self.usuarios.values() if u.activo]

    def exigir(self, actor, accion):
        if actor is None or not l.puede(self._base(), actor.usuario, accion):
            raise PermissionError(f"No tiene permiso para: {accion}")

    def iniciar_sesion(self, usuario, clave):
        u = self.usuarios.get(usuario)
        if u and u.activo and hmac.compare_digest(u.clave_hash, _hash(clave, u.sal)):
            return u
        return None

    def crear_primer_admin(self, usuario, nombre, clave):
        if self.usuarios:
            raise PermissionError("Ya existen usuarios")
        return self._nuevo_usuario(usuario, nombre, "administrador", clave)

    def crear_usuario(self, actor, usuario, nombre, rol, clave):
        self.exigir(actor, "gestionar_usuarios")
        return self._nuevo_usuario(usuario, nombre, rol, clave)

    def _nuevo_usuario(self, usuario, nombre, rol, clave):
        if not usuario or usuario.startswith("?") or usuario in self.usuarios:
            raise ValueError("Usuario no valido o repetido")
        if rol not in l.PERMISOS:
            raise ValueError("Rol no valido")
        if len(clave) < 8:
            raise ValueError("La clave requiere 8 caracteres o mas")
        sal = os.urandom(16).hex()
        self.usuarios[usuario] = u = Usuario(usuario, nombre, rol, sal, _hash(clave, sal))
        self.guardar()
        return u

    def listar_usuarios(self, actor):
        self.exigir(actor, "gestionar_usuarios")
        return [(u.usuario, u.nombre, u.rol, u.activo) for u in self.usuarios.values()]

    def actualizar_usuario(self, actor, usuario, nombre):
        self.exigir(actor, "gestionar_usuarios")
        self.usuarios[usuario].nombre = Persona(nombre).nombre
        self.guardar()

    def asignar_rol(self, actor, usuario, rol):
        self.exigir(actor, "asignar_roles")
        if rol not in l.PERMISOS:
            raise ValueError("Rol no valido")
        if usuario == actor.usuario:
            raise ValueError("No puede cambiar su propio rol")
        self.usuarios[usuario].rol = rol
        self.guardar()

    def desactivar_usuario(self, actor, usuario):
        self.exigir(actor, "gestionar_usuarios")
        if usuario == actor.usuario:
            raise ValueError("No puede desactivarse a si mismo")
        self.usuarios[usuario].activo = False
        self.guardar()

    def registrar_alumno(self, actor, nombre, nacimiento, categoria, tutor, telefono):
        self.exigir(actor, "gestionar_alumnos")
        if any(a.nombre.lower() == nombre.strip().lower() and a.nacimiento == nacimiento
               for a in self.alumnos.values()):
            raise ValueError("Alumno duplicado")
        nuevo = Alumno(max(self.alumnos, default=0) + 1, nombre, nacimiento,
                       categoria, tutor, telefono)
        self.alumnos[nuevo.id] = nuevo
        self.guardar()
        return nuevo

    def consultar_alumnos(self, actor, texto=""):
        self.exigir(actor, "consultar_alumnos")
        return [a for a in self.alumnos.values() if texto.lower() in a.nombre.lower()]

    def actualizar_alumno(self, actor, id, **cambios):
        self.exigir(actor, "gestionar_alumnos")
        datos = {**vars(self.alumnos[id]), **cambios, "id": id}
        self.alumnos[id] = Alumno(**datos)
        self.guardar()

    def registrar_asistencia(self, actor, id, fecha, presente):
        self.exigir(actor, "registrar_asistencia")
        if id not in self.alumnos:
            raise ValueError("Alumno inexistente")
        date.fromisoformat(fecha)
        self.historial = f.registrar(self.historial, f.Asistencia(id, fecha, presente))
        self.guardar()

    def reporte(self, actor):
        self.exigir(actor, "ver_reportes")
        rep = f.reporte(self.historial, self.alumnos)
        filas = [{"id": i, "alumno": a.nombre, "categoria": a.categoria,
                  "sesiones": len(f.de_alumno(self.historial, i)), "asistencia_%": rep[i]}
                 for i, a in self.alumnos.items()]
        return pd.DataFrame(filas)
