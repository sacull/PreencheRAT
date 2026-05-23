#!/usr/bin/env python3
"""
Preenchedor de RAT - Relatório de Atendimento Técnico (Oi Soluções)
Solicita os dados via terminal e gera o PDF preenchido.

Dependências:
    pip install pypdf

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
from pathlib import Path
from datetime import datetime


# ---------------------------------------------------------------------------
# Validação de entradas
# ---------------------------------------------------------------------------

def validar_hora(texto: str) -> bool:
    """Valida formato HH:MM."""
    return bool(re.match(r"^\d{2}:\d{2}$", texto))


def perguntar(prompt: str, obrigatorio: bool = True, validador=None) -> str:
    """Exibe prompt e lê input com validação."""
    while True:
        valor = input(prompt).strip()
        if not valor:
            if not obrigatorio:
                return valor
            print("  ⚠  Campo obrigatório. Por favor, informe um valor.")
            continue
        if validador and not validador(valor):
            print("  ⚠  Formato inválido. Tente novamente.")
            continue
        return valor


# ---------------------------------------------------------------------------
# Lógica de preenchimento do PDF
# ---------------------------------------------------------------------------

def preencher_rat(
    pdf_entrada: str,
    pdf_saida: str,
    dados: dict,
) -> None:
    """Sobrepõe os dados no PDF usando anotações FreeText."""

    try:
        from pypdf import PdfReader, PdfWriter
        from pypdf.annotations import FreeText
    except ImportError:
        print("\n❌  Dependência não encontrada. Instale com:\n    pip install pypdf\n")
        sys.exit(1)

    # ------------------------------------------------------------------
    # Mapa de campos: cada entrada define onde o texto vai cair no PDF.
    # Coordenadas em pontos PDF (595.32 x 841.92 = A4 portrait).
    # Sistema de coordenadas: y=0 no TOPO da página, y cresce para baixo.
    # ------------------------------------------------------------------
    PDF_W = 595.32
    PDF_H = 841.92

    campos = []

    # Nome do cliente
    if dados.get("nome_cliente"):
        campos.append({
            "pagina": 0,               # página 0 = primeira
            "texto": dados["nome_cliente"],
            # entry_bounding_box em coords PDF "top-down"
            "box": (76.0, 96.6, 298.0, 108.5),
            "tamanho": 9,
        })

    # Número do chamado (Bilhete)
    if dados.get("numero_chamado"):
        campos.append({
            "pagina": 0,
            "texto": dados["numero_chamado"],
            "box": (402.0, 96.6, 559.0, 108.5),
            "tamanho": 9,
        })

    # Horário de início
    if dados.get("hora_inicio"):
        campos.append({
            "pagina": 0,
            "texto": dados["hora_inicio"],
            "box": (103.0, 124.1, 167.0, 136.0),
            "tamanho": 9,
        })

    # Horário de término
    if dados.get("hora_fim"):
        campos.append({
            "pagina": 0,
            "texto": dados["hora_fim"],
            "box": (263.0, 124.1, 400.0, 136.0),
            "tamanho": 9,
        })

    # Endereço (ponta A)
    if dados.get("endereco"):
        campos.append({
            "pagina": 0,
            "texto": dados["endereco"],
            "box": (121.0, 206.3, 393.0, 218.0),
            "tamanho": 8,
        })

    # ------------------------------------------------------------------
    # Escreve no PDF
    # ------------------------------------------------------------------
    reader = PdfReader(pdf_entrada)
    writer = PdfWriter()
    writer.append(reader)

    def _to_pypdf_rect(box, pdf_h):
        """Converte (left, top, right, bottom) top-down → pypdf bottom-up."""
        left, top, right, bottom = box
        # pypdf usa y=0 na base da página
        return (left, pdf_h - bottom, right, pdf_h - top)

    total = 0
    for campo in campos:
        pagina_idx = campo["pagina"]
        mediabox = reader.pages[pagina_idx].mediabox
        page_h = float(mediabox.height)

        rect = _to_pypdf_rect(campo["box"], page_h)

        annotation = FreeText(
            text=campo["texto"],
            rect=rect,
            font="Helvetica",
            font_size=f"{campo['tamanho']}pt",
            font_color="000000",
            border_color=None,
            background_color=None,
        )
        writer.add_annotation(page_number=pagina_idx, annotation=annotation)
        total += 1

    with open(pdf_saida, "wb") as f:
        writer.write(f)

    print(f"\n✅  PDF gerado com sucesso: {pdf_saida}")
    print(f"   {total} campo(s) preenchido(s).\n")


# ---------------------------------------------------------------------------
# Interface de terminal
# ---------------------------------------------------------------------------

def coletar_dados() -> dict:
    """Solicita os dados ao usuário via terminal."""

    separador = "─" * 55

    print()
    print("╔" + "═" * 53 + "╗")
    print("║  PREENCHEDOR DE RAT — Oi Soluções / maminfo       ║")
    print("╚" + "═" * 53 + "╝")
    print()
    print(separador)
    print(" Informe os dados do chamado (Enter = campo vazio)")
    print(separador)
    print()

    dados = {}

    dados["numero_chamado"] = perguntar(
        "  Número do chamado (Bilhete) : ", obrigatorio=True
    )

    dados["nome_cliente"] = perguntar(
        "  Nome do cliente             : ", obrigatorio=True
    )

    dados["endereco"] = perguntar(
        "  Endereço (Ponta A)          : ", obrigatorio=False
    )

    print()
    print(f"  Horários  (formato HH:MM, ex: 08:30)")

    dados["hora_inicio"] = perguntar(
        "  Hora de início              : ",
        obrigatorio=False,
        validador=lambda v: validar_hora(v) or not v,
    )

    dados["hora_fim"] = perguntar(
        "  Hora de término            : ",
        obrigatorio=False,
        validador=lambda v: validar_hora(v) or not v,
    )

    print()
    print(separador)
    print("  RESUMO")
    print(separador)
    print(f"  Chamado   : {dados['numero_chamado']}")
    print(f"  Cliente   : {dados['nome_cliente']}")
    print(f"  Endereço  : {dados['endereco'] or '(não informado)'}")
    print(f"  Início    : {dados['hora_inicio'] or '(não informado)'}")
    print(f"  Término   : {dados['hora_fim'] or '(não informado)'}")
    print(separador)
    print()

    confirma = input("  Confirmar e gerar PDF? [S/n]: ").strip().lower()
    if confirma not in ("", "s", "sim", "y", "yes"):
        print("\n  Operação cancelada.\n")
        sys.exit(0)

    return dados


# ---------------------------------------------------------------------------
# Ponto de entrada
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Preenche a RAT (Relatório de Atendimento Técnico) da Oi via terminal."
    )
    parser.add_argument(
        "--entrada", "-i",
        default="rat_oi.pdf",
        help="Caminho do PDF modelo (padrão: rat_oi.pdf)",
    )
    parser.add_argument(
        "--saida", "-o",
        default=None,
        help="Caminho do PDF de saída (padrão: rat_CHAMADO_DATA.pdf)",
    )
    args = parser.parse_args()

    # Verifica se o arquivo de entrada existe
    if not os.path.isfile(args.entrada):
        print(f"\n❌  Arquivo não encontrado: {args.entrada}")
        print(f"    Coloque o arquivo 'rat_oi.pdf' na mesma pasta do script")
        print(f"    ou informe o caminho com --entrada <arquivo.pdf>\n")
        sys.exit(1)

    dados = coletar_dados()

    # Nome de saída padrão: rat_<numero>_<data>.pdf
    if args.saida:
        pdf_saida = args.saida
    else:
        numero_safe = re.sub(r"[^A-Za-z0-9_-]", "_", dados["numero_chamado"])
        data_hoje = datetime.now().strftime("%Y%m%d_%H%M")
        pdf_saida = f"rat_{numero_safe}_{data_hoje}.pdf"

    preencher_rat(
        pdf_entrada=args.entrada,
        pdf_saida=pdf_saida,
        dados=dados,
    )


if __name__ == "__main__":
    main()