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

A primeira etapa estabeleceu as funcionalidades fundamentais do montador:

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

Na versão correspondente à tag `etapa1`, o Parser reconhece
referências simbólicas e declarações de rótulos, mas a montagem
rejeita essas construções.

### Etapa 2 — Montagem com símbolos

A versão atual preserva as funcionalidades da primeira etapa e
implementa adicionalmente:

- Inicialização automática dos 23 símbolos predefinidos.
- Declaração e resolução de rótulos.
- Resolução de referências antecipadas a rótulos.
- Alocação sequencial de variáveis a partir do endereço 16.
- Reutilização dos endereços de símbolos conhecidos.
- Tabela de símbolos independente para cada montagem.
- Montagem em duas passagens.
- Rejeição de rótulos duplicados e redefinições de símbolos predefinidos.
- Verificação dos limites de alocação automática de variáveis.
- Validação de arquivos regulares de entrada e de destinos de saída.
- Tratamento de caminhos inválidos e apresentação segura de diagnósticos.
- Comparação dos sete programas oficiais com o montador de referência.
- Comparação de equivalência entre programas com e sem símbolos.

As duas etapas representam versões sucessivas do mesmo montador, e não
modos de execução selecionáveis pelo usuário.

A versão atual traduz programas com e sem símbolos utilizando o mesmo
algoritmo de montagem.

## 3. Requisitos e configuração

### 3.1. Requisitos de execução

- Python 3.11 ou superior.
- Ambiente Linux com suporte à execução de scripts Python.
- Arquivo-fonte regular e acessível para leitura.
- Permissão de escrita no diretório de saída.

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
- Utilitários `diff`, `wc` e `mktemp`.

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

A montagem aceita apenas um arquivo regular com extensão `.asm`,
incluindo links simbólicos que apontem para arquivos regulares.
Diretórios, arquivos especiais, múltiplos argumentos de arquivo e
extensões diferentes de `.asm` não são entradas válidas.

### 4.3. Exemplos de tradução

#### Programa sem símbolos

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

#### Programa com símbolos

Considere o programa `Symbols.asm`:

```asm
@counter
M=1
@END
0;JMP
(LOOP)
@counter
M=M+1
(END)
@LOOP
0;JMP
```

Na primeira passagem, são registrados os seguintes rótulos:

| Rótulo | Endereço ROM |
|---|---:|
| `LOOP` | 4 |
| `END` | 6 |

Na segunda passagem, a primeira referência a `counter` resulta
na alocação do endereço RAM[16]. A referência seguinte reutiliza
esse endereço.

As referências a `END` e `LOOP` são resolvidas utilizando os
registros efetuados na primeira passagem.

Após executar:

```bash
./assembler Symbols.asm
```

O arquivo `Symbols.hack` conterá:

```text
0000000000010000
1110111111001000
0000000000000110
1110101010000111
0000000000010000
1111110111001000
0000000000000100
1110101010000111
```

As dez instruções estruturadas, incluindo duas declarações de
rótulos, resultam em oito palavras binárias.

O exemplo demonstra a resolução de referências antecipadas, a
alocação de variáveis e a ausência de código binário associado
às declarações de rótulos.

### 4.4. Formato de entrada e saída

| Característica | Comportamento |
|---|---|
| Extensão de entrada | `.asm` |
| Tipo de arquivo-fonte | Regular, diretamente ou por link simbólico válido |
| Codificação de entrada | UTF-8, com ou sem BOM |
| Terminadores de entrada | LF, CRLF ou CR |
| Comentários | Iniciados por `//` |
| Extensão de saída | `.hack` |
| Codificação de saída | ASCII |
| Terminadores de saída | LF |
| Largura de cada instrução binária | 16 bits |
| Declarações de rótulos | Não produzem palavras binárias |
| Programa sem instruções executáveis | Arquivo de saída vazio, se válido |
| Saída preexistente | Substituição atômica conforme a política da seção 6.8 |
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

Exemplo de conflito de símbolos:

```text
Program.asm:3: error: symbol 'SCREEN' is already defined at address 16384.
    (SCREEN)
```

Quando disponíveis, os diagnósticos incluem o caminho do arquivo,
o número da linha física e seu conteúdo original, com representação
visível de caracteres que possam interferir na apresentação do terminal.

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
│   ├── parser/
│   │   ├── __init__.py
│   │   ├── instructions.py
│   │   └── parser.py
│   └── symbol_table/
│       ├── __init__.py
│       └── symbol_table.py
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
│       ├── test_parser.py
│       └── test_symbol_table.py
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
| `main/assembly.py` | Coordenação das duas passagens e alocação de variáveis |
| `parser/parser.py` | Leitura e análise sintática |
| `parser/instructions.py` | Representação estruturada das instruções |
| `code/encoder.py` | Codificação binária das instruções A e C |
| `symbol_table/symbol_table.py` | Registro e consulta de símbolos |
| `main/files.py` | Publicação atômica do código de máquina |
| `isa.py` | Definições compartilhadas da arquitetura Hack |
| `errors.py` | Hierarquia de exceções do montador |

O Parser, o Code e a SymbolTable possuem responsabilidades distintas.

O Parser não resolve endereços. A SymbolTable não interpreta
instruções, conta posições ROM ou aloca variáveis. O Code recebe
endereços numéricos e campos canônicos, sem conhecer os símbolos
utilizados no arquivo-fonte.

A coordenação desses componentes é responsabilidade do módulo
de montagem.

### 5.3. Fluxo de processamento

```mermaid
flowchart TD
    A["Arquivo .asm"] --> B["CLI"]
    B --> C["Assembly"]
    C --> D["Parser"]
    D --> E["Instruções estruturadas"]
    C --> S["SymbolTable: símbolos predefinidos"]
    E --> F["Primeira passagem"]
    F --> G["Segunda passagem"]
    F -->|"Registro de rótulos"| S
    S <-->|"Consulta e registro de variáveis"| G
    G --> H["Code"]
    H --> I["Código binário em memória"]
    I --> J["Files"]
    J --> K["Arquivo .hack"]

    D -. "Erro sintático ou de leitura" .-> L["Diagnóstico"]
    F -. "Erro de montagem" .-> L
    G -. "Erro de resolução" .-> L
    H -. "Erro de codificação" .-> L
    J -. "Erro de publicação" .-> L
```

A análise sintática é concluída antes da montagem.

A primeira passagem registra todos os rótulos e verifica a capacidade
da ROM. A segunda passagem resolve os operandos simbólicos e produz
as palavras binárias.

A geração integral do código binário precede a publicação do arquivo
de saída.

### 5.4. Contratos dos componentes

| Interface | Entrada | Retorno |
|---|---|---|
| `Parser(path)` | Caminho do arquivo-fonte | Parser iterável |
| `SymbolTable()` | Nenhuma | Tabela com os símbolos predefinidos |
| `SymbolTable.add_entry(symbol, address)` | Nome e endereço | `None` |
| `SymbolTable.contains(symbol)` | Nome | Valor booleano |
| `SymbolTable.get_address(symbol)` | Nome registrado | Endereço inteiro |
| `encode_a(address)` | Endereço numérico | Palavra binária |
| `encode_c(dest, comp, jump)` | Campos canônicos | Palavra binária |
| `assemble(source_path)` | Caminho do arquivo-fonte | Caminho do arquivo publicado |
| `write_output(source_path, words)` | Caminho e palavras codificadas | Caminho do arquivo publicado |
| `main(argv=None)` | Argumentos da CLI | Código de saída |

As funções de codificação são independentes de operações de entrada e
saída. A função de montagem também pode ser utilizada diretamente pela
API Python, sem passar pela interface de linha de comando.

As operações de registro e consulta da SymbolTable são independentes
da estratégia de alocação de variáveis.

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

Antes da abertura, o Parser consulta os metadados do caminho com
`Path.stat()`, seguindo links simbólicos. Apenas arquivos regulares
são aceitos. Diretórios e objetos especiais, como FIFOs, são rejeitados
antes da leitura, evitando bloqueio ao abrir uma entrada desse tipo.
Caminhos inválidos, links sem alvo existente e falhas de acesso são
comunicados por `FileAccessError`.

A análise é realizada durante a construção do Parser, e as instruções
resultantes são armazenadas em uma tupla.

Cada iteração é independente e não modifica a coleção original.
Essa característica elimina a necessidade de reinicializar um cursor
interno e permite reutilizar a mesma sequência de instruções nas duas
passagens, sem reler ou analisar novamente o arquivo-fonte.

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
| `@LOOP` | Aceita |
| `@LO OP` | Rejeitada |
| `( LOOP )` | Aceita |
| `(LO OP)` | Rejeitada |

A validação lexical de símbolos e rótulos é realizada pelo Parser,
enquanto a resolução de seus endereços pertence à montagem.

A validação utiliza expressões regulares com correspondência integral,
verificações explícitas de delimitadores e enumerações de mnemônicos.

A normalização das computações separa os fragmentos pelos operadores
`!`, `+`, `-`, `&` e `|`, preservando os operadores. Em seguida, remove
os espaços e tabulações das extremidades dos fragmentos e recompõe a
expressão, sem eliminar espaços internos de unidades léxicas.

### 6.5. Definições compartilhadas e codificação

O módulo `isa.py` concentra os limites arquiteturais, os símbolos
predefinidos e as enumerações de destino, computação e salto.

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

| Elemento | Intervalo ou quantidade |
|---|---|
| Valor representável em uma instrução A | 0–32767 |
| Endereço de rótulo | 0–32767 |
| Capacidade da ROM | 32768 instruções |
| Endereços RAM reservados iniciais | 0–15 |
| Primeiro endereço de variável | 16 |
| Último endereço de variável | 16383 |
| Capacidade de alocação automática | 16368 variáveis |
| Memória de vídeo | 16384–24575 |
| Teclado | 24576 |
| Largura da instrução binária | 16 bits |

O montador verifica separadamente o intervalo numérico das instruções
A, os endereços dos rótulos, a quantidade total de instruções
executáveis e a disponibilidade de endereços para novas variáveis.

Comentários, linhas vazias e declarações de rótulos não ocupam
posições na ROM.

São aceitas até 32768 instruções executáveis. Uma declaração
de rótulo posterior à ocupação integral da ROM seria associada ao
endereço 32768 e, portanto, é rejeitada.

A alocação de variáveis começa em 16, conforme a especificação do
Project 06. O limite superior de 16383 constitui uma política de
robustez desta implementação, evitando que a alocação automática
alcance a memória de vídeo ou o endereço do teclado.

Essa restrição aplica-se somente à criação automática de variáveis.
Operandos numéricos representáveis, símbolos predefinidos e endereços
ROM de rótulos continuam sujeitos aos seus próprios limites.

### 6.7. Tratamento de erros

As falhas esperadas são representadas por uma hierarquia de exceções:

```text
AssemblerError
├── AssemblerSyntaxError
├── EncodingError
├── AssemblyError
│   ├── SymbolConflictError
│   └── SymbolResolutionError
└── FileAccessError
```

Cada componente comunica erros relacionados à sua responsabilidade.

O montador utiliza uma estratégia fail-fast: a ocorrência de uma falha
interrompe o processamento antes da publicação da saída.

A ordem de processamento é determinada pelas fases do montador,
e não exclusivamente pela posição das instruções no arquivo.

Como a análise sintática é antecipada, um erro sintático em uma linha
posterior pode ser identificado antes de um conflito de símbolos
presente em uma linha anterior.

Analogamente, um conflito detectado na primeira passagem pode
impedir a execução da segunda passagem.

As exceções de resolução e codificação recebem o contexto da
instrução que originou a falha, preservando sua categoria e sua
causa original por encadeamento quando pertinente.

A CLI representa de forma visível caracteres Unicode das categorias
`Cc`, `Cf`, `Cs`, `Zl` e `Zp` nos caminhos, mensagens e trechos de
origem dos diagnósticos, inclusive nos erros de uso da interface.
Caracteres de controle, marcas de formatação, substitutos Unicode
(surrogates) e separadores de linha ou parágrafo são convertidos em
sequências de escape. Por exemplo, ESC é apresentado como `\x1b`.
Nos campos dos diagnósticos, tabulações são preservadas somente no
trecho de origem, e os demais caracteres Unicode permanecem
inalterados. A formatação não modifica os atributos das exceções
nem o conteúdo do arquivo-fonte.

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

Falhas de resolução de símbolos em qualquer passagem impedem o
início da publicação.

Antes de derivar o caminho de saída, a função `write_output()`
verifica os metadados da origem com `Path.stat()`. Essa validação
também é realizada quando a função é utilizada diretamente, sem
passar pelo Parser ou pela montagem.

A origem deve existir e corresponder a um arquivo regular, diretamente
ou por meio de um link simbólico válido. Diretórios, FIFOs, sockets,
links simbólicos sem alvo existente e caminhos inválidos são rejeitados
com `FileAccessError`.

Somente após a aprovação da origem é derivado o caminho de saída,
cujo estado também é verificado antes da criação do arquivo temporário.

A política de publicação é:

| Destino | Comportamento |
|---|---|
| Inexistente | Criação do arquivo de saída |
| Arquivo regular distinto da origem | Substituição atômica |
| Link simbólico para arquivo regular distinto da origem | Substituição do link, sem modificar seu alvo |
| Link simbólico sem alvo existente | Substituição do link por arquivo regular |
| Mesmo arquivo que a origem, inclusive por link simbólico ou físico | Rejeição |
| Diretório ou objeto especial, inclusive por link simbólico | Rejeição |

A verificação segue links simbólicos para identificar o alvo e utiliza
`os.path.samestat()` para detectar aliases da origem. A publicação não
segue o link de destino ao executar `os.replace()`. FIFOs, sockets e
outros destinos não regulares são rejeitados antes da criação do
arquivo temporário.

Em caso de falha, tenta remover o arquivo temporário sem ocultar a
exceção original.

A garantia de atomicidade refere-se à substituição do arquivo.
Não representa uma garantia de durabilidade diante de perda abrupta
de energia, nem proteção contra modificações concorrentes adversariais
do sistema de arquivos.

### 6.9. Complexidade e determinismo

A normalização de uma expressão de computação com comprimento `m`
possui complexidade temporal `O(m)` e utiliza espaço adicional `O(m)`.

Após a análise sintática, o montador percorre duas vezes a mesma
coleção de instruções estruturadas.

Considerando `n` instruções estruturadas, incluindo rótulos, cada
passagem realiza um percurso linear. As consultas e inserções no
dicionário de símbolos possuem custo esperado constante por operação,
abstraindo o custo de processamento dos nomes, e inserções possuem
custo amortizado constante em condições usuais.

Considerando `L` caracteres de entrada e `s` símbolos registrados,
a organização do algoritmo apresenta tempo esperado `O(L + n)` e
espaço adicional `O(L + n + s)`, sob as condições usuais de acesso
ao dicionário e processamento linear do texto.

Essas estimativas não representam garantias de pior caso para
operações de dicionário.

O Parser preserva as instruções estruturadas em memória. A tabela
mantém os símbolos registrados, e a estratégia de publicação mantém
o conteúdo binário completo antes da escrita.

A implementação não utiliza estado global mutável para coordenar
montagens. Chamadas sucessivas são independentes e produzem resultados
determinísticos para a mesma entrada válida.

### 6.10. Tabela de símbolos

A classe `SymbolTable` utiliza um dicionário privado `dict[str, int]`
para associar nomes a endereços.

Cada montagem possui sua própria instância. A inicialização copia
as associações predefinidas de `isa.py`, cuja coleção é protegida
contra modificações por meio de `MappingProxyType`.

Os 23 símbolos predefinidos são:

| Símbolo | Endereço | Símbolo | Endereço |
|---|---:|---|---:|
| `R0` | 0 | `R8` | 8 |
| `R1` | 1 | `R9` | 9 |
| `R2` | 2 | `R10` | 10 |
| `R3` | 3 | `R11` | 11 |
| `R4` | 4 | `R12` | 12 |
| `R5` | 5 | `R13` | 13 |
| `R6` | 6 | `R14` | 14 |
| `R7` | 7 | `R15` | 15 |
| `SP` | 0 | `LCL` | 1 |
| `ARG` | 2 | `THIS` | 3 |
| `THAT` | 4 | `SCREEN` | 16384 |
| `KBD` | 24576 | | |

A tabela é plana e compartilhada pelas duas passagens da mesma
montagem. Rótulos, variáveis e símbolos predefinidos pertencem ao
mesmo espaço de nomes.

As operações públicas correspondem às operações apresentadas na
especificação didática, utilizando a convenção de nomenclatura
do Python.

| Operação de referência | Implementação |
|---|---|
| `addEntry(symbol, address)` | `add_entry(symbol, address)` |
| `contains(symbol)` | `contains(symbol)` |
| `getAddress(symbol)` | `get_address(symbol)` |

A tabela permite acrescentar novas entradas, mas não oferece uma
operação pública para substituir ou remover registros existentes.

A validação lexical dos nomes permanece responsabilidade do Parser.
A tabela verifica a unicidade dos nomes e a validade dos endereços.
Endereços fora do intervalo permitido geram `SymbolResolutionError`,
inclusive quando a conversão decimal do inteiro é impedida pelo limite
de dígitos do Python. Nesse caso, o diagnóstico indica que o valor é
grande demais para exibição decimal, sem modificar a configuração do
interpretador nem a tabela.

As políticas de resolução são:

| Situação | Comportamento |
|---|---|
| Rótulo declarado mais de uma vez | Rejeição |
| Redefinição de símbolo predefinido | Rejeição |
| Nomes diferentes associados ao mesmo endereço | Aceitação |
| Diferença apenas de capitalização | Nomes distintos |
| Referência a símbolo registrado | Reutilização do endereço |
| Consulta direta de símbolo inexistente | Erro sem inserção |
| Registro com endereço inválido | Erro sem alteração da tabela |

A unicidade aplica-se aos nomes, não aos valores associados.

Assim, `SP` e `R0` podem representar o endereço zero. Da mesma
forma, rótulos consecutivos com nomes diferentes podem representar
a mesma posição ROM.

### 6.11. Montagem em duas passagens

A função pública `assemble()` coordena a análise sintática, a
resolução de símbolos, a codificação e a publicação.

Internamente, o algoritmo é organizado em duas funções privadas:
`_register_labels()` e `_encode_instructions()`.

#### Primeira passagem

O contador ROM é inicializado em zero.

Para cada instrução estruturada:

- Instruções A e C incrementam o contador ROM, após a verificação
  da capacidade disponível.
- Declarações de rótulos registram o endereço ROM corrente, sem
  incrementar o contador.
- Conflitos de nomes e endereços de rótulos inválidos interrompem
  a montagem.

Essa passagem não produz palavras binárias nem aloca variáveis.

Ao seu término, todos os rótulos do programa estão registrados,
incluindo aqueles referenciados antes de sua declaração.

#### Segunda passagem

O contador de alocação automática é inicializado em 16.

| Instrução | Operação |
|---|---|
| A com operando numérico | Codificação direta do endereço |
| A com símbolo registrado | Consulta e codificação do endereço |
| A com símbolo desconhecido | Alocação, registro e codificação do endereço |
| C | Codificação dos campos canônicos |
| L | Nenhuma emissão binária |

Uma nova variável recebe o próximo endereço disponível. Somente
depois de seu registro o contador de alocação é incrementado.

O limite de 16383 é verificado exclusivamente quando uma nova
variável precisa ser alocada.

Quando a região de variáveis está esgotada, referências a
variáveis existentes, rótulos, símbolos predefinidos e operandos
numéricos continuam sendo processadas normalmente.

Referências numéricas explícitas não reservam endereços na região
de alocação automática. Também não há reutilização circular dos
endereços após o esgotamento.

#### Gerenciamento do estado

| Estado | Ciclo de vida |
|---|---|
| Instruções estruturadas | Uma análise sintática |
| Tabela de símbolos | Uma montagem |
| Contador ROM | Primeira passagem |
| Contador de variáveis | Segunda passagem |
| Palavras binárias | Uma montagem |

A tabela e os contadores são estados locais do algoritmo.

A segunda passagem utiliza a mesma coleção de instruções e a
mesma tabela preenchida pela primeira passagem.

Não são necessários arquivos intermediários, uma segunda leitura
do arquivo-fonte ou alterações nos objetos de instrução.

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

A resolução de símbolos é verificada mediante testes unitários da
SymbolTable e testes de integração da montagem completa.

Entre os cenários verificados estão:

- Inicialização e proteção dos 23 símbolos predefinidos.
- Independência entre instâncias da tabela.
- Validade dos endereços registrados.
- Rótulos iniciais, intermediários, finais e consecutivos.
- Referências antecipadas a rótulos.
- Rótulos duplicados e redefinições de símbolos predefinidos.
- Alocação sequencial e reutilização de variáveis.
- Distinção entre nomes com capitalizações diferentes.
- Independência entre montagens sucessivas.
- Preservação dos arquivos em falhas de ambas as passagens.

Os testes de limites utilizam a capacidade integral da ROM e da
região de alocação automática, sem reduzir artificialmente os
limites de produção.

São verificados programas com 32768 instruções executáveis,
tentativas de exceder a ROM, alocações de 16368 variáveis e
tentativas de registrar uma variável adicional.

Os testes de robustez incluem caminhos inválidos, entradas e destinos
não regulares, links simbólicos válidos e sem alvo, aliases da origem,
valores inteiros cuja conversão decimal excede o limite do Python e
caracteres de controle ou formatação nos diagnósticos da CLI.

Os testes da API de publicação verificam a validação independente
da origem, incluindo arquivos regulares acessados por links simbólicos,
diretórios, FIFOs, sockets, caminhos sem nome de arquivo e caminhos
com caracteres inválidos. Também verificam a preservação de destinos
preexistentes e a rejeição de origens não regulares antes da criação
do arquivo temporário.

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

Além dos testes unitários, dois testes de integração percorrem o
fluxo completo de montagem: um programa contém as 32768 instruções A
numéricas distintas, ocupando toda a ROM, e outro contém as 1792
combinações canônicas de instruções C. Os arquivos resultantes são
comparados byte a byte com resultados esperados independentes do
Encoder, totalizando 34560 palavras binárias verificadas nos dois
programas. Também são verificadas a preservação dos arquivos-fonte
e a ausência de arquivos residuais.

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

Resultados registrados em 28 de novembro de 2026, correspondentes
à validação final da implementação no commit
[`6787eca`](https://github.com/0zzmandias/assembler/commit/6787eca137ef507a707ad945aeb4b4d596719004).

Ambiente local: Debian GNU/Linux 13, Python 3.13.5.

| Suíte | Testes aprovados |
|---|---:|
| `test_isa.py` | 66 |
| `test_errors.py` | 30 |
| `test_instructions.py` | 31 |
| `test_parser.py` | 248 |
| `test_encoder.py` | 1855 |
| `test_files.py` | 48 |
| `test_symbol_table.py` | 99 |
| `test_assembly.py` | 10 |
| `test_cli.py` | 51 |
| `test_assembler.py` | 53 |
| `test_cli_execution.py` | 56 |
| **Total** | **2547** |

Os testes de integração incluem 27 casos destinados ao próprio script
de comparação oficial, utilizando uma referência simulada e resultados
binários conhecidos.

Esses casos verificam o funcionamento do script independentemente da
disponibilidade do Java e do montador oficial.

As verificações abrangem comparações bem-sucedidas, entradas
inexistentes, diretórios inadequados, falhas do montador, falhas da
referência, saídas ausentes ou vazias e divergências entre binários.

Também abrangem timeout simulado de subprocessos e conferência do
limite de 120 segundos configurado para sua execução, alteração do
arquivo-fonte original ou de cada cópia de trabalho, ausência do Bash
no `PATH` e rejeição de diretório de trabalho dentro de um diretório
de programas externo à instalação.

A apresentação segura dos diagnósticos do verificador é exercitada
com caminhos contendo caracteres de controle e formatação, argumentos
inválidos, mensagens externas recebidas por `stdout` e `stderr` e
exibição do diretório de resultados.

Também são verificadas divergências entre programas equivalentes
mesmo quando cada programa individualmente coincide com sua
respectiva referência.

| Verificação | Resultado |
|---|---|
| Dependências | Aprovada |
| Ruff Formatter | 28 arquivos conformes |
| Ruff Linter | Nenhuma violação |
| mypy strict | 27 arquivos sem erros |
| pytest | 2547 testes aprovados |
| Cobertura global mínima de 95% | Aprovada |

A execução local da suíte completa com cobertura, realizada durante
a validação final, foi concluída em 10,95 segundos.

### 7.5. Cobertura de código

| Módulo | Instruções de código | Ramificações | Cobertura |
|---|---:|---:|---:|
| `hack_assembler/__init__.py` | 0 | 0 | 100% |
| `code/__init__.py` | 2 | 0 | 100% |
| `code/encoder.py` | 22 | 10 | 100% |
| `errors.py` | 14 | 0 | 100% |
| `isa.py` | 56 | 0 | 100% |
| `main/__init__.py` | 0 | 0 | 100% |
| `main/assembly.py` | 49 | 18 | 100% |
| `main/cli.py` | 41 | 12 | 100% |
| `main/files.py` | 51 | 10 | 100% |
| `parser/__init__.py` | 3 | 0 | 100% |
| `parser/instructions.py` | 21 | 0 | 100% |
| `parser/parser.py` | 115 | 40 | 100% |
| `symbol_table/__init__.py` | 2 | 0 | 100% |
| `symbol_table/symbol_table.py` | 24 | 6 | 100% |
| **Total** | **400** | **96** | **100%** |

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
[46173255783](https://github.com/0zzmandias/assembler/actions/runs/46173255783),
associada ao commit `6787eca`:

| Python | Testes aprovados | Cobertura | Estado |
|---|---:|---:|---|
| 3.11.18 | 2547/2547 | 100% | Aprovado |
| 3.12.16 | 2547/2547 | 100% | Aprovado |
| 3.13.18 | 2547/2547 | 100% | Aprovado |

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

A execução também verifica a preservação do arquivo-fonte original
e das duas cópias de trabalho.

Cada execução de um montador por meio de subprocesso possui um
limite de 120 segundos. Falhas de execução, saídas ausentes ou vazias,
alterações nos arquivos-fonte e divergências binárias são comunicadas
como falhas de verificação.

O verificador representa de forma visível caracteres Unicode das
categorias `Cc`, `Cf`, `Cs`, `Zl` e `Zp` nos diagnósticos, erros de
uso da interface e exibição do caminho do diretório de resultados.
Essa política também abrange mensagens recebidas dos subprocessos,
preservando a estrutura das mensagens apresentadas no terminal.

Além das sete comparações com o montador oficial, o script compara
diretamente os binários produzidos para os seguintes pares:

- `Max` e `MaxL`.
- `Rect` e `RectL`.
- `Pong` e `PongL`.

Cada comparação de equivalência é realizada somente quando os dois
programas do par foram aprovados nas comparações individuais com
o montador de referência.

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

A estrutura produzida após uma execução bem-sucedida é:

```text
results/
├── ours/
│   ├── Add.asm
│   ├── Add.hack
│   ├── Max.asm
│   ├── Max.hack
│   ├── MaxL.asm
│   ├── MaxL.hack
│   ├── Rect.asm
│   ├── Rect.hack
│   ├── RectL.asm
│   ├── RectL.hack
│   ├── Pong.asm
│   ├── Pong.hack
│   ├── PongL.asm
│   └── PongL.hack
└── reference/
    ├── Add.asm
    ├── Add.hack
    ├── Max.asm
    ├── Max.hack
    ├── MaxL.asm
    ├── MaxL.hack
    ├── Rect.asm
    ├── Rect.hack
    ├── RectL.asm
    ├── RectL.hack
    ├── Pong.asm
    ├── Pong.hack
    ├── PongL.asm
    └── PongL.hack
```

O script retorna código zero somente quando todas as sete comparações
individuais e as três equivalências são aprovadas.

O resumo esperado de uma execução bem-sucedida é:

```text
7/7 comparisons passed
3/3 equivalences passed
```

#### Conferência independente

Os resultados também podem ser comparados diretamente com `diff`:

```bash
(
    set -e

    for program in Add MaxL Max RectL Rect PongL Pong; do
        diff -s \
            "$VERIFY_DIR/ours/$program.hack" \
            "$VERIFY_DIR/reference/$program.hack"
    done
)
```

Para conferir as equivalências entre os programas produzidos pelo
montador deste projeto:

```bash
(
    set -e

    for program in Max Rect Pong; do
        diff -s \
            "$VERIFY_DIR/ours/$program.hack" \
            "$VERIFY_DIR/ours/${program}L.hack"
    done
)
```

A quantidade de instruções produzidas pode ser conferida com:

```bash
wc -l "$VERIFY_DIR"/ours/*.hack
wc -l "$VERIFY_DIR"/reference/*.hack
```

#### Resultados

| Programa | Instruções | Bytes | Comparação binária |
|---|---:|---:|---|
| Add | 6 | 102 | Idênticos |
| MaxL | 16 | 272 | Idênticos |
| Max | 16 | 272 | Idênticos |
| RectL | 25 | 425 | Idênticos |
| Rect | 25 | 425 | Idênticos |
| PongL | 27483 | 467211 | Idênticos |
| Pong | 27483 | 467211 | Idênticos |
| **Total** | **55054** | **935918** | **7/7** |

| Par | Bytes por arquivo | Equivalência |
|---|---:|---|
| Max / MaxL | 272 | Aprovada |
| Rect / RectL | 425 | Aprovada |
| Pong / PongL | 467211 | Aprovada |
| **Total** | | **3/3** |

As dez comparações foram aprovadas em 28 de novembro de 2026,
com OpenJDK 21.0.13.1, durante a validação final do commit
`6787eca`.

O script retornou código de saída zero.

Todas as comparações também foram repetidas independentemente
com `diff`, confirmando a identidade dos arquivos binários.

A integridade dos arquivos regulares existentes no diretório
`projects/6` da instalação oficial foi verificada por manifestos
SHA-256 produzidos antes e depois da execução. Os manifestos
resultantes foram idênticos.

As contagens de instruções correspondem aos tamanhos dos arquivos,
considerando 16 caracteres binários e um terminador LF por palavra.

A quantidade total de instruções corresponde à soma de sete
programas independentes, e não a um único programa carregado na ROM.

### 7.8. Validação funcional no CPU Emulator

Além da equivalência binária, os sete arquivos produzidos pelo
montador na validação final registrada na seção 7.7
(commit `6787eca`) foram executados no CPU Emulator oficial.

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

Os testes da Etapa 1 foram reutilizados na validação do montador
completo. Para as versões simbólicas, foram adaptados os nomes dos
arquivos carregados e dos respectivos arquivos de saída e comparação.

Na validação final, os sete scripts e seus respectivos arquivos
de comparação foram reutilizados sem regeneração dos resultados
esperados, utilizando os novos binários produzidos pelo montador.

Todos os sete scripts foram executados com sucesso e apresentaram:

```text
End of script - Comparison ended successfully
```

Os sete arquivos `.out` também foram comparados independentemente
com seus respectivos arquivos `.cmp`, sem divergências.

#### Add

O programa foi executado utilizando um script de teste com seis
ciclos de instrução.

| Elemento | Esperado | Obtido |
|---|---:|---:|
| PC | 6 | 6 |
| Registrador A | 0 | 0 |
| Registrador D | 5 | 5 |
| RAM[0] | 5 | 5 |

A saída do CPU Emulator foi idêntica ao arquivo de comparação,
incluindo a conferência independente com `diff`.

**Resultado:** aprovado.

#### MaxL e Max

Os dois programas foram executados separadamente, utilizando
scripts com três cenários independentes de comparação.

Para cada cenário, o PC foi reinicializado em zero, RAM[0] e RAM[1]
receberam os valores de entrada e RAM[2] foi inicializada em zero.

Após a execução, foi verificado o resultado em RAM[2].

| RAM[0] | RAM[1] | RAM[2] esperado | MaxL | Max |
|---:|---:|---:|---:|---:|
| 7 | 3 | 7 | 7 | 7 |
| 3 | 7 | 7 | 7 | 7 |
| 5 | 5 | 5 | 5 | 5 |

As saídas dos dois programas foram idênticas aos respectivos
arquivos de comparação, incluindo a conferência independente
com `diff`.

**Resultado:** ambos aprovados nos três cenários.

#### RectL e Rect

Os dois programas foram executados separadamente com RAM[0] igual
a 4 e as posições de memória de vídeo monitoradas inicializadas
em zero.

Após 100 ciclos, foram verificados os endereços correspondentes
às quatro primeiras linhas do retângulo e à linha seguinte.

| Endereço | Esperado | RectL | Rect |
|---|---:|---:|---:|
| RAM[16384] | -1 | -1 | -1 |
| RAM[16416] | -1 | -1 | -1 |
| RAM[16448] | -1 | -1 | -1 |
| RAM[16480] | -1 | -1 | -1 |
| RAM[16512] | 0 | 0 | 0 |

Cada palavra com valor -1 representa 16 pixels preenchidos.

Os valores observados correspondem às quatro palavras de vídeo
esperadas para um retângulo de largura 16 e altura 4, bem como
à preservação da quinta palavra monitorada.

As saídas do CPU Emulator foram idênticas aos respectivos arquivos
de comparação, incluindo a conferência independente com `diff`.

A verificação gráfica complementar foi realizada para ambos os
programas durante a validação final, utilizando sessões independentes
do CPU Emulator.

Em cada sessão, RAM[0] foi inicializada manualmente com o valor
128, a velocidade foi ajustada para `Fast` e a animação foi
desativada antes da execução.

A exibição do retângulo vertical na tela Hack foi confirmada para
os dois programas.

**Resultado:** ambos aprovados mediante verificação da memória de
vídeo e inspeção gráfica.

#### PongL e Pong

Os dois programas foram submetidos a verificações automatizadas
de estado e verificações gráficas complementares.

Os arquivos de comparação utilizados na validação final reproduzem
as amostras de estado validadas na Etapa 1 por meio de execuções
separadas dos binários produzidos pelo montador deste projeto
e pelo montador de referência.

| Ciclos acumulados | PC | A | D | RAM[0] | RAM[1] | RAM[2] |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 100000 | 8712 | 0 | 2362 | 303 | 301 | 295 |
| 500000 | 8728 | 3077 | 0 | 302 | 301 | 295 |
| 1000000 | 7246 | 1 | -1 | 288 | 283 | 276 |

Também foram monitoradas as posições RAM[16384] e RAM[24575],
que apresentaram valor zero nas quatro amostras.

Os estados amostrados na execução de `PongL` e `Pong` coincidiram
integralmente com os respectivos arquivos de comparação.

Na verificação gráfica final, cada programa foi executado em uma
nova sessão do CPU Emulator, com velocidade máxima e animação
desativada, sem inicialização manual de posições da RAM.

A captura do teclado físico foi habilitada pelo controle situado
abaixo da tela simulada.

A verificação interativa confirmou a exibição da bola e da barra,
bem como a resposta da barra às setas do teclado, para ambos
os programas.

A comparação de estados verifica a equivalência das amostras de
execução, enquanto a verificação interativa confirma o comportamento
observável do jogo.

**Resultado:** ambos aprovados nas verificações automatizadas e
interativas.

#### Consolidado

| Programa | Comparação binária | Validação funcional | Inspeção gráfica |
|---|---|---|---|
| Add | Aprovada | Aprovada | Não aplicável |
| MaxL | Aprovada | Aprovada | Não aplicável |
| Max | Aprovada | Aprovada | Não aplicável |
| RectL | Aprovada | Aprovada | Aprovada |
| Rect | Aprovada | Aprovada | Aprovada |
| PongL | Aprovada | Aprovada | Aprovada |
| Pong | Aprovada | Aprovada | Aprovada |
| **Total** | **7/7** | **7/7** | **4/4** |

Após as verificações automatizadas e gráficas no CPU Emulator,
os sete arquivos binários produzidos pelo montador foram novamente
comparados com os respectivos binários de referência.

Todas as comparações permaneceram idênticas.

Um novo manifesto SHA-256 dos arquivos regulares existentes no
diretório `projects/6` também foi produzido após a conclusão das
verificações no emulador. A comparação com o manifesto anterior
à validação oficial confirmou a preservação desses arquivos.

O diretório de trabalho do repositório permaneceu limpo durante
a validação oficial e funcional.

### 7.9. Limitações da validação

A compatibilidade foi verificada em ambientes Linux. Não foram
realizadas verificações formais de execução em Windows ou macOS.

A equivalência com o montador oficial foi demonstrada para os sete
programas do Project 06. Isso não implica equivalência para todas
as entradas inválidas ou situações fora das políticas de robustez
adotadas nesta implementação.

A cobertura integral dos módulos de produção não elimina a
necessidade de auditoria técnica, revisão dos contratos e análise
de casos extremos.

## 8. Versionamento

O projeto utiliza Git para versionamento e GitHub para publicação
do repositório e integração contínua.

Os commits são organizados por responsabilidades técnicas, mantendo
as funcionalidades e suas respectivas verificações agrupadas.

As duas etapas são identificadas por versões sucessivas do montador:

| Tag | Escopo | Estado |
|---|---|---|
| [`etapa1`](https://github.com/0zzmandias/assembler/tree/etapa1) | Montador sem símbolos | Publicada |
| [`etapa2`](https://github.com/0zzmandias/assembler/tree/etapa2) | Montador completo com símbolos | Publicada |

A tag `etapa1` identifica o commit
[`dd8f130`](https://github.com/0zzmandias/assembler/commit/dd8f130717336c837323fa966a7ea8201263c922).

Os resultados da primeira etapa incluem 2341 testes automatizados,
100% de cobertura de produção, quatro comparações com o montador
oficial e quatro verificações funcionais no CPU Emulator.

A validação técnica final do montador completo foi realizada em
28 de novembro de 2026, sobre o commit
[`6787eca`](https://github.com/0zzmandias/assembler/commit/6787eca137ef507a707ad945aeb4b4d596719004).

Os resultados dessa revisão incluem:

- 2547 testes automatizados aprovados.
- 100% de cobertura das 400 instruções de código e 96 ramificações
  do pacote de produção.
- Integração contínua aprovada em Python 3.11, 3.12 e 3.13.
- Sete comparações binárias com o montador oficial aprovadas.
- Três comparações de equivalência entre programas com e sem
  símbolos aprovadas.
- 55054 palavras binárias e 935918 bytes comparados com a referência.
- Sete verificações automatizadas no CPU Emulator aprovadas.
- Quatro verificações gráficas complementares aprovadas.
- Integridade dos arquivos oficiais e dos binários gerados preservada.

A tag `etapa2` identifica o commit
[`694ce56`](https://github.com/0zzmandias/assembler/commit/694ce56f17094d9617b4f16abbc46d09ef475c0f),
posterior à validação técnica final e restrito à atualização do README.
O código e os testes permanecem os mesmos da revisão validada.

As tags identificam revisões específicas do código, preservando
as versões validadas de cada etapa.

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

[Assistir ao vídeo de apresentação no YouTube](https://youtu.be/Vr-ClN3L7KQ).
