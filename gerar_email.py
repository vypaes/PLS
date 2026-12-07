"""Gera o e-mail de relatorio PLS Empilhadeiras (semanal ou mensal) a partir de um JSON de dados.
Uso: python gerar_email.py dados.json saida.html [--pdf relatorio.pdf] [--logo-inline caminho.png]
"""
import json, sys, base64, re

OR = "#ee6723"; GR = "#1b1d20"; GR2 = "#25282b"; MUT = "#5c6167"; LI = "#f4f4f2"
UP = "#1e8e3e"; DOWN = "#d93025"
FONT = "Montserrat,Segoe UI,Arial,sans-serif"
HFONT = "Saira,Arial Narrow,Arial,sans-serif"


def fmt(n, dec=0, suf=""):
    if n is None:
        return "—"
    s = f"{n:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s + suf


def delta(cur, prev, invert=False):
    if cur is None or prev in (None, 0):
        return f'<span style="color:{MUT};font-size:12px;">sem comparação</span>'
    p = (cur - prev) / prev * 100
    good = (p >= 0) != invert
    if abs(p) < 0.05:
        return f'<span style="color:{MUT};font-size:12px;">= estável</span>'
    arrow = "▲" if p > 0 else "▼"
    col = UP if good else DOWN
    return f'<span style="color:{col};font-size:12px;font-weight:700;">{arrow} {fmt(abs(p),1)}%</span>'


def kpi(label, cur, prev, dec=0, suf="", invert=False):
    return f'''<td width="25%" valign="top" style="padding:6px;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#fff;border:1px solid #e4e4e0;border-radius:10px;border-top:3px solid {OR};">
   <tr><td style="padding:14px 12px 12px;font-family:{FONT};">
    <div style="font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:{MUT};font-weight:600;">{label}</div>
    <div style="font-family:{HFONT};font-size:28px;line-height:1.1;font-weight:700;color:{GR};margin:6px 0 4px;">{fmt(cur,dec,suf)}</div>
    {delta(cur, prev, invert)}
   </td></tr></table></td>'''


def kpi_row(items):
    cells = "".join(kpi(*i) for i in items)
    pad = "".join('<td width="25%"></td>' for _ in range(4 - len(items)))
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>{cells}{pad}</tr></table>'


def section(num, title, subtitle, body):
    return f'''<tr><td style="padding:26px 28px 6px;">
 <table role="presentation" cellpadding="0" cellspacing="0"><tr>
  <td style="background:{OR};color:#fff;font-family:{HFONT};font-weight:700;font-size:14px;width:28px;height:28px;text-align:center;border-radius:50%;">{num}</td>
  <td style="padding-left:10px;font-family:{HFONT};font-size:20px;font-weight:700;color:{GR};text-transform:uppercase;letter-spacing:.02em;">{title}</td>
 </tr></table>
 <div style="font-family:{FONT};font-size:13px;color:{MUT};margin:6px 0 10px;">{subtitle}</div>
 {body}
</td></tr>'''


def table(headers, rows, aligns):
    th = "".join(f'<th align="{a}" style="padding:9px 10px;font-family:{FONT};font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:#fff;background:{GR2};">{h}</th>' for h, a in zip(headers, aligns))
    trs = ""
    for i, r in enumerate(rows):
        bg = "#fff" if i % 2 == 0 else "#fafaf8"
        tds = "".join(f'<td align="{a}" style="padding:9px 10px;font-family:{FONT};font-size:13px;color:{GR};border-bottom:1px solid #eee;background:{bg};">{c}</td>' for c, a in zip(r, aligns))
        trs += f"<tr>{tds}</tr>"
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-radius:8px;overflow:hidden;border:1px solid #e4e4e0;"><tr>{th}</tr>{trs}</table>'


def bars(rows):
    """rows: [(label, value)] -> barras horizontais simples em tabela (funciona em qualquer cliente de e-mail)."""
    mx = max((v for _, v in rows), default=1) or 1
    out = ""
    for lab, v in rows:
        w = max(2, round(v / mx * 100))
        out += f'''<tr><td width="34%" style="padding:5px 8px 5px 0;font-family:{FONT};font-size:12px;color:{GR};">{lab}</td>
<td style="padding:5px 0;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
<td width="{w}%" style="background:{OR};height:14px;border-radius:3px;font-size:0;">&nbsp;</td><td style="font-size:0;">&nbsp;</td></tr></table></td>
<td width="12%" align="right" style="padding:5px 0 5px 8px;font-family:{FONT};font-size:12px;font-weight:700;color:{GR};">{fmt(v)}</td></tr>'''
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{out}</table>'


def note(text):
    return f'<div style="margin-top:10px;padding:10px 12px;background:#fff6f0;border-left:3px solid {OR};font-family:{FONT};font-size:12px;color:{GR};border-radius:4px;">{text}</div>'


def outlookify(html):
    """Outlook ignora background em CSS: repete a cor como atributo bgcolor em table/td/th."""
    def fix(m):
        tag = m.group(0)
        if "bgcolor=" in tag:
            return tag
        c = re.search(r"background:(#[0-9a-fA-F]{3,6})", tag)
        return tag[:-1] + f' bgcolor="{c.group(1)}">' if c else tag
    return re.sub(r"<(?:td|th|table)\b[^>]*>", fix, html)


def analise_block(a):
    """a = {bom:[...], atencao:[...], manter:[...], fazer:[[tarefa, meta, onde], ...], meta_mes: str}"""
    def lista(titulo, cor, icone, itens):
        if not itens:
            return ""
        li = "".join(f'<tr><td valign="top" style="padding:5px 8px 5px 0;color:{cor};font-size:14px;line-height:1.4;font-weight:700;">{icone}</td><td style="padding:5px 0;font-family:{FONT};font-size:13px;color:{GR};line-height:1.5;">{t}</td></tr>' for t in itens)
        return f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:10px;background:#ffffff;border:1px solid #e4e4e0;border-left:4px solid {cor};" bgcolor="#ffffff"><tr><td style="padding:12px 14px;">
<div style="font-family:{HFONT};font-size:15px;font-weight:700;color:{cor};text-transform:uppercase;letter-spacing:.03em;margin-bottom:4px;">{titulo}</div>
<table role="presentation" cellpadding="0" cellspacing="0">{li}</table></td></tr></table>'''
    out = lista("O que foi bom", UP, "✓", a.get("bom")) + lista("O que precisa de atenção", DOWN, "!", a.get("atencao")) + lista("Continue fazendo", OR, "↻", a.get("manter"))
    if a.get("fazer"):
        rows = [(f"<b>{t}</b>", m, o) for t, m, o in a["fazer"]]
        out += '<div style="font-family:%s;font-size:15px;font-weight:700;color:%s;text-transform:uppercase;letter-spacing:.03em;margin:14px 0 6px;">Tarefas e metas para o próximo mês</div>' % (HFONT, GR)
        out += table(["O que fazer", "Meta", "Onde"], rows, ["left", "left", "left"])
    if a.get("meta_mes"):
        out += f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:12px;background:{GR};" bgcolor="{GR}"><tr><td style="padding:14px 16px;font-family:{FONT};font-size:13px;color:#e9e9e6;line-height:1.5;"><span style="font-family:{HFONT};font-size:12px;font-weight:700;color:{OR};text-transform:uppercase;letter-spacing:.06em;">Meta principal do mês</span><br>{a["meta_mes"]}</td></tr></table>'''
    return out


def build(d, logo_src):
    mensal = d["tipo"] == "mensal"
    titulo = "Relatório mensal" if mensal else "Relatório semanal"
    comp = d["comparacao"]
    s, g, b = d["site"], d["google"], d["perfil"]

    # 1. Site
    if s.get("disponivel", True):
        body1 = kpi_row([
            ("Visitantes", s["visitantes"], s["visitantes_ant"]),
            ("Visitas", s["sessoes"], s["sessoes_ant"]),
            ("Páginas vistas", s["paginas_vistas"], s["paginas_vistas_ant"]),
            ("Contatos pelo site", s["contatos"], s["contatos_ant"]),
        ])
        body1 += '<div style="height:12px"></div>' + table(
            ["Página", "Visualizações"], [(p, fmt(v)) for p, v in s["top_paginas"]], ["left", "right"])
        body1 += '<div style="height:14px"></div><div style="font-family:%s;font-size:12px;font-weight:700;color:%s;margin-bottom:4px;text-transform:uppercase;letter-spacing:.05em;">De onde vieram os visitantes</div>' % (FONT, GR)
        body1 += bars(s["origens"])
        body1 += note("<b>Contatos pelo site</b> = cliques no WhatsApp, nos telefones, nos e-mails e envios do formulário de orçamento.")
    else:
        body1 = note(s["aviso"])

    # 2. Google Pesquisa
    body2 = kpi_row([
        ("Cliques", g["cliques"], g["cliques_ant"]),
        ("Impressões", g["impressoes"], g["impressoes_ant"]),
        ("CTR", g["ctr"], g["ctr_ant"], 1, "%"),
        ("Posição média", g["posicao"], g["posicao_ant"], 1, "", True),
    ])
    body2 += '<div style="height:12px"></div>' + table(
        ["O que pesquisaram", "Cliques", "Impressões", "Posição"],
        [(q, fmt(c), fmt(i), fmt(p, 1)) for q, c, i, p in g["termos"]], ["left", "right", "right", "right"])
    body2 += note("<b>Impressões</b> = quantas vezes o site apareceu no Google. <b>Posição média</b>: quanto menor, melhor (1 = primeiro resultado).")

    # 3. Perfil da empresa
    body3 = kpi_row([
        ("Pessoas que viram", b["visualizacoes"], b["visualizacoes_ant"]),
        ("Ligações", b["ligacoes"], b["ligacoes_ant"]),
        ("WhatsApp / chat", b["chat"], b["chat_ant"]),
        ("Pedidos de rota", b["rotas"], b["rotas_ant"]),
    ])
    body3 += kpi_row([
        ("Cliques no site", b["cliques_site"], b["cliques_site_ant"]),
        ("Interações totais", b["interacoes"], b["interacoes_ant"]),
        ("Apareceu em pesquisas", b["pesquisas"], b["pesquisas_ant"]),
    ])

    extra = ""
    if mensal and d.get("semanas"):
        extra = section(4, "Semana a semana", "Como o mês se distribuiu", table(
            ["Semana", "Visitantes do site", "Cliques no Google", "Contatos (site + perfil)"],
            [(w, fmt(a), fmt(c), fmt(e)) for w, a, c, e in d["semanas"]], ["left", "right", "right", "right"]))

    if d.get("analise"):
        n = 5 if extra else 4
        extra += section(n, "Análise do mês", "O que funcionou, o que melhorar e o que fazer agora", analise_block(d["analise"]))

    destaques = "".join(f'<tr><td valign="top" style="padding:4px 8px 4px 0;color:{OR};font-size:16px;line-height:1;">■</td><td style="padding:4px 0;font-family:{FONT};font-size:14px;color:#e9e9e6;line-height:1.5;">{t}</td></tr>' for t in d["destaques"])

    total_contatos = (s.get("contatos") or 0) + b["ligacoes"] + b["chat"]

    return outlookify(f'''<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{titulo} · PLS Empilhadeiras</title>
<link href="https://fonts.googleapis.com/css2?family=Saira:wght@600;700&family=Montserrat:wght@400;600;700&display=swap" rel="stylesheet">
</head><body style="margin:0;padding:0;background:{LI};">
<div style="display:none;max-height:0;overflow:hidden;">{d["preheader"]}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{LI};"><tr><td align="center" style="padding:24px 10px;">
<table role="presentation" width="640" cellpadding="0" cellspacing="0" style="max-width:640px;width:100%;background:{LI};">

<!-- cabeçalho -->
<tr><td style="background:{GR};border-radius:14px 14px 0 0;padding:26px 28px 22px;border-bottom:4px solid {OR};">
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
  <td valign="middle"><img src="{logo_src}" alt="PLS Empilhadeiras" width="170" style="display:block;width:170px;height:auto;border:0;"></td>
  <td valign="middle" align="right" style="font-family:{FONT};">
   <table role="presentation" cellpadding="0" cellspacing="0" align="right"><tr><td bgcolor="{OR}" style="background:{OR};color:#ffffff;font-family:{FONT};font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;padding:5px 12px;border-radius:20px;">{titulo}</td></tr></table><div style="clear:both;height:0;"></div>
   <div style="color:#c9cac6;font-size:13px;margin-top:8px;">{d["periodo"]}</div>
  </td></tr></table>
</td></tr>

<!-- resumo -->
<tr><td style="background:{GR2};padding:22px 28px 24px;">
 <div style="font-family:{HFONT};color:#fff;font-size:24px;font-weight:700;line-height:1.2;">Resumo {"do mês" if mensal else "da semana"}</div>
 <div style="font-family:{FONT};color:#a9aba7;font-size:12px;margin:4px 0 14px;">Comparado com {comp}</div>
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
  <td width="33%" style="padding-right:8px;"><div style="font-family:{HFONT};font-size:34px;font-weight:700;color:{OR};line-height:1;">{fmt(total_contatos)}</div><div style="font-family:{FONT};font-size:12px;color:#e9e9e6;">contatos recebidos<br><span style="color:#a9aba7;">site + ligações + WhatsApp</span></div></td>
  <td width="33%" style="padding-right:8px;"><div style="font-family:{HFONT};font-size:34px;font-weight:700;color:#fff;line-height:1;">{fmt(b["visualizacoes"])}</div><div style="font-family:{FONT};font-size:12px;color:#e9e9e6;">pessoas viram<br><span style="color:#a9aba7;">o perfil no Google</span></div></td>
  <td width="33%"><div style="font-family:{HFONT};font-size:34px;font-weight:700;color:#fff;line-height:1;">{fmt(g["cliques"] + b["cliques_site"])}</div><div style="font-family:{FONT};font-size:12px;color:#e9e9e6;">entradas no site<br><span style="color:#a9aba7;">vindas do Google</span></div></td>
 </tr></table>
 <table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:16px;">{destaques}</table>
</td></tr>

<tr><td style="background:{LI};"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">
{section(1, "Site", "plsempilhadeiras.com.br · Google Analytics", body1)}
{section(2, "Google Pesquisa", "Como o site aparece nas buscas · Search Console" + (" · " + g["nota"] if g.get("nota") else ""), body2)}
{section(3, "Perfil no Google", "Google Maps e painel da empresa na pesquisa", body3)}
{extra}
</table></td></tr>

<!-- rodapé -->
<tr><td style="padding:24px 28px 8px;"></td></tr>
<tr><td style="background:{GR};border-radius:0 0 14px 14px;padding:20px 28px;font-family:{FONT};font-size:12px;color:#a9aba7;line-height:1.6;">
 <b style="color:#fff;">PLS Empilhadeiras</b> · Macaé/RJ · (22) 99221-5454 · <a href="https://plsempilhadeiras.com.br" style="color:{OR};text-decoration:none;">plsempilhadeiras.com.br</a><br>
 Relatório automático com dados do Google Analytics, Google Search Console e Perfil da Empresa no Google.
</td></tr>

</table></td></tr></table></body></html>''')


if __name__ == "__main__":
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    logo = "cid:att0"  # Gmail só mostra imagens anexadas inline: anexe logo-branca.png como 1º anexo, inline=true
    if "--logo-inline" in sys.argv:
        p = sys.argv[sys.argv.index("--logo-inline") + 1]
        logo = "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode()
    open(sys.argv[2], "w", encoding="utf-8").write(build(d, logo))
    if "--pdf" in sys.argv:
        # PDF para anexar: mesmo layout, logo embutido, fundo escuro preservado
        pdf = sys.argv[sys.argv.index("--pdf") + 1]
        here = __file__.rsplit("/", 1)[0] if "/" in __file__ else "."
        lg = "data:image/png;base64," + base64.b64encode(open(here + "/logo-branca.png", "rb").read()).decode()
        html = build(d, lg).replace("<body style=\"margin:0;padding:0;background:#f4f4f2;\">", "<body style=\"margin:0;padding:0;background:#f4f4f2;-webkit-print-color-adjust:exact;print-color-adjust:exact;\">")
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(viewport={"width": 700, "height": 1000})
            pg.set_content(html); pg.wait_for_timeout(400)
            h = pg.evaluate("document.documentElement.scrollHeight")
            pg.pdf(path=pdf, width="700px", height=f"{h+2}px", print_background=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
            b.close()
