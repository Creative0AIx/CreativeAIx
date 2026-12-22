"""
Precisão do "clicar no que foi pedido": telas sintéticas com alvos conhecidos, localizadas pelo VisionEngine real.

Nada é capturado do computador e o mouse não se move: as telas são desenhadas em memória (1920x1080, fontes e ícones
do Windows) e entregues ao motor no lugar de pyautogui.screenshot. Só o caminho do MODELO é medido (o OCR local,
grátis, roda antes dele no app e não muda entre as variantes).

    python app/scripts/eval_grounding.py --save-scenes PASTA                    # só desenha (sem custo)
    python app/scripts/eval_grounding.py --allow-paid --usd 1 --variants antes,atual,haiku

Variantes: "atual" é o motor como está; "antes" força a captura reduzida para 1280 (com o zoom em seguida);
"haiku" troca só o modelo. O relatório vai para app/reports/ (fora do git).
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
W, H = 1920, 1080
# nome -> (modelo: "" = o de config.yaml, maior lado da imagem enviada; None = o que o motor decidir)
VARIANTS = {"antes": ("", 1280), "atual": ("", None), "haiku": ("claude-haiku-5-5", None)}
ICONS = {"novo": "\uE710", "atualizar": "\uE72C", "clipe": "\uE723", "imprimir": "\uE749", "config": "\uE713",
         "lixeira": "\uE74D", "estrela": "\uE734", "salvar": "\uE74E", "copiar": "\uE8C8", "colar": "\uE77F",
         "desfazer": "\uE7A7", "refazer": "\uE7A6", "voltar": "\uE72B", "avancar": "\uE72A", "ajuda": "\uE897",
         "fechar": "\uE711"}


class Canvas:
    """Desenho com registro dos retângulos que viram alvos."""

    def __init__(self):
        from PySide6.QtGui import QColor, QImage, QPainter
        self.image = QImage(W, H, QImage.Format_RGB32)
        self.image.fill(QColor("#f3f3f3"))
        self.paint = QPainter(self.image)
        self.paint.setRenderHint(QPainter.TextAntialiasing)

    def box(self, x, y, w, h, fill="", line="", radius=0):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QColor, QPen
        self.paint.setBrush(QColor(fill) if fill else Qt.NoBrush)
        self.paint.setPen(QPen(QColor(line)) if line else Qt.NoPen)
        self.paint.drawRoundedRect(x, y, w, h, radius, radius)
        return (x, y, w, h)

    def text(self, x, y, value, size=14, color="#1b1b1b", family="Segoe UI", bold=False):
        """y é o topo da linha; devolve o retângulo ocupado pelo texto."""
        from PySide6.QtGui import QColor, QFont, QFontMetrics
        font = QFont(family)
        font.setPixelSize(size)
        font.setBold(bold)
        metrics = QFontMetrics(font)
        self.paint.setFont(font)
        self.paint.setPen(QColor(color))
        self.paint.drawText(x, y + metrics.ascent(), value)
        return (x, y, metrics.horizontalAdvance(value), metrics.height())

    def icon(self, x, y, name, size=16, color="#333333"):
        self.text(x, y, ICONS[name], size, color, family="Segoe MDL2 Assets")
        return (x, y, size, size)

    def window(self, title):
        self.box(0, 0, W, 32, "#e7e7e7")
        self.text(12, 6, title, 13)
        self.box(0, H - 48, W, 48, "#202020")          # barra de tarefas
        for i in range(9):
            self.box(820 + i * 44, H - 36, 24, 24, "#4a78b5", radius=4)

    def done(self):
        from PIL import Image
        from PySide6.QtCore import QBuffer, QIODevice
        self.paint.end()
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        self.image.save(buffer, "PNG")
        return Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGB")


def mail_scene():
    c, t = Canvas(), {}
    c.window("Correio — Caixa de entrada")
    c.box(0, 32, W, 48, "#fafafa")
    c.box(20, 42, 92, 28, "#0f6cbd", radius=4)
    c.icon(30, 48, "novo", 14, "#ffffff")
    c.text(52, 47, "Novo", 14, "#ffffff")
    c.icon(132, 48, "atualizar")
    t["o botão de anexar (ícone de clipe) na barra de ferramentas"] = c.icon(176, 48, "clipe")
    c.icon(220, 48, "imprimir")
    c.icon(1878, 48, "config")
    for i, name in enumerate(("Caixa de entrada", "Enviados", "Rascunhos", "Lixeira", "Spam", "Arquivados")):
        rect = c.text(28, 100 + i * 36, name, 14, bold=i == 0)
        if name == "Rascunhos":
            t["a pasta Rascunhos na barra lateral"] = (8, rect[1] - 6, 220, rect[3] + 12)
    mails = (("Ana Souza", "Reunião de quinta"), ("Carlos Dias", "Orçamento revisado"),
             ("Marina Costa", "Fotos do evento"), ("Loja Central", "Seu pedido foi enviado"),
             ("Paulo Lima", "Contrato assinado"), ("Financeiro", "Fatura de novembro"),
             ("Bruno Alves", "Plano de férias"), ("Financeiro", "Fatura de dezembro"),
             ("Rita Melo", "Convite de aniversário"), ("Suporte", "Chamado 4821 resolvido"),
             ("João Pires", "Relatório semanal"), ("Marcos Paulo", "Carona amanhã"))
    for i, (sender, subject) in enumerate(mails):
        y = 96 + i * 44
        c.box(240, y, W - 240, 43, "#ffffff")
        check = c.box(258, y + 14, 15, 15, line="#777777", radius=2)
        star = c.icon(290, y + 14, "estrela", 15, "#8a8a8a")
        c.text(324, y + 12, sender, 14, bold=i < 3)
        line = c.text(560, y + 12, subject, 14)
        c.text(1780, y + 12, f"{8 + i:02d}:1{i % 10}", 12, "#666666")
        trash = c.icon(1864, y + 14, "lixeira", 15)
        if sender == "Marina Costa":
            t["o ícone de estrela na linha do e-mail de Marina Costa"] = star
        if sender == "Paulo Lima":
            t["o ícone de lixeira na linha do e-mail de Paulo Lima"] = trash
        if subject == "Fatura de dezembro":
            t["o e-mail com o assunto 'Fatura de dezembro'"] = line
        if sender == "Bruno Alves":
            t["a caixa de seleção do e-mail de Bruno Alves"] = check
    t["o link 'Mostrar mais' no fim da lista"] = c.text(560, 96 + 12 * 44 + 14, "Mostrar mais", 13, "#0f6cbd")
    return c.done(), t


def settings_scene():
    c, t = Canvas(), {}
    c.window("Configurações do aplicativo")
    c.text(360, 64, "Preferências", 24, bold=True)
    t["o ícone de ajuda (interrogação) no canto superior direito"] = c.icon(1832, 52, "ajuda")
    c.icon(1872, 52, "config")
    rows = ("Notificações por e-mail", "Sons do sistema", "Atualizar automaticamente", "Modo compacto",
            "Mostrar prévia das mensagens", "Enviar relatórios de erro")
    for i, name in enumerate(rows):
        y = 130 + i * 52
        c.box(360, y, 900, 44, "#ffffff", radius=6)
        c.text(380, y + 12, name, 14)
        toggle = c.box(1196, y + 12, 40, 20, "#0f6cbd" if i % 2 else "#bbbbbb", radius=10)
        c.box(1200 + (20 if i % 2 else 0), y + 15, 14, 14, "#ffffff", radius=7)
        if name in ("Modo compacto", "Sons do sistema"):
            t[f"o interruptor de '{name}'"] = toggle
    c.text(360, 460, "Tema", 16, bold=True)
    for i, name in enumerate(("Claro", "Escuro", "Sistema")):
        y = 492 + i * 30
        radio = c.box(362, y + 2, 14, 14, "#ffffff", "#555555", radius=7)
        c.text(386, y, name, 13)
        if name == "Escuro":
            t["a opção de tema 'Escuro' (botão redondo)"] = (radio[0], radio[1], 70, radio[3])
    c.box(980, 620, 100, 34, "#ffffff", "#999999", 4)
    c.text(1003, 627, "Cancelar", 14)
    t["o botão 'Salvar alterações'"] = c.box(1096, 620, 164, 34, "#0f6cbd", radius=4)
    c.text(1120, 627, "Salvar alterações", 14, "#ffffff")
    t["o link 'Política de privacidade' no rodapé da página"] = c.text(360, 990, "Política de privacidade", 12,
                                                                        "#0f6cbd")
    c.text(540, 990, "Termos de uso", 12, "#0f6cbd")
    return c.done(), t


def sheet_scene():
    c, t = Canvas(), {}
    c.window("orcamento.xlsx — Planilha")
    c.box(0, 32, W, 44, "#fafafa")
    for i, name in enumerate(("salvar", "imprimir", "copiar", "colar", "desfazer", "refazer")):
        rect = c.icon(24 + i * 38, 46, name)
        if name in ("desfazer", "imprimir"):
            t[f"o botão {name} (ícone na barra de ferramentas)"] = rect
    heads = ("Mês", "Receita", "Despesa", "Lucro", "Meta", "Total", "Observação")
    months = ("Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro",
              "Novembro", "Dezembro")
    for col, name in enumerate(heads):
        x = 40 + col * 110
        head = c.box(x, 100, 110, 22, "#e1efe6", "#bbbbbb")
        c.text(x + 6, 103, name, 12, bold=True)
        if name == "Meta":
            t["o cabeçalho da coluna 'Meta'"] = head
        for row, month in enumerate(months):
            y = 122 + row * 22
            cell = c.box(x, y, 110, 22, "#ffffff", "#d0d0d0")
            value = month if col == 0 else ("" if col == 6 else f"{(row * 317 + col * 911) % 9000 + 1000}")
            c.text(x + 6, y + 3, value, 12)
            if (month, name) == ("Março", "Receita"):
                t["a célula da coluna Receita na linha de Março"] = cell
            if (month, name) == ("Outubro", "Despesa"):
                t["a célula da coluna Despesa na linha de Outubro"] = cell
    for i, name in enumerate(("Janeiro", "Resumo", "Gráficos")):
        tab = c.box(40 + i * 96, 996, 92, 24, "#ffffff", "#bbbbbb")
        c.text(52 + i * 96, 1000, name, 12)
        if name == "Resumo":
            t["a aba de planilha 'Resumo' no rodapé da janela"] = tab
    return c.done(), t


def browser_scene():
    c, t = Canvas(), {}
    c.window("")
    for i, name in enumerate(("Notícias", "previsão do tempo - Pesquisa")):
        x = 8 + i * 248
        c.box(x, 4, 240, 30, "#ffffff" if i else "#d6d6d6", radius=6)
        c.text(x + 12, 10, name, 12)
        close = c.icon(x + 214, 13, "fechar", 10)
        if name == "Notícias":
            t["o X que fecha a aba 'Notícias'"] = close
    c.box(0, 34, W, 44, "#ffffff")
    t["o botão de voltar do navegador"] = c.icon(20, 48, "voltar")
    c.icon(60, 48, "avancar")
    t["o botão de recarregar a página"] = c.icon(100, 48, "atualizar")
    c.box(140, 40, 1600, 32, "#f0f0f0", radius=16)
    c.text(160, 47, "buscador.example/search?q=previsão+do+tempo", 13, "#444444")
    t["o ícone de favoritar (estrela) na barra de endereço"] = c.icon(1710, 48, "estrela")
    c.box(0, 78, W, H - 126, "#ffffff")
    for i, name in enumerate(("Todas", "Imagens", "Vídeos", "Mapas", "Notícias")):
        rect = c.text(200 + i * 92, 100, name, 13, "#1a73e8" if not i else "#555555")
        if name == "Imagens":
            t["a aba 'Imagens' dos resultados da pesquisa"] = rect
    results = (("Patrocinado", "Previsão premium 15 dias — Assine agora"),
               ("climahoje.example", "Previsão do tempo para hoje e amanhã"),
               ("meteo.example", "Tempo agora: temperatura e chuva"),
               ("tempo.example", "Radar de chuva ao vivo"))
    for i, (site, title) in enumerate(results):
        y = 140 + i * 96
        c.text(200, y, site, 12, "#202124", bold=site == "Patrocinado")
        rect = c.text(200, y + 20, title, 18, "#1a0dab")
        c.text(200, y + 48, "Temperatura, umidade, vento e chance de chuva atualizados a cada hora.", 13, "#4d5156")
        if i == 1:
            t["o primeiro resultado orgânico da pesquisa (não patrocinado)"] = rect
    return c.done(), t


def scenes():
    return [fn() for fn in (mail_scene, settings_scene, sheet_scene, browser_scene)]


def hit(point, rect, slack=3):
    x, y, w, h = rect
    return x - slack <= point[0] <= x + w + slack and y - slack <= point[1] <= y + h + slack


def run(names, usd, built):
    import pyautogui
    from core import vision
    from core.lab_budget import Budget, RequestLimit, budget_scope
    budget = Budget(usd=usd, seconds=1800, calls=400, tokens=4_000_000, cancel=threading.Event())
    rows, current = [], {}

    def fake_screenshot(region=None):
        x, y, w, h = region or (0, 0, W, H)
        return current["image"].crop((x, y, x + w, y + h))

    with budget_scope(budget), patch.object(pyautogui, "screenshot", fake_screenshot):
        for name in names:
            model, side = VARIANTS[name]
            engine = vision.VisionEngine()
            engine.screen_w, engine.screen_h = W, H
            if model:
                engine.model = model
            if side:
                capture = engine._capture
                engine._capture = lambda region=None, max_side=None, _c=capture, _s=side: _c(region, max_side=_s)
            for index, (image, targets) in enumerate(built):
                current["image"] = image
                for desc, rect in targets.items():
                    spent, calls, started = budget.spent, budget.calls, time.perf_counter()
                    try:
                        found = engine._locate(desc, None)
                    except RequestLimit as stop:
                        return rows, str(stop), budget
                    point = (found.get("x", -1), found.get("y", -1))
                    rows.append({"variante": name, "cena": index, "alvo": desc, "ok": bool(found.get("found"))
                                 and hit(point, rect), "achou": bool(found.get("found")), "ponto": point,
                                 "alvo_px": rect, "segundos": round(time.perf_counter() - started, 2),
                                 "usd": round(budget.spent - spent, 5), "chamadas": budget.calls - calls,
                                 "erro": str(found.get("message", "")) if found.get("error") else ""})
                    if budget.stop:
                        return rows, budget.stop, budget
    return rows, "", budget


def summarize(rows):
    out = {}
    for name in dict.fromkeys(r["variante"] for r in rows):
        part = [r for r in rows if r["variante"] == name]
        times = sorted(r["segundos"] for r in part)
        out[name] = {"alvos": len(part), "acertos": sum(r["ok"] for r in part),
                     "chamadas": sum(r["chamadas"] for r in part), "p50_s": times[len(times) // 2],
                     "p90_s": times[int(len(times) * .9)], "usd_por_alvo": round(sum(r["usd"] for r in part) / len(part), 5),
                     "erros": sum(bool(r["erro"]) for r in part)}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--allow-paid", action="store_true", help="obrigatório para chamar o modelo (cobrado)")
    parser.add_argument("--usd", type=float, default=1.0, help="teto rígido de gasto")
    parser.add_argument("--variants", default="atual")
    parser.add_argument("--save-scenes", default="", help="grava as telas com os alvos marcados e sai")
    args = parser.parse_args()
    names = [n for n in args.variants.split(",") if n]
    if any(n not in VARIANTS for n in names):
        parser.error("variantes: " + ", ".join(VARIANTS))
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication.instance() or QGuiApplication([])
    built = scenes()
    if args.save_scenes:
        from PIL import ImageDraw
        folder = Path(args.save_scenes)
        folder.mkdir(parents=True, exist_ok=True)
        for index, (image, targets) in enumerate(built):
            marked = image.copy()
            draw = ImageDraw.Draw(marked)
            for x, y, w, h in targets.values():
                draw.rectangle((x - 3, y - 3, x + w + 3, y + h + 3), outline="red", width=2)
            marked.save(folder / f"cena{index}.png")
        print(f"{len(built)} telas, {sum(len(t) for _, t in built)} alvos em {folder}")
        return
    if not args.allow_paid:
        parser.error("use --allow-paid: cada chamada é cobrada pelo provedor")
    from dotenv import load_dotenv
    load_dotenv(APP.parent / ".env")
    load_dotenv(APP / ".env")
    rows, stopped, budget = run(names, args.usd, built)
    report = {"inicio": datetime.now().isoformat(timespec="seconds"), "gasto_usd": round(budget.spent, 4),
              "parou": stopped, "resumo": summarize(rows), "linhas": rows}
    out = APP / "reports" / f"eval_grounding-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("gasto_usd", "parou", "resumo")}, ensure_ascii=False, indent=1))
    for r in rows:
        if not r["ok"]:
            print("  ERROU", r["variante"], "|", r["alvo"], "| ponto", r["ponto"], "alvo", r["alvo_px"], r["erro"][:80])
    print("relatório:", out.relative_to(APP.parent))


if __name__ == "__main__":
    main()
