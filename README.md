# Assembler — Montador Hack

Montador da linguagem Assembly Hack, desenvolvido em Python para a
disciplina de **Compiladores**, com base no Project 06 do Nand2Tetris.

O projeto traduz programas escritos em Assembly Hack (`.asm`) para
código de máquina binário (`.hack`), compatível com a arquitetura Hack
e executável no CPU Emulator.

## 1. Identificação

| Nome completo | Matrícula |
|---|---|
| Helton Alves Sá | 20260009631 |

- **Linguagem:** Python.
- **Versão mínima validada:** Python 3.11.
- **Ambiente de desenvolvimento:** Python 3.13.5, Debian GNU/Linux 13.
- **Dependências de execução:** biblioteca padrão do Python.
- **Especificação:** Nand2Tetris — Project 06.

Python foi escolhido pela adequação ao processamento de texto e arquivos,
pela disponibilidade de estruturas de dados e recursos de tipagem e pela
possibilidade de implementar e testar separadamente os componentes do
montador, sem dependências externas de execução.

## 2. Funcionalidades

### Etapa 1 — Montagem sem símbolos

A versão atual implementa:

- Tradução de instruções A com endereços numéricos entre 0 e 32767.
- Tradução de todas as combinações canônicas de instruções C.
- Reconhecimento dos aliases de destino `DM` e `ADM`.
- Tratamento de comentários, linhas vazias, espaços e tabulações.
- Validação sintática das instruções A, C e declarações de rótulos.
- Verificação da capacidade máxima da ROM, de 32768 instruções.
- Geração de palavras binárias de exatamente 16 bits.
- Diagnósticos com contexto de origem.
- Publicação atômica do arquivo de saída.
- Interface de linha de comando.
- Comparação automatizada com o montador oficial do Nand2Tetris.

O Parser reconhece referências simbólicas e declarações de rótulos.
Entretanto, a montagem sem símbolos rejeita essas construções, inclusive
referências a símbolos predefinidos como `SCREEN`, `KBD` e `R0`.

### Etapa 2 — Montagem com símbolos

A segunda etapa compreenderá:

- Símbolos predefinidos.
- Declaração e resolução de rótulos.
- Referências antecipadas a rótulos.
- Alocação e reutilização de endereços de variáveis.
- Tabela de símbolos.
- Montagem em duas passagens.

Essas funcionalidades ainda não estão implementadas na versão atual.

As duas etapas representam versões sucessivas do mesmo montador, e não
modos de execução selecionáveis pelo usuário.

## 3. Requisitos e configuração

### 3.1. Requisitos de execução

- Python 3.11 ou superior.
- Ambiente Linux com suporte à execução de scripts Python.
- Acesso de leitura ao arquivo-fonte e de escrita ao diretório de saída.

O montador utiliza exclusivamente a biblioteca padrão do Python e não
necessita de compilação, instalação de pacotes externos ou empacotamento.

A compatibilidade foi efetivamente verificada em Linux com Python
3.11, 3.12 e 3.13.

### 3.2. Obtenção do projeto

```bash
git clone https://github.com/0zzmandias/assembler.git
cd assembler
```

O arquivo `assembler` possui permissão de execução registrada no Git.

Caso seja necessário restaurá-la:

```bash
chmod +x assembler
```

### 3.3. Ambiente de desenvolvimento

A criação de um ambiente virtual é recomendada para executar as
verificações de qualidade e os testes automatizados.

Na raiz do repositório:

```bash
python3 -m venv .venv

.venv/bin/python -m pip install -r requirements-dev.txt

.venv/bin/python -m pip check
```

As versões das dependências de desenvolvimento estão fixadas no arquivo
`requirements-dev.txt`.

| Ferramenta | Versão | Finalidade |
|---|---|---|
| pytest | 9.2.0 | Testes automatizados |
| Ruff | 0.17.6 | Formatação e análise estática |
| mypy | 2.4.1 | Verificação estática de tipos |
| pytest-cov | 7.1.0 | Integração entre pytest e Coverage |
| Coverage | 7.17.5 | Cobertura de código |

O arquivo `pyproject.toml` centraliza as configurações das ferramentas.

### 3.4. Requisitos para validação oficial

A validação com as ferramentas de referência requer adicionalmente:

- Suíte Nand2Tetris, incluindo o Assembler e o CPU Emulator.
- Arquivos oficiais do Project 06.
- Java, validado com OpenJDK 21.0.13.1.
- Bash.
- Utilitários `diff` e `mktemp`.

Esses requisitos são exclusivos da validação oficial e não constituem
dependências de execução do montador.

## 4. Utilização

### 4.1. Interface de execução

Na raiz do repositório:

```bash
./assembler caminho/Programa.asm
```

O arquivo resultante será criado ao lado do arquivo-fonte, mantendo seu
nome-base e substituindo a extensão `.asm` por `.hack`.

Por exemplo, supondo que o arquivo-fonte exista no diretório `exemplos`
(o diretório é ilustrativo e não integra o repositório):

```bash
./assembler exemplos/Add.asm
```

Entrada:

```text
exemplos/Add.asm
```

Saída:

```text
exemplos/Add.hack
```

O montador aceita caminhos relativos, absolutos e contendo espaços.

```bash
./assembler "/caminho/para/Meu Programa.asm"
```

Para executar explicitamente com o interpretador do ambiente virtual:

```bash
.venv/bin/python assembler caminho/Programa.asm
```

Também é possível preservar a interface executável e selecionar o
interpretador pelo `PATH`:

```bash
PATH="$PWD/.venv/bin:$PATH" ./assembler caminho/Programa.asm
```

### 4.2. Ajuda

```bash
./assembler --help
```

A interface aceita um único arquivo `.asm` por execução.

```text
usage: assembler [-h] SOURCE.asm

Assemble a Hack .asm file into a .hack file.

positional arguments:
  SOURCE.asm  source file

options:
  -h, --help  show this help message and exit
```

Diretórios, múltiplos arquivos e extensões diferentes de `.asm` não são
entradas válidas para a montagem.

### 4.3. Exemplo de tradução

Considere o seguinte programa `Add.asm`:

```asm
// Compute 2 + 3 and store the result in RAM[0].

@2
D=A
@3
D=D+A
@0
M=D
```

Após executar:

```bash
./assembler Add.asm
```

O arquivo `Add.hack` conterá:

```text
0000000000000010
1110110000010000
0000000000000011
1110000010010000
0000000000000000
1110001100001000
```

A execução dessas seis instruções no CPU Emulator produz o valor 5
na posição RAM[0].

### 4.4. Formato de entrada e saída

| Característica | Comportamento |
|---|---|
| Extensão de entrada | `.asm` |
| Codificação de entrada | UTF-8, com ou sem BOM |
| Terminadores de entrada | LF, CRLF ou CR |
| Comentários | Iniciados por `//` |
| Extensão de saída | `.hack` |
| Codificação de saída | ASCII |
| Terminadores de saída | LF |
| Largura de cada instrução binária | 16 bits |
| Programa vazio | Arquivo de saída vazio |
| Saída preexistente | Substituída após montagem bem-sucedida |
| Falha de processamento | Não publica uma saída parcial |

Cada instrução binária é seguida por uma quebra de linha, inclusive a
última instrução de um programa não vazio.

O arquivo-fonte não é modificado durante a montagem.

### 4.5. Diagnósticos e códigos de saída

| Código | Significado |
|---|---|
| `0` | Montagem bem-sucedida ou exibição da ajuda |
| `1` | Erro esperado de leitura, análise, montagem ou publicação |
| `2` | Utilização incorreta da interface de linha de comando |

Uma montagem bem-sucedida não produz mensagens adicionais no terminal.
A ajuda é apresentada em `stdout`, enquanto os diagnósticos de erros
são apresentados em `stderr`.

Exemplo de erro sintático:

```text
Program.asm:3: error: invalid computation mnemonic 'M+2'.
    D=M+2
```

Quando disponíveis, os diagnósticos incluem o caminho do arquivo,
o número da linha física e seu conteúdo original.

## 5. Arquitetura

### 5.1. Organização do repositório

```text
assembler/
├── .github/
│   └── workflows/
│       └── ci.yml
├── hack_assembler/
│   ├── __init__.py
│   ├── errors.py
│   ├── isa.py
│   ├── code/
│   │   ├── __init__.py
│   │   └── encoder.py
│   ├── main/
│   │   ├── __init__.py
│   │   ├── assembly.py
│   │   ├── cli.py
│   │   └── files.py
│   └── parser/
│       ├── __init__.py
│       ├── instructions.py
│       └── parser.py
├── scripts/
│   └── verify_official.py
├── tests/
│   ├── integration/
│   │   ├── test_assembler.py
│   │   └── test_cli_execution.py
│   └── unit/
│       ├── test_assembly.py
│       ├── test_cli.py
│       ├── test_encoder.py
│       ├── test_errors.py
│       ├── test_files.py
│       ├── test_instructions.py
│       ├── test_isa.py
│       └── test_parser.py
├── .gitignore
├── assembler
├── README.md
├── pyproject.toml
└── requirements-dev.txt
```

Os componentes de produção estão organizados no pacote
`hack_assembler`.

Os testes, as ferramentas auxiliares de validação e a configuração da
integração contínua permanecem separados da implementação do montador.

### 5.2. Responsabilidades dos componentes

| Componente | Responsabilidade |
|---|---|
| `assembler` | Ponto de entrada executável |
| `main/cli.py` | Argumentos, códigos de saída e diagnósticos |
| `main/assembly.py` | Coordenação da montagem |
| `parser/parser.py` | Leitura e análise sintática |
| `parser/instructions.py` | Representação estruturada das instruções |
| `code/encoder.py` | Codificação binária das instruções A e C |
| `main/files.py` | Publicação atômica do código de máquina |
| `isa.py` | Definições compartilhadas da arquitetura Hack |
| `errors.py` | Hierarquia de exceções do montador |

O Parser e o Code são independentes entre si. Ambos utilizam as
definições compartilhadas da arquitetura, enquanto a coordenação de
suas operações é responsabilidade do módulo de montagem.

### 5.3. Fluxo de processamento

```mermaid
flowchart TD
    A["Arquivo .asm"] --> B["CLI"]
    B --> C["Assembly"]
    C --> D["Parser"]
    D --> E["Instruções estruturadas"]
    E --> F["Restrições da etapa e capacidade ROM"]
    F --> G["Code"]
    G --> H["Código binário em memória"]
    H --> I["Files"]
    I --> J["Arquivo .hack"]

    D -. "Erro sintático" .-> K["Diagnóstico"]
    F -. "Erro de montagem" .-> K
    G -. "Erro de codificação" .-> K
    I -. "Erro de publicação" .-> K
```

A análise sintática é concluída antes da montagem. A geração integral
do código binário precede a publicação do arquivo de saída.

### 5.4. Contratos dos componentes

| Interface | Entrada | Retorno |
|---|---|---|
| `Parser(path)` | Caminho do arquivo-fonte | Parser iterável |
| `encode_a(address)` | Endereço numérico | Palavra binária |
| `encode_c(dest, comp, jump)` | Campos canônicos | Palavra binária |
| `assemble(source_path)` | Caminho do arquivo-fonte | Caminho do arquivo publicado |
| `write_output(source_path, words)` | Caminho e palavras codificadas | Caminho do arquivo publicado |
| `main(argv=None)` | Argumentos da CLI | Código de saída |

As funções de codificação são independentes de operações de entrada e
saída. A função de montagem também pode ser utilizada diretamente pela
API Python, sem passar pela interface de linha de comando.

## 6. Decisões técnicas

### 6.1. Separação entre CLI e montagem

A interface de linha de comando é responsável exclusivamente pela
interpretação dos argumentos, apresentação de diagnósticos e definição
dos códigos de saída.

O módulo de montagem não depende da CLI. Essa separação permite testar
a tradução diretamente, utilizar o montador programaticamente e evoluir
o algoritmo sem alterar sua interface de execução.

O arquivo executável externo apenas delega a execução à função `main()`.

### 6.2. Representação estruturada das instruções

O Parser converte cada instrução em uma representação específica de
seu tipo, em vez de manter apenas strings normalizadas.

São utilizadas três classes de dados imutáveis:

| Tipo | Campos específicos |
|---|---|
| `AInstruction` | `operand: int \| str` |
| `CInstruction` | `dest: Dest \| None`, `comp: Comp`, `jump: Jump \| None` |
| `LInstruction` | `label: str` |

Todas preservam os campos `line_number` e `source_text`, correspondentes
à linha física e ao conteúdo original, sem seu terminador.

As classes utilizam `dataclass` com `frozen=True` e `slots=True`.

A representação estruturada evita decompor repetidamente as mesmas
instruções, explicita os contratos entre componentes e permite detectar
erros sintáticos antes da codificação.

Endereços numéricos são representados por inteiros, enquanto referências
simbólicas permanecem representadas por strings.

Campos opcionais ausentes em instruções C são representados por `None`.

### 6.3. Interface iterável do Parser

A especificação didática do Project 06 apresenta uma interface de
navegação baseada em operações como `hasMoreInstructions()`,
`advance()`, `instructionType()`, `symbol()`, `dest()`, `comp()` e
`jump()`.

Esta implementação adota o protocolo de iteração do Python e modelos
estruturados de instruções.

| Operação de referência | Equivalente nesta implementação |
|---|---|
| `hasMoreInstructions()` | Protocolo de iteração |
| `advance()` | Avanço do iterador |
| `instructionType()` | Tipo concreto da instrução |
| `symbol()` | Campo `operand` ou `label` |
| `dest()` | Campo `dest` |
| `comp()` | Campo `comp` |
| `jump()` | Campo `jump` |

Existe equivalência funcional, mas não equivalência literal de
assinaturas.

A análise é realizada durante a construção do Parser, e as instruções
resultantes são armazenadas em uma tupla.

Cada iteração é independente e não modifica a coleção original.
Essa característica elimina a necessidade de reinicializar um cursor
interno e permite reutilizar a mesma sequência de instruções em
múltiplas passagens.

### 6.4. Normalização sintática

A remoção de espaços preserva as fronteiras das unidades léxicas.

Diferentemente da remoção indiscriminada de espaços apresentada no
exemplo didático, esta implementação não concatena fragmentos de
números, símbolos ou mnemônicos.

| Entrada | Resultado da análise sintática |
|---|---|
| `@ 21` | Aceita |
| `@2 1` | Rejeitada |
| `D = M + 1` | Aceita |
| `0 ; JMP` | Aceita |
| `0 ; J M P` | Rejeitada |
| `@LOOP` | Aceita pelo Parser |
| `@LO OP` | Rejeitada |
| `( LOOP )` | Aceita pelo Parser |
| `(LO OP)` | Rejeitada |

As referências simbólicas e os rótulos sintaticamente válidos ainda
são rejeitados durante a montagem da Etapa 1.

A validação utiliza expressões regulares com correspondência integral,
verificações explícitas de delimitadores e enumerações de mnemônicos.

A normalização das computações separa os fragmentos pelos operadores
`!`, `+`, `-`, `&` e `|`, preservando os operadores. Em seguida, remove
os espaços e tabulações das extremidades dos fragmentos e recompõe a
expressão, sem eliminar espaços internos de unidades léxicas.

### 6.5. Definições compartilhadas e codificação

O módulo `isa.py` concentra os limites arquiteturais e as enumerações
de destino, computação e salto.

O Code utiliza tabelas de codificação indexadas pelos valores dessas
enumerações, sem depender da representação textual original.

A instrução A é formada por um bit inicial zero e 15 bits de endereço:

```text
0vvvvvvvvvvvvvvv
```

A instrução C é formada pelo prefixo `111`, seguido dos campos de
computação, destino e salto:

```text
111accccccdddjjj
```

| Campo | Largura |
|---|---:|
| Prefixo | 3 bits |
| Computação | 7 bits |
| Destino | 3 bits |
| Salto | 3 bits |

Os aliases de destino são canonicalizados pelo Parser.

| Alias | Destino canônico |
|---|---|
| `DM` | `MD` |
| `ADM` | `AMD` |

A ausência de destino ou salto é codificada pelos três bits zero
correspondentes.

### 6.6. Limites arquiteturais

O maior endereço representável em uma instrução A é 32767.

A ROM Hack possui 32768 posições, indexadas de 0 a 32767.

Consequentemente, o montador verifica separadamente:

- O intervalo numérico de cada instrução A.
- A quantidade total de instruções executáveis do programa.

Comentários e linhas vazias não ocupam posições na ROM.

### 6.7. Tratamento de erros

As falhas esperadas são representadas por uma hierarquia de exceções:

```text
AssemblerError
├── AssemblerSyntaxError
├── EncodingError
├── AssemblyError
└── FileAccessError
```

Cada componente comunica erros relacionados à sua responsabilidade.

O montador utiliza uma estratégia fail-fast: a ocorrência de uma falha
interrompe o processamento antes da publicação da saída.

Como a análise sintática é antecipada, um erro sintático em uma linha
posterior pode ser identificado antes de uma restrição de montagem
presente em uma linha anterior.

Exceções subjacentes são preservadas por encadeamento quando pertinente.

A CLI não intercepta indiscriminadamente exceções inesperadas de
programação.

### 6.8. Publicação atômica

O código binário é integralmente produzido em memória antes que a
publicação do arquivo de saída seja iniciada.

A publicação segue quatro operações:

1. Criação de um arquivo temporário no diretório de destino.
2. Escrita integral do conteúdo binário.
3. Fechamento do arquivo temporário.
4. Substituição do destino por meio de `os.replace()`.

Essa estratégia evita expor um arquivo de saída parcialmente escrito e
preserva o arquivo anterior quando a montagem ou a publicação falha
antes da substituição.

A implementação verifica também se origem e destino correspondem ao
mesmo arquivo, incluindo aliases por links simbólicos ou físicos.

Em caso de falha, tenta remover o arquivo temporário sem ocultar a
exceção original.

A garantia de atomicidade refere-se à substituição do arquivo.
Não representa uma garantia de durabilidade diante de perda abrupta
de energia, nem proteção contra modificações concorrentes adversariais
do sistema de arquivos.

### 6.9. Complexidade e determinismo

A normalização de uma expressão de computação com comprimento `m`
possui complexidade temporal `O(m)` e utiliza espaço adicional `O(m)`.

Após a análise sintática, a montagem sem símbolos percorre as
instruções uma única vez.

Para `n` instruções válidas já analisadas, a etapa de tradução apresenta
complexidade temporal `O(n)` e utiliza espaço adicional `O(n)` para
armazenar as palavras binárias.

O Parser preserva as instruções estruturadas em memória. A estratégia
de publicação também mantém o conteúdo completo antes da escrita.

A implementação não utiliza estado global mutável para coordenar
montagens. Chamadas sucessivas são independentes e produzem resultados
determinísticos para a mesma entrada válida.

## 7. Testes e qualidade

### 7.1. Estratégia de testes

A validação combina quatro mecanismos:

- Testes unitários dos componentes.
- Testes de integração da API e do executável.
- Comparações com o montador oficial.
- Execução dos programas traduzidos no CPU Emulator.

Os resultados esperados dos testes de codificação são definidos
independentemente das tabelas utilizadas pelo Code.

A suíte utiliza parametrização, diretórios temporários isolados e
simulação controlada de falhas de operações de arquivo.

### 7.2. Codificação exaustiva

As instruções A são verificadas em todo o intervalo de endereços
representáveis, de 0 a 32767.

As instruções C são verificadas por meio do produto cartesiano de
todos os campos canônicos:

| Campo | Possibilidades |
|---|---:|
| Computação | 28 |
| Destino, incluindo ausência | 8 |
| Salto, incluindo ausência | 8 |
| Total de combinações | 1792 |

As 1792 combinações canônicas são comparadas com expectativas
independentes da implementação de produção.

Também são verificados aliases, valores inválidos, limites numéricos,
formato binário e completude das tabelas.

### 7.3. Execução das verificações

Consistência das dependências:

```bash
.venv/bin/python -m pip check
```

Formatação:

```bash
.venv/bin/ruff format --check . assembler
```

Análise estática:

```bash
.venv/bin/ruff check . assembler
```

Verificação de tipos em modo strict:

```bash
.venv/bin/mypy . assembler
```

Suíte completa:

```bash
.venv/bin/pytest -q
```

Suíte completa com cobertura de linhas e ramificações:

```bash
.venv/bin/pytest --cov --cov-branch --cov-report=term-missing --cov-fail-under=95
```

O executável `assembler` é incluído explicitamente nos comandos de
formatação, análise estática e tipagem por não possuir a extensão `.py`.

### 7.4. Resultados dos testes automatizados

Resultados registrados em 28 de novembro de 2026, no commit
[`712ad36`](https://github.com/0zzmandias/assembler/commit/712ad36e0c15bd705932395b5c2bd38a35d3ad9a).

Ambiente local: Debian GNU/Linux 13, Python 3.13.5.

| Suíte | Testes aprovados |
|---|---:|
| `test_isa.py` | 62 |
| `test_errors.py` | 20 |
| `test_instructions.py` | 31 |
| `test_parser.py` | 241 |
| `test_encoder.py` | 1855 |
| `test_files.py` | 30 |
| `test_assembly.py` | 12 |
| `test_cli.py` | 20 |
| `test_assembler.py` | 34 |
| `test_cli_execution.py` | 36 |
| **Total** | **2341** |

Os testes de integração incluem 11 casos destinados ao próprio script
de comparação oficial, utilizando uma referência simulada e resultados
binários conhecidos.

Esses casos verificam o funcionamento do script independentemente da
disponibilidade do Java e do montador oficial.

| Verificação | Resultado |
|---|---|
| Dependências | Aprovada |
| Ruff Formatter | 25 arquivos conformes |
| Ruff Linter | Nenhuma violação |
| mypy strict | 24 arquivos sem erros |
| pytest | 2341 testes aprovados |
| Cobertura global mínima de 95% | Aprovada |

### 7.5. Cobertura de código

| Módulo | Instruções de código | Ramificações | Cobertura |
|---|---:|---:|---:|
| `hack_assembler/__init__.py` | 0 | 0 | 100% |
| `code/__init__.py` | 2 | 0 | 100% |
| `code/encoder.py` | 22 | 10 | 100% |
| `errors.py` | 12 | 0 | 100% |
| `isa.py` | 53 | 0 | 100% |
| `main/__init__.py` | 0 | 0 | 100% |
| `main/assembly.py` | 24 | 10 | 100% |
| `main/cli.py` | 27 | 6 | 100% |
| `main/files.py` | 43 | 6 | 100% |
| `parser/__init__.py` | 3 | 0 | 100% |
| `parser/instructions.py` | 21 | 0 | 100% |
| `parser/parser.py` | 106 | 38 | 100% |
| **Total** | **313** | **70** | **100%** |

A cobertura é medida sobre o pacote de produção `hack_assembler`,
incluindo linhas e ramificações.

O executável externo e o script auxiliar de comparação oficial são
verificados mediante testes de integração, mas não pertencem ao escopo
dessa métrica de cobertura.

A cobertura obtida não constitui, isoladamente, uma prova de ausência
de defeitos ou de correção para todas as entradas possíveis.

### 7.6. Integração contínua

O workflow `Quality checks`, definido em `.github/workflows/ci.yml`,
executa as verificações em Ubuntu 24.04 com uma matriz de três versões
do Python.

O workflow é disparado por push, pull request ou execução manual.

Cada job verifica:

1. Instalação e consistência das dependências.
2. Permissão de execução do montador.
3. Formatação.
4. Análise estática.
5. Tipagem estrita.
6. Suíte completa com cobertura de ramificações.
7. Cobertura global mínima de 95%.

Resultados da execução
[46158290370](https://github.com/0zzmandias/assembler/actions/runs/46158290370),
associada ao commit `712ad36`:

| Python | Testes aprovados | Cobertura | Estado |
|---|---:|---:|---|
| 3.11.18 | 2341/2341 | 100% | Aprovado |
| 3.12.16 | 2341/2341 | 100% | Aprovado |
| 3.13.18 | 2341/2341 | 100% | Aprovado |

Todas as verificações do workflow foram aprovadas nas três versões.

A integração contínua não exige a instalação externa das ferramentas
oficiais. As comparações com o montador de referência e as execuções
no CPU Emulator são realizadas separadamente.

### 7.7. Comparação com o montador oficial

O script `scripts/verify_official.py` automatiza a comparação entre
os arquivos produzidos pelo montador deste projeto e os arquivos
produzidos pelo montador oficial do Nand2Tetris.

Para cada programa, o script cria duas cópias independentes do
arquivo-fonte em um novo diretório de trabalho.

Os arquivos são traduzidos separadamente, e os resultados são
comparados byte a byte, sem normalização de espaços, terminadores ou
qualquer outro conteúdo.

A execução também verifica a preservação dos arquivos-fonte.

#### Execução

Defina a localização da instalação do Nand2Tetris:

```bash
NAND2TETRIS_ROOT="/caminho/para/nand2tetris"
```

Crie um diretório temporário isolado:

```bash
VERIFY_BASE="$(mktemp -d /tmp/hackassembler-XXXXXXXX)"
VERIFY_DIR="$VERIFY_BASE/results"
```

Execute o script:

```bash
.venv/bin/python scripts/verify_official.py \
    --nand2tetris-root "$NAND2TETRIS_ROOT" \
    --work-dir "$VERIFY_DIR"
```

Por padrão, os programas são procurados em `projects/6` dentro da
instalação indicada.

Caso os programas estejam em outra localização, utilize a opção
`--programs-dir`:

```bash
.venv/bin/python scripts/verify_official.py \
    --nand2tetris-root "$NAND2TETRIS_ROOT" \
    --programs-dir "/caminho/para/programas" \
    --work-dir "$VERIFY_DIR"
```

Os exemplos de execução são alternativas. Cada nova execução requer
um diretório de trabalho inexistente.

O diretório de trabalho deve permanecer fora da instalação oficial e
da localização dos programas de referência.

A estrutura produzida é:

```text
results/
├── ours/
│   ├── Add.asm
│   ├── Add.hack
│   ├── MaxL.asm
│   ├── MaxL.hack
│   ├── RectL.asm
│   ├── RectL.hack
│   ├── PongL.asm
│   └── PongL.hack
└── reference/
    ├── Add.asm
    ├── Add.hack
    ├── MaxL.asm
    ├── MaxL.hack
    ├── RectL.asm
    ├── RectL.hack
    ├── PongL.asm
    └── PongL.hack
```

O script retorna código zero somente quando todas as comparações
são aprovadas.

#### Conferência independente

Os resultados também podem ser comparados diretamente com `diff`:

```bash
for program in Add MaxL RectL PongL; do
    diff -s \
        "$VERIFY_DIR/ours/$program.hack" \
        "$VERIFY_DIR/reference/$program.hack"
done
```

A quantidade de instruções produzidas pode ser conferida com:

```bash
wc -l "$VERIFY_DIR"/ours/*.hack
wc -l "$VERIFY_DIR"/reference/*.hack
```

#### Resultados

| Programa | Instruções | Bytes | Comparação binária | diff |
|---|---:|---:|---|---|
| Add | 6 | 102 | Idênticos | Aprovado |
| MaxL | 16 | 272 | Idênticos | Aprovado |
| RectL | 25 | 425 | Idênticos | Aprovado |
| PongL | 27483 | 467211 | Idênticos | Aprovado |
| **Total** | **27530** | **468010** | **4/4** | **4/4** |

As quatro comparações foram aprovadas em 28 de novembro de 2026,
com OpenJDK 21.0.13.1. A revalidação no commit `712ad36` confirmou
também a igualdade byte a byte com os quatro binários gerados na
validação anterior, sem divergências nas oito comparações com `diff`.

A quantidade total de instruções corresponde à soma dos quatro
programas independentes, e não a um único programa carregado na ROM.

### 7.8. Validação funcional no CPU Emulator

Além da equivalência binária, os arquivos produzidos pelo montador
foram executados no CPU Emulator oficial.

Para abrir o emulador:

```bash
(
    cd "$NAND2TETRIS_ROOT/tools"
    bash ./CPUEmulator.sh
)
```

Os arquivos `.hack` a serem carregados estão no subdiretório `ours`
produzido pela comparação oficial. Utilize **File → Load Program**
para carregar um arquivo `.hack` e **File → Load Script** para
carregar um arquivo de teste `.tst`.

Quando for necessário inicializar manualmente posições da RAM,
selecione `Program flow`, edite os valores e confirme com Enter
antes de selecionar `No animation` e iniciar a execução.

O CPU Emulator também permite executar scripts de teste pelo terminal:

```bash
(
    cd "$NAND2TETRIS_ROOT/tools"
    bash ./CPUEmulator.sh "/caminho/para/Programa.tst"
)
```

Os scripts utilizados nas sessões de validação funcional são
artefatos temporários, mantidos fora do repositório.

#### Add

O programa foi executado pela interface gráfica e, na revalidação,
por um script de teste com seis ciclos de instrução. A saída do
CPU Emulator foi idêntica ao arquivo de comparação, incluindo a
conferência independente com `diff`.

| Elemento | Esperado | Obtido |
|---|---:|---:|
| PC | 6 | 6 |
| Registrador A | 0 | 0 |
| Registrador D | 5 | 5 |
| RAM[0] | 5 | 5 |

**Resultado:** aprovado.

#### MaxL

O programa foi executado pelo terminal, utilizando um script com
três cenários independentes de comparação.

Para cada cenário, o PC foi reinicializado em zero, RAM[0] e RAM[1]
receberam os valores de entrada e RAM[2] foi inicializada em zero.
Após a execução, foi verificado o resultado em RAM[2].

| RAM[0] | RAM[1] | RAM[2] esperado | RAM[2] obtido |
|---:|---:|---:|---:|
| 7 | 3 | 7 | 7 |
| 3 | 7 | 7 | 7 |
| 5 | 5 | 5 | 5 |

A saída do CPU Emulator foi idêntica ao arquivo de comparação,
incluindo a conferência independente com `diff`.

**Resultado:** aprovado nos três cenários.

#### RectL

O programa foi executado pelo terminal com RAM[0] igual a 4 e
as posições de memória de vídeo monitoradas inicializadas em zero.

Após 100 ciclos, foram verificados os endereços correspondentes
às quatro primeiras linhas do retângulo e à linha seguinte.

| Endereço | Esperado | Obtido |
|---|---:|---:|
| RAM[16384] | -1 | -1 |
| RAM[16416] | -1 | -1 |
| RAM[16448] | -1 | -1 |
| RAM[16480] | -1 | -1 |
| RAM[16512] | 0 | 0 |

Cada palavra com valor -1 representa 16 pixels preenchidos.

Os valores observados correspondem às quatro palavras de vídeo
esperadas para um retângulo de largura 16 e altura 4, bem como
à preservação da quinta palavra monitorada.

A saída do CPU Emulator foi idêntica ao arquivo de comparação,
incluindo a conferência independente com `diff`.

A verificação gráfica complementar, com RAM[0] igual a 128,
confirmou a exibição do retângulo na tela Hack.

**Resultado:** aprovado mediante verificação da memória de vídeo
e inspeção gráfica.

#### PongL

O programa foi submetido a duas verificações complementares.

Primeiramente, os binários produzidos pelos dois montadores foram
executados separadamente no CPU Emulator, com amostras de estado
coletadas em quatro momentos.

| Ciclos acumulados | PC | A | D | RAM[0] | RAM[1] | RAM[2] |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 100000 | 8712 | 0 | 2362 | 303 | 301 | 295 |
| 500000 | 8728 | 3077 | 0 | 302 | 301 | 295 |
| 1000000 | 7246 | 1 | -1 | 288 | 283 | 276 |

Também foram monitoradas as posições RAM[16384] e RAM[24575],
que apresentaram valor zero nas quatro amostras.

Os estados amostrados foram idênticos entre a execução do binário
de referência e a execução do binário produzido pelo montador
deste projeto.

Em seguida, o programa produzido por este montador foi executado
pela interface gráfica, em uma nova sessão, com velocidade máxima
e animação desativada. A captura do teclado físico foi habilitada
pelo controle situado abaixo da tela simulada.

A verificação interativa confirmou a exibição do jogo, a movimentação
da bola e a resposta da barra às setas do teclado. Na revalidação,
a saída do script também coincidiu integralmente com as amostras
de referência, incluindo a conferência independente com `diff`.

A comparação de estados verifica a equivalência das amostras de
execução, enquanto a verificação interativa confirma o comportamento
observável do jogo.

**Resultado:** aprovado nas verificações automatizada e interativa.

#### Consolidado

| Programa | Equivalência binária | Validação funcional |
|---|---|---|
| Add | Aprovada | Aprovada |
| MaxL | Aprovada | Aprovada |
| RectL | Aprovada | Aprovada |
| PongL | Aprovada | Aprovada |
| **Total** | **4/4** | **4/4** |

### 7.9. Limitações da validação

A compatibilidade foi verificada em ambientes Linux. Não foram
realizadas verificações formais de execução em Windows ou macOS.

Os testes oficiais contemplam os quatro programas sem símbolos
do Project 06. Os programas com símbolos serão validados após
a implementação da Etapa 2.

A cobertura integral dos módulos de produção não elimina a
necessidade de auditoria técnica, revisão dos contratos e análise
de casos extremos.

## 8. Versionamento

O projeto utiliza Git para versionamento e GitHub para publicação
do repositório e integração contínua.

Os commits são organizados por responsabilidades técnicas, mantendo
as funcionalidades e suas respectivas verificações agrupadas.

As duas etapas serão identificadas por tags:

| Tag | Escopo | Estado |
|---|---|---|
| `etapa1` | Montador sem símbolos | Implementação validada |
| `etapa2` | Montador completo com símbolos | Não implementada |

As tags identificarão os commits efetivamente validados de cada
etapa.

Os resultados de testes apresentados nesta documentação correspondem
às verificações realizadas no commit `712ad36`.

## 9. Referências

- NISAN, Noam; SCHOCKEN, Shimon. *The Elements of Computing Systems:
  Building a Modern Computer from First Principles*.
- [Nand2Tetris — Project 06](https://www.nand2tetris.org/project06).
- [Nand2Tetris — Software](https://www.nand2tetris.org/software).
- Enunciado da atividade Assembler — Montador Hack, disciplina de
  Compiladores.
- [Documentação do Python](https://docs.python.org/3/).
- [Documentação do pytest](https://docs.pytest.org/).
- [Documentação do Ruff](https://docs.astral.sh/ruff/).
- [Documentação do mypy](https://mypy.readthedocs.io/).
- [Documentação do Coverage](https://coverage.readthedocs.io/).

## 🎥 Vídeo de Apresentação

O vídeo de apresentação será disponibilizado após a conclusão e a
validação das duas etapas do montador.
