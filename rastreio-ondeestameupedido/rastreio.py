#!/usr/bin/env python3
"""Consulta um pedido do "Onde está meu pedido" (Frete Rápido) pelo código de rastreio.

Uso:
    python3 rastreio.py FR261130T75ZV
    python3 rastreio.py FR261130T75ZV --json
    python3 rastreio.py FR261130T75ZV --watch 15   # consulta de 15 em 15 minutos
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

API = "https://freterapido.com/api/external/quotes/{code}/tracking"


def buscar(code: str) -> dict:
    code = code.strip().lstrip("#").upper()
    req = urllib.request.Request(
        API.format(code=code),
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json",
            "Origin": "https://ondeestameupedido.com.br",
            "Referer": "https://ondeestameupedido.com.br/",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def fmt_data(s: str | None) -> str:
    if not s:
        return "-"
    for f in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            d = datetime.strptime(s, f)
            return d.strftime("%d/%m/%Y %H:%M" if " " in s else "%d/%m/%Y")
        except ValueError:
            pass
    return s


def local(addr: dict | None) -> str:
    addr = addr or {}
    cidade, uf = addr.get("city"), addr.get("state")
    return f"{cidade}/{uf}" if cidade else "-"


def mostrar(d: dict) -> None:
    sender = d.get("sender") or {}
    carrier = d.get("carrier") or {}
    receiver = d.get("receiver") or {}
    eventos = d.get("status_list") or []
    atual = next((e for e in eventos if e.get("condition") == "current"), eventos[-1] if eventos else {})

    print(f"\n📦 Pedido {d.get('freight_id', '')}  (nº {d.get('order_number') or '-'})")
    print(f"   Status atual : {atual.get('status_name', '-')}  [{fmt_data(atual.get('date'))}]")
    print(f"   Previsão     : {fmt_data(d.get('delivery_deadline'))}")
    print(f"   Remetente    : {sender.get('company_name') or sender.get('name') or '-'} ({local(sender.get('address'))})")
    print(f"   Destino      : {local(receiver.get('address'))}")
    print(f"   Transportad. : {carrier.get('company_name') or carrier.get('name') or '-'}")

    fluxo = d.get("freight_flow") or []
    if fluxo:
        etapas = []
        for f in fluxo:
            marca = "●" if f.get("current") else ("✔" if f.get("done") else "○")
            etapas.append(f"{marca} {f.get('name')}")
        print("\n   " + "  →  ".join(etapas))

    if eventos:
        print("\n   Histórico:")
        for e in reversed(eventos):
            seta = "▶" if e.get("condition") == "current" else " "
            msg = f" — {e['message']}" if e.get("message") else ""
            print(f"   {seta} {fmt_data(e.get('date')):16}  {e.get('status_name')}{msg}")

    for codigo in d.get("correios_tracking_code") or []:
        print(f"\n   Código Correios: {codigo}")
    print()


def assinatura(d: dict) -> tuple:
    return tuple((e.get("status_code"), e.get("date")) for e in d.get("status_list") or [])


def main() -> int:
    p = argparse.ArgumentParser(description="Rastreio Onde está meu pedido")
    p.add_argument("codigo", help="código do frete, ex.: FR261130T75ZV")
    p.add_argument("--json", action="store_true", help="imprime a resposta bruta da API")
    p.add_argument("--watch", type=float, metavar="MIN", help="repete a consulta a cada MIN minutos e avisa quando mudar")
    a = p.parse_args()

    ultimo = None
    while True:
        try:
            d = buscar(a.codigo)
        except urllib.error.HTTPError as e:
            print(f"Erro {e.code}: pedido não encontrado ou API indisponível.", file=sys.stderr)
            if not a.watch:
                return 1
        except urllib.error.URLError as e:
            print(f"Falha de conexão: {e.reason}", file=sys.stderr)
            if not a.watch:
                return 1
        else:
            if a.json:
                print(json.dumps(d, ensure_ascii=False, indent=2))
            elif assinatura(d) != ultimo:
                if ultimo is not None:
                    print("\a🔔 Atualização no rastreio!")
                mostrar(d)
            ultimo = assinatura(d)
            if (d.get("freight_flow") or [{}])[-1].get("done"):
                print("✅ Pedido entregue.")
                return 0

        if not a.watch:
            return 0
        time.sleep(a.watch * 60)


if __name__ == "__main__":
    sys.exit(main())
