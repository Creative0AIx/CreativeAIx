"""Roda dentro do processo isolado (core/code_sandbox): prende o programa à pasta de trabalho dele.

É a segunda camada. Quem impede gravar fora é o Windows, pelo nível de integridade baixo do processo; aqui se barram
rede, outros programas e a leitura de arquivos da pessoa, que o Windows deixaria passar.
Uso: python -I -B sandbox_guard.py <pasta> <programa.py> [argumentos]
"""
import os
import runpy
import sys
import traceback

_CHANGES = {"os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.truncate", "os.chmod", "os.link", "os.symlink",
            "os.utime", "shutil.rmtree", "shutil.move", "shutil.copyfile", "shutil.copytree", "shutil.make_archive",
            "shutil.unpack_archive"}
_LOOKS = {"os.listdir", "os.scandir"}
_NEVER = ("subprocess.", "os.system", "os.exec", "os.spawn", "os.startfile", "os.posix_spawn", "os.kill", "socket.",
          "ctypes.dlopen", "ctypes.dlsym", "winreg.", "webbrowser.", "urllib.", "ftplib.", "smtplib.", "_winapi.")


def _folder(path):
    return os.path.normcase(os.path.realpath(path)) + os.sep


def _guard(work):
    python = {_folder(p) for p in (sys.prefix, sys.base_prefix, sys.exec_prefix)}

    def inside(path, folders):
        if isinstance(path, int):                          # arquivo já aberto
            return True
        full = os.path.normcase(os.path.realpath(os.fsdecode(path)))
        return any((full + os.sep).startswith(folder) for folder in folders)

    def watch(event, args):
        if event == "open":
            path, mode, flags = args
            if path is None:
                return
            writes = any(c in mode for c in "wax+") if isinstance(mode, str) else bool(
                isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC))
            if not inside(path, {work} if writes else {work, *python}):
                raise PermissionError(f"o programa só acessa a pasta dele: {path}")
        elif event in _CHANGES or event in _LOOKS:
            for path in args[:2]:
                if isinstance(path, (str, bytes, os.PathLike)) and not inside(
                        path, {work, *python} if event in _LOOKS else {work}):
                    raise PermissionError(f"o programa só acessa a pasta dele: {path}")
        elif event.startswith(_NEVER):
            raise PermissionError(f"não permitido aqui: {event}")

    return watch


def main():
    work, script = sys.argv[1], os.path.join(sys.argv[1], sys.argv[2])
    sys.argv = [sys.argv[2], *sys.argv[3:]]
    sys.path.insert(0, os.path.dirname(os.path.realpath(script)))
    name = os.path.splitext(os.path.basename(script))[0]
    tests = False
    if name.startswith("test"):                            # arquivo de testes sem chamada no fim ainda roda os testes
        with open(script, encoding="utf-8", errors="replace") as stream:
            source = stream.read()
        tests = "unittest" in source and "unittest.main" not in source
    import unittest
    sys.addaudithook(_guard(_folder(work)))
    if tests:
        unittest.main(module=name, argv=[name])
    try:
        runpy.run_path(script, run_name="__main__")
    except Exception as error:                             # o erro do programa, sem as linhas deste arquivo no meio
        trace = error.__traceback__
        while trace.tb_next and not trace.tb_frame.f_code.co_filename.startswith(work):
            trace = trace.tb_next
        traceback.print_exception(type(error), error, trace)
        sys.exit(1)


if __name__ == "__main__":
    main()
