#!/usr/bin/env python3
"""
Preenchedor de RAT - Relatório de Atendimento Técnico (Oi Soluções)
Solicita os dados via terminal e gera o PDF preenchido.

Dependência:  pip install pypdf

Uso:
    python preencher_rat.py
    python preencher_rat.py --entrada rat_oi.pdf
    python preencher_rat.py --entrada rat_oi.pdf --saida rat_preenchida.pdf
"""

import sys
import json
import argparse
import os
import re
from datetime import datetime


# ---------------------------------------------------------------------------
# Helpers de input
# ---------------------------------------------------------------------------

def _perguntar(prompt: str, obrigatorio: bool = True, validador=None) -> str:
    while True:
        valor = input(prompt).strip()
        if not valor:
            if not obrigatorio:
                return ""
            print("  ⚠  Campo obrigatório. Por favor, informe um valor.")
            continue
        if validador and not validador(valor):
            print("  ⚠  Formato inválido. Tente novamente.")
            continue
        return valor


def _validar_hora(v: str) -> bool:
    return bool(re.match(r"^\d{2}:\d{2}$", v))


def _validar_data(v: str) -> bool:
    return bool(re.match(r"^\d{2}/\d{2}/\d{2,4}$", v))


def _separar_em_linhas(texto: str, max_chars: int = 90) -> list[str]:
    """Divide texto longo em até 2 linhas para caber nas caixas do formulário."""
    if len(texto) <= max_chars:
        return [texto, ""]
    # Tenta quebrar num espaço próximo ao limite
    corte = texto.rfind(" ", 0, max_chars)
    if corte == -1:
        corte = max_chars
    return [texto[:corte].strip(), texto[corte:].strip()]


# ---------------------------------------------------------------------------
# Coleta de dados
# ---------------------------------------------------------------------------

def coletar_dados() -> dict:
    sep = "─" * 57

    print()
    print("╔" + "═" * 55 + "╗")
    print("║   PREENCHEDOR DE RAT — Oi Soluções / maminfo        ║")
    print("╚" + "═" * 55 + "╝")
    print()
    print(sep)
    print("  Informe os dados do chamado  (Enter = campo vazio)")
    print(sep)
    print()

    d = {}

    d["numero_chamado"] = _perguntar(
        "  Número do chamado (Bilhete)  : ", obrigatorio=True)

    d["nome_cliente"] = _perguntar(
        "  Nome do cliente              : ", obrigatorio=True)

    d["endereco"] = _perguntar(
        "  Endereço (Ponta A)           : ", obrigatorio=False)

    d["contato"] = _perguntar(
        "  Contato do cliente           : ", obrigatorio=False)

    d["nome_tecnico"] = _perguntar(
        "  Nome do técnico              : ", obrigatorio=False)

    print()
    d["data_chamado"] = _perguntar(
        "  Data do chamado (DD/MM/AA)   : ",
        obrigatorio=False,
        validador=lambda v: not v or _validar_data(v))

    print()
    print("  Horários  (formato HH:MM  —  ex: 08:30)")
    d["hora_inicio"] = _perguntar(
        "  Hora de início               : ",
        obrigatorio=False,
        validador=lambda v: not v or _validar_hora(v))

    d["hora_fim"] = _perguntar(
        "  Hora de término             : ",
        obrigatorio=False,
        validador=lambda v: not v or _validar_hora(v))

    print()
    print("  Detalhes do chamado (descreva o problema encontrado)")
    print("  Dica: textos longos são divididos automaticamente em 2 linhas")
    d["problema"] = _perguntar(
        "  Detalhes                     : ", obrigatorio=False)

    # Resumo
    print()
    print(sep)
    print("  RESUMO")
    print(sep)
    print(f"  Chamado   : {d['numero_chamado']}")
    print(f"  Cliente   : {d['nome_cliente']}")
    print(f"  Endereço  : {d['endereco']  or '(não informado)'}")
    print(f"  Contato   : {d['contato']   or '(não informado)'}")
    print(f"  Técnico   : {d['nome_tecnico'] or '(não informado)'}")
    print(f"  Data      : {d['data_chamado'] or '(não informado)'}")
    print(f"  Início    : {d['hora_inicio'] or '(não informado)'}")
    print(f"  Término   : {d['hora_fim']   or '(não informado)'}")
    print(f"  Problema  : {d['problema']   or '(não informado)'}")
    print(sep)
    print()

    ok = input("  Confirmar e gerar PDF? [S/n]: ").strip().lower()
    if ok not in ("", "s", "sim", "y", "yes"):
        print("\n  Operação cancelada.\n")
        sys.exit(0)

    return d


# ---------------------------------------------------------------------------
# Preenchimento do PDF
# ---------------------------------------------------------------------------

def preencher_rat(pdf_entrada: str, pdf_saida: str, d: dict) -> None:
    try:
        from pypdf import PdfReader, PdfWriter
        from pypdf.annotations import FreeText
    except ImportError:
        print("\n❌  Dependência não encontrada. Instale com:\n    pip install pypdf\n")
        sys.exit(1)

    cliente = d["nome_cliente"]
    linha1_prob, linha2_prob = _separar_em_linhas(d.get("problema", ""))

    # ------------------------------------------------------------------
    # Mapa de campos
    # Coordenadas em pontos PDF (sistema y=0 no TOPO, y cresce para baixo).
    # Formato: (page_idx, texto, left, top, right, bottom, font_size)
    # ------------------------------------------------------------------
    campos = []

    def add(pagina, texto, left, top, right, bottom, fs=9):
        if texto:
            campos.append((pagina, texto, left, top, right, bottom, fs))

    # ── Página 1 ───────────────────────────────────────────────────────
    add(0, cliente,                   76.0, 96.6,  298.0, 108.5)        # Cliente (topo)
    add(0, d["numero_chamado"],      402.0, 96.6,  559.0, 108.5)        # Número do Bilhete
    add(0, d["hora_inicio"],         103.0, 124.1, 167.0, 136.0)        # Horário Início
    add(0, d["hora_fim"],            263.0, 124.1, 400.0, 136.0)        # Horário Término
    add(0, d["endereco"],            121.0, 206.3, 393.0, 218.0, 8)     # Endereço ponta A
    add(0, cliente,                  128.0, 261.1, 334.0, 273.0, 8)     # Responsável Local
    add(0, d["contato"],             378.0, 261.1, 559.0, 273.0, 8)     # Contato
    add(0, d["nome_tecnico"],         75.0, 657.9, 479.0, 669.5)        # Técnico
    add(0, d["data_chamado"],         61.0, 776.1, 113.8, 787.2)        # Data
    add(0, cliente,                  107.0, 717.1, 480.0, 728.5)        # Cliente Ciente

    # ── Página 2 ───────────────────────────────────────────────────────
    add(1, linha1_prob,               38.0, 585.0, 557.0, 608.0, 8)     # Problema linha 1
    add(1, linha2_prob,               38.0, 610.0, 557.0, 630.0, 8)     # Problema linha 2

    # ------------------------------------------------------------------
    # Escreve as anotações no PDF
    # ------------------------------------------------------------------
    reader = PdfReader(pdf_entrada)
    writer = PdfWriter()
    writer.append(reader)

    total = 0
    for (pagina_idx, texto, left, top_pdf, right, bottom_pdf, fs) in campos:
        if not texto:
            continue
        page_h = float(reader.pages[pagina_idx].mediabox.height)
        # pypdf usa y=0 na base: converter top-down → bottom-up
        rect = (left, page_h - bottom_pdf, right, page_h - top_pdf)

        ann = FreeText(
            text=texto,
            rect=rect,
            font="Helvetica",
            font_size=f"{fs}pt",
            font_color="000000",
            border_color=None,
            background_color=None,
        )
        writer.add_annotation(page_number=pagina_idx, annotation=ann)
        total += 1

    with open(pdf_saida, "wb") as f:
        writer.write(f)

    print(f"\n✅  PDF gerado: {pdf_saida}")
    print(f"   {total} campo(s) preenchido(s).\n")


# ---------------------------------------------------------------------------
# Ponto de entrada
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Preenche a RAT da Oi via terminal.")
    parser.add_argument("--entrada", "-i", default="rat_oi.pdf",
                        help="PDF modelo (padrão: rat_oi.pdf)")
    parser.add_argument("--saida", "-o", default=None,
                        help="PDF de saída (padrão: rat_<chamado>_<data>.pdf)")
    args = parser.parse_args()

    if not os.path.isfile(args.entrada):
        print(f"\n❌  Arquivo não encontrado: {args.entrada}")
        print("    Coloque 'rat_oi.pdf' na mesma pasta do script ou use --entrada <arquivo>\n")
        sys.exit(1)

    dados = coletar_dados()

    if args.saida:
        saida = args.saida
    else:
        num_safe = re.sub(r"[^A-Za-z0-9_-]", "_", dados["numero_chamado"])
        data_hora = datetime.now().strftime("%Y%m%d_%H%M")
        saida = f"rat_{num_safe}_{data_hora}.pdf"

    preencher_rat(args.entrada, saida, dados)


if __name__ == "__main__":
    main()