"""Tocar, pausar e trocar de faixa pelo controle de mídia do Windows, com o estado real do player.

A tecla de mídia só alterna: "pause" com a música parada fazia tocar, e nada dizia se funcionou (o app avisava que não
tinha conseguido com a música já pausada). O Windows informa se cada player está tocando, então dá para pedir o estado
certo e conferir depois. Usa as interfaces do próprio sistema por ctypes, sem dependência nova.
"""
from __future__ import annotations

import ctypes
import threading
import time
import uuid
from ctypes import POINTER, byref, c_int32, c_ubyte, c_uint32, c_void_p, c_wchar_p

PLAYING, PAUSED = 4, 5
COMMANDS = {"play": 10, "pause": 11, "next": 16, "previous": 17}      # posição do método na interface da sessão
WAIT_S = 3.0
_MANAGER = "Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager"
_STATICS = "2050c4ee-11a0-57de-aed7-c97c70338245"
_ASYNC_INFO = "00000036-0000-0000-c000-000000000046"


class MediaUnavailable(RuntimeError):
    """O Windows não entregou o controle de mídia."""


def _guid(text: str):
    return (c_ubyte * 16).from_buffer_copy(uuid.UUID(text).bytes_le)


class _Com:
    """Ponteiro de interface do Windows: chama pelo número do método e se libera sozinho."""

    def __init__(self, pointer: c_void_p):
        if not pointer:
            raise MediaUnavailable("interface vazia")
        self.pointer = pointer

    def call(self, index: int, *args) -> None:
        table = ctypes.cast(self.pointer, POINTER(POINTER(c_void_p)))[0]
        method = ctypes.WINFUNCTYPE(c_int32, c_void_p, *(type(a) if not hasattr(a, "_obj") else c_void_p for a in args))
        code = method(table[index])(self.pointer, *args)
        if code < 0:
            raise MediaUnavailable(f"0x{code & 0xFFFFFFFF:08x}")

    def get(self, index: int, kind=c_void_p, *args):
        out = kind()
        self.call(index, *args, byref(out))
        return _Com(out) if kind is c_void_p else out.value

    def wait(self, kind=c_void_p, timeout: float = WAIT_S):
        """Resultado de uma operação assíncrona do Windows."""
        info, end = self.get(0, c_void_p, _ref(_guid(_ASYNC_INFO))), time.monotonic() + timeout
        while (status := info.get(7, c_int32)) == 0:
            if time.monotonic() > end:
                raise MediaUnavailable("sem resposta")
            time.sleep(0.02)
        if status != 1:
            raise MediaUnavailable(f"operação {status}")
        return self.get(8, kind)

    def __del__(self):
        try:
            table = ctypes.cast(self.pointer, POINTER(POINTER(c_void_p)))[0]
            ctypes.WINFUNCTYPE(c_uint32, c_void_p)(table[2])(self.pointer)
        except Exception:
            pass


def _ref(value):
    return ctypes.cast(ctypes.pointer(value), c_void_p)


def _text(pointer: _Com, index: int) -> str:
    raw = c_void_p()
    pointer.call(index, byref(raw))
    api = ctypes.windll.combase
    api.WindowsGetStringRawBuffer.restype, api.WindowsGetStringRawBuffer.argtypes = c_wchar_p, [c_void_p, c_void_p]
    api.WindowsDeleteString.argtypes = [c_void_p]
    text = api.WindowsGetStringRawBuffer(raw, None) or ""
    api.WindowsDeleteString(raw)
    return text


class Player:
    def __init__(self, session: _Com):
        self._session = session
        self.app = _text(session, 6)

    @property
    def state(self) -> int:
        return self._session.get(9).get(7, c_int32)

    def track(self) -> tuple:
        try:
            media = self._session.get(7).wait()
            return _text(media, 6), _text(media, 9)
        except MediaUnavailable:
            return ()

    def send(self, command: str) -> bool:
        return bool(self._session.get(COMMANDS[command]).wait(c_ubyte))


def players() -> list[Player]:
    """Os players que o Windows conhece agora; o que ele considera o atual vem primeiro."""
    api = ctypes.windll.combase
    name = c_void_p()
    api.WindowsCreateString.argtypes = [c_wchar_p, c_uint32, c_void_p]
    api.WindowsDeleteString.argtypes = [c_void_p]
    api.RoGetActivationFactory.argtypes = [c_void_p, c_void_p, c_void_p]
    api.WindowsCreateString(_MANAGER, len(_MANAGER), byref(name))
    factory = c_void_p()
    try:
        if api.RoGetActivationFactory(name, _ref(_guid(_STATICS)), byref(factory)) != 0:
            raise MediaUnavailable("controle de mídia ausente")
    finally:
        api.WindowsDeleteString(name)
    manager = _Com(factory).get(6).wait()
    listed = manager.get(7)
    found = [Player(listed.get(6, c_void_p, c_uint32(i))) for i in range(listed.get(7, c_uint32))]
    try:
        current = Player(manager.get(6)).app
    except MediaUnavailable:
        current = ""
    return sorted(found, key=lambda player: player.app != current)


def _choose(found: list, do: str, app: str):
    mine = [p for p in found if app and app.casefold() in p.app.casefold()]
    if app and not mine:
        return None
    wanted = PAUSED if do == "play" else PLAYING
    return next((p for p in mine or found if p.state == wanted), next(iter(mine or found), None))


def _control(do: str, app: str, find) -> dict:
    player = _choose(find(), do, app)
    if player is None:
        return {"ok": False, "sent": False, "reason": "sem_player"}
    goal = {"play": PLAYING, "pause": PAUSED}.get(do)
    before = player.state if goal else player.track()
    if goal and before == goal:
        return {"ok": True, "sent": False, "app": player.app}
    if not player.send(do):
        return {"ok": False, "sent": False, "app": player.app, "reason": "recusado"}
    end = time.monotonic() + WAIT_S
    while time.monotonic() < end:
        now = player.state if goal else player.track()
        if now == goal if goal else (now and now != before):
            return {"ok": True, "sent": True, "app": player.app}
        time.sleep(0.1)
    return {"ok": False, "sent": True, "app": player.app, "reason": "sem_confirmacao"}


def _isolated(work):
    """Em thread própria: a do app pode ter outro modelo de COM, e o Windows recusaria a chamada."""
    box = {}

    def run():
        ctypes.windll.combase.RoInitialize(1)
        try:
            box["value"] = work()
        except (MediaUnavailable, OSError, AttributeError) as error:
            box["error"] = error
        finally:
            import gc
            gc.collect()                      # solta as interfaces antes de encerrar o COM desta thread
            ctypes.windll.combase.RoUninitialize()

    thread = threading.Thread(target=run, name="media-session", daemon=True)
    thread.start()
    thread.join(WAIT_S * 4)
    if "value" not in box:
        raise MediaUnavailable(str(box.get("error", "sem resposta")))
    return box["value"]


def control(do: str, app: str = "", find=None) -> dict:
    """do: play | pause | next | previous. -> {"ok", "sent", "app", "reason"}; ok só com o estado conferido."""
    if do not in COMMANDS:
        raise ValueError(do)
    return _control(do, app, find) if find else _isolated(lambda: _control(do, app, players))


def states() -> list:
    """[(app, tocando?)] de cada player, para conferir de fora."""
    return _isolated(lambda: [(p.app, p.state == PLAYING) for p in players()])


def sound() -> tuple:
    """(volume de 0 a 1, está mudo?) da saída de som padrão."""
    def read():
        out = c_void_p()
        create = ctypes.windll.ole32.CoCreateInstance
        create.argtypes = [c_void_p, c_void_p, c_uint32, c_void_p, c_void_p]
        if create(_ref(_guid("bcde0395-e52f-467c-8e3d-c4579291692e")), None, 23,
                  _ref(_guid("a95664d2-9614-4f35-a746-de8db63617e6")), byref(out)) != 0:
            raise MediaUnavailable("saída de som ausente")
        device = _Com(out).get(4, c_void_p, c_int32(0), c_int32(1))
        volume = device.get(3, c_void_p, _ref(_guid("5cdf2c82-841e-4546-9722-0cf74078229a")), c_uint32(23), c_void_p())
        return round(volume.get(9, ctypes.c_float), 3), bool(volume.get(15, c_int32))
    return _isolated(read)
