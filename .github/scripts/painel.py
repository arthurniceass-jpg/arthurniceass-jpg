"""Gera o painel de partidas (assets/painel.svg) e a seção de atividade do README.

Tudo sai de dados reais: cada site é acessado de verdade (status e tempo de
resposta) e as datas e mensagens vêm da API do GitHub. Sem dependências.
"""

import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

USUARIO = "arthurniceass-jpg"
RAIZ = Path(__file__).resolve().parents[2]
RECIFE = timezone(timedelta(hours=-3))

# (voo, destino no painel, repositório, site, stack)
VOOS = [
    ("AN-101", "NUTRI LAB BRASIL", "nutri-lab-brasil", "https://nutrilab-seven.vercel.app", "NEXT.JS"),
    ("AN-202", "TRANSLOG", "translog", "https://translogbr.vercel.app", "REACT+JAVA"),
    ("AN-303", "PORTFOLIO", "portfolio-v2", "https://arthurniceass.vercel.app", "REACT"),
    ("AN-404", "DR ANDERSON NICEAS", "dr-anderson-niceas", "https://dr-anderson-niceas.vercel.app", "NEXT.JS"),
    ("AN-505", "GRAN PARK", "gran-park", "https://gran-park.vercel.app", "NEXT.JS"),
    ("AN-606", "VBS BARBER", "VBS-barber", "https://vbs-barber.vercel.app", "NEXT.JS"),
]


def api(caminho):
    req = urllib.request.Request(f"https://api.github.com/{caminho}")
    req.add_header("Accept", "application/vnd.github+json")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def checar(url):
    """Devolve (status HTTP ou None, tempo em ms)."""
    inicio = time.monotonic()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "painel-de-partidas"})
        with urllib.request.urlopen(req, timeout=25) as r:
            codigo = r.status
    except urllib.error.HTTPError as e:
        codigo = e.code
    except Exception:
        codigo = None
    return codigo, round((time.monotonic() - inicio) * 1000)


def ultimo_commit(repo):
    try:
        c = api(f"repos/{USUARIO}/{repo}/commits?per_page=1")[0]
        data = datetime.fromisoformat(c["commit"]["committer"]["date"].replace("Z", "+00:00"))
        return data.astimezone(RECIFE), c["commit"]["message"].splitlines()[0], c["html_url"]
    except Exception:
        return None, "", ""


# ---------- painel SVG ----------

CEL = 15  # largura de cada plaqueta de letra
COLUNAS = [  # (título, x, nº de plaquetas)
    ("VOO", 28, 6),
    ("DESTINO", 136, 18),
    ("STACK", 418, 10),
    ("COMMIT", 578, 5),
]
LARGURA, TOPO, ALTURA_LINHA = 960, 112, 46


def plaquetas(texto, x, y, n, atraso, cor="#ffd23f"):
    texto = texto.ljust(n)[:n]
    partes = []
    for i, ch in enumerate(texto):
        cx = x + i * CEL
        d = atraso + i * 0.035
        letra = "" if ch == " " else (
            f'<text x="{cx + 6.5}" y="{y + 21}" fill="{cor}">{escape(ch)}</text>'
        )
        partes.append(
            f'<g class="f" style="animation-delay:{d:.2f}s">'
            f'<rect x="{cx}" y="{y}" width="13" height="30" rx="2" fill="#1a1d23"/>'
            f"{letra}</g>"
        )
    return "".join(partes)


def gerar_svg(linhas, agora):
    altura = TOPO + len(linhas) * ALTURA_LINHA + 70
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGURA}" height="{altura}" '
        f'viewBox="0 0 {LARGURA} {altura}" role="img" aria-label="Painel de partidas dos projetos do Arthur Niceas">',
        "<style>",
        "text{font-family:'JetBrains Mono','Cascadia Mono',Consolas,'DejaVu Sans Mono',monospace;"
        "font-size:17px;font-weight:700;text-anchor:middle}",
        ".t{font-size:12px;fill:#7d8590;text-anchor:start;letter-spacing:2px;font-weight:600}",
        ".h{font-size:26px;fill:#f0f3f6;text-anchor:start;letter-spacing:6px}",
        ".s{font-size:13px;fill:#7d8590;text-anchor:end;font-weight:500}",
        ".m{font-size:13px;fill:#ffd23f;text-anchor:start;letter-spacing:3px;font-weight:600}",
        ".f{transform-box:fill-box;transform-origin:center;animation:flap .5s cubic-bezier(.3,1.6,.6,1) both}",
        "@keyframes flap{0%{transform:scaleY(0);opacity:.2}100%{transform:scaleY(1);opacity:1}}",
        ".luz{animation:pisca 1.6s ease-in-out infinite}",
        "@keyframes pisca{50%{opacity:.25}}",
        ".fita{animation:corre 38s linear infinite}",
        "@keyframes corre{from{transform:translateX(0)}to{transform:translateX(-1400px)}}",
        "</style>",
        f'<rect width="{LARGURA}" height="{altura}" rx="16" fill="#0b0d10"/>',
        f'<rect x="1" y="1" width="{LARGURA - 2}" height="{altura - 2}" rx="15" fill="none" stroke="#2a2f37"/>',
        # avião
        '<g transform="translate(28 30) scale(1.15)" fill="#ffd23f">'
        '<path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z"/></g>',
        '<text x="66" y="54" class="h">PARTIDAS</text>',
        '<text x="262" y="54" class="t">DEPARTURES · REC → PRODUÇÃO</text>',
        f'<text x="{LARGURA - 28}" y="44" class="s">RECIFE · {agora:%d/%m/%Y %H:%M}</text>',
        f'<text x="{LARGURA - 28}" y="62" class="s">checado de verdade a cada 6 h</text>',
        f'<line x1="28" y1="80" x2="{LARGURA - 28}" y2="80" stroke="#2a2f37"/>',
    ]
    for titulo, x, _ in COLUNAS:
        s.append(f'<text x="{x}" y="102" class="t">{titulo}</text>')
    s.append('<text x="676" y="102" class="t">RESPOSTA</text>')
    s.append('<text x="786" y="102" class="t">STATUS</text>')

    for i, l in enumerate(linhas):
        y = TOPO + i * ALTURA_LINHA
        atraso = 0.2 + i * 0.18
        valores = [l["voo"], l["destino"], l["stack"], l["commit"]]
        for (_, x, n), v in zip(COLUNAS, valores):
            s.append(plaquetas(v, x, y, n, atraso, "#f0f3f6" if x == 28 else "#ffd23f"))
        s.append(plaquetas(l["ms"], 676, y, 6, atraso + 0.3, "#9ecbff"))
        cor, rotulo = l["cor"], l["rotulo"]
        s.append(
            f'<g class="f" style="animation-delay:{atraso + 0.6:.2f}s">'
            f'<rect x="786" y="{y}" width="146" height="30" rx="4" fill="{cor}" fill-opacity=".14" stroke="{cor}" stroke-opacity=".5"/>'
            f'<circle class="luz" cx="804" cy="{y + 15}" r="5" fill="{cor}"/>'
            f'<text x="866" y="{y + 21}" fill="{cor}" style="font-size:15px">{rotulo}</text></g>'
        )
        # dobradiça da plaqueta
        s.append(f'<line x1="28" y1="{y + 15}" x2="{LARGURA - 28}" y2="{y + 15}" stroke="#0b0d10" stroke-width="1.2"/>')

    fy = altura - 40
    s.append(f'<line x1="28" y1="{fy - 20}" x2="{LARGURA - 28}" y2="{fy - 20}" stroke="#2a2f37"/>')
    s.append(f'<clipPath id="c"><rect x="28" y="{fy - 14}" width="{LARGURA - 56}" height="24"/></clipPath>')
    fita = ("ARTHUR NICEAS · CIÊNCIA DA COMPUTAÇÃO · DESENVOLVEDOR FULL-STACK · "
            "RECIFE-PE · ABERTO A ESTÁGIO E FREELA · ")
    s.append(f'<g clip-path="url(#c)"><g class="fita">')
    for k in range(2):
        s.append(f'<text x="{28 + k * 1400}" y="{fy + 3}" class="m" textLength="1400" lengthAdjust="spacing">{escape(fita)}</text>')
    s.append("</g></g></svg>")
    return "\n".join(s)


# ---------- seção de atividade ----------

def atividade():
    repos = api(f"users/{USUARIO}/repos?sort=pushed&per_page=10&type=owner")
    linhas = []
    for r in repos:
        if r["fork"] or r["name"] == USUARIO:
            continue
        data, msg, url = ultimo_commit(r["name"])
        if not data:
            continue
        msg = escape(msg[:72] + ("…" if len(msg) > 72 else ""))
        linhas.append(
            f"| `{data:%d/%m}` | [**{r['name']}**]({r['html_url']}) | [{msg}]({url}) |"
        )
        if len(linhas) == 5:
            break
    return "\n".join(["| Data | Repositório | Último commit |", "|:--:|:--|:--|", *linhas])


def main():
    agora = datetime.now(RECIFE)
    linhas = []
    for voo, destino, repo, site, stack in VOOS:
        codigo, ms = checar(site)
        data, _, _ = ultimo_commit(repo)
        if codigo and codigo < 400:
            cor, rotulo = ("#3ddc84", "NO AR") if ms < 3000 else ("#ffb020", "LENTO")
        else:
            cor, rotulo = "#ff5c5c", "FORA"
        linhas.append({
            "voo": voo, "destino": destino, "stack": stack,
            "commit": f"{data:%d/%m}" if data else "--/--",
            "ms": f"{ms}MS" if codigo else "---",
            "cor": cor, "rotulo": rotulo,
        })
        print(f"{destino:20} {codigo} {ms}ms")

    (RAIZ / "assets").mkdir(exist_ok=True)
    (RAIZ / "assets" / "painel.svg").write_text(gerar_svg(linhas, agora), encoding="utf-8")

    readme = RAIZ / "README.md"
    texto = readme.read_text(encoding="utf-8")
    novo = re.sub(
        r"(<!-- ATIVIDADE:INICIO -->).*?(<!-- ATIVIDADE:FIM -->)",
        lambda m: f"{m.group(1)}\n{atividade()}\n{m.group(2)}",
        texto,
        flags=re.S,
    )
    readme.write_text(novo, encoding="utf-8")


if __name__ == "__main__":
    main()
