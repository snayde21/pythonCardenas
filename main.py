from getpass import getpass

from sistema import Academia


def pedir(*campos):
    return [input(f"{c}: ").strip() for c in campos]


def op_crear_usuario(ac, u):
    datos = pedir("Usuario", "Nombre", "Rol (administrador/lider/entrenador/psicologa)")
    ac.crear_usuario(u, *datos, getpass("Clave: "))


def op_listar_usuarios(ac, u):
    for fila in ac.listar_usuarios(u):
        print(fila)


def op_registrar_alumno(ac, u):
    a = ac.registrar_alumno(u, *pedir("Nombre", "Nacimiento (AAAA-MM-DD)", "Categoria",
                                      "Tutor", "Telefono"))
    print("Registrado con id", a.id)


def op_consultar(ac, u):
    for a in ac.consultar_alumnos(u, pedir("Buscar nombre (vacio = todos)")[0]):
        print(vars(a))


def op_actualizar(ac, u):
    id, campo, valor = pedir("Id", "Campo (nombre/nacimiento/categoria/tutor/telefono)", "Valor")
    if campo not in ("nombre", "nacimiento", "categoria", "tutor", "telefono"):
        raise ValueError("Campo no valido")
    ac.actualizar_alumno(u, int(id), **{campo: valor})


def op_asistencia(ac, u):
    id, fecha, p = pedir("Id alumno", "Fecha (AAAA-MM-DD)", "Presente (s/n)")
    if p.lower() not in ("s", "n"):
        raise ValueError("Responda s o n")
    ac.registrar_asistencia(u, int(id), fecha, p.lower() == "s")


OPCIONES = {
    "1": ("Crear usuario", op_crear_usuario),
    "2": ("Listar usuarios", op_listar_usuarios),
    "3": ("Cambiar nombre de usuario", lambda a, u: a.actualizar_usuario(u, *pedir("Usuario", "Nombre"))),
    "4": ("Asignar rol", lambda a, u: a.asignar_rol(u, *pedir("Usuario", "Rol"))),
    "5": ("Desactivar usuario", lambda a, u: a.desactivar_usuario(u, *pedir("Usuario"))),
    "6": ("Registrar alumno", op_registrar_alumno),
    "7": ("Consultar alumnos", op_consultar),
    "8": ("Actualizar alumno", op_actualizar),
    "9": ("Registrar asistencia", op_asistencia),
    "10": ("Reporte de asistencia", lambda a, u: print(a.reporte(u).to_string(index=False))),
}


def main():
    ac = Academia()
    try:
        if not ac.usuarios:
            print("Primer uso: cree el administrador")
            ac.crear_primer_admin(*pedir("Usuario", "Nombre"), getpass("Clave (min. 8): "))
        usuario = ac.iniciar_sesion(pedir("Usuario")[0], getpass("Clave: "))
    except ValueError as e:
        return print("Error:", e)
    if not usuario:
        return print("Credenciales incorrectas")
    while True:
        print()
        for k, (texto, _) in OPCIONES.items():
            print(f"{k}. {texto}")
        eleccion = input("0. Salir\n> ").strip()
        if eleccion == "0":
            break
        try:
            OPCIONES[eleccion][1](ac, usuario)
            print("Listo")
        except (ValueError, PermissionError, KeyError) as e:
            print("Error:", e)


if __name__ == "__main__":
    main()
