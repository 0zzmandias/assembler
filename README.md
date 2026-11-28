# Assembler — Montador Hack

Montador da linguagem Assembly Hack, desenvolvido em Python para a
disciplina de Compiladores, com base no Project 06 do Nand2Tetris.

O projeto tem como objetivo traduzir programas escritos em Assembly
Hack (`.asm`) para código de máquina binário (`.hack`), compatível com
a arquitetura Hack.

## Linguagem e ambiente

- Linguagem: Python.
- Versão mínima prevista: Python 3.11.
- Ambiente de desenvolvimento: Python 3.13.5, Debian GNU/Linux.
- Dependências de execução: biblioteca padrão do Python.

## Escopo

O projeto compreende duas etapas:

1. Tradução de programas sem símbolos, contemplando instruções A
   numéricas e instruções C.
2. Tradução completa de programas Hack, incluindo símbolos
   predefinidos, rótulos e variáveis, mediante montagem em duas
   passagens.

## Ambiente de desenvolvimento

Na raiz do repositório, crie um ambiente virtual:

    python3 -m venv .venv

Instale as dependências de desenvolvimento:

    .venv/bin/python -m pip install -r requirements-dev.txt

Verifique a consistência das dependências:

    .venv/bin/python -m pip check

## Verificações de qualidade

Verificação da formatação:

    .venv/bin/ruff format --check .

Análise estática de código:

    .venv/bin/ruff check .

Verificação de tipos:

    .venv/bin/mypy .

Execução dos testes automatizados:

    .venv/bin/pytest

Execução dos testes com cobertura de linhas e ramificações:

    .venv/bin/pytest --cov --cov-branch --cov-report=term-missing

## Referências

- Nisan, N.; Schocken, S. The Elements of Computing Systems.
- [Nand2Tetris — Project 06](https://www.nand2tetris.org/project06).
