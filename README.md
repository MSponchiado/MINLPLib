# Conversor de instâncias de problemas em formato AMPL para Codificação Ternária + Funções de Avaliação em C

Este projeto é um conjunto de ferramentas para analisar e converter modelos de otimização matemática escritos na linguagem AMPL. O objetivo principal é transformar problemas de Otimização Não Linear com Restrições (MINLP), especialmente do benchmark MINLPLib, em duas representações distintas:

1.  **Codificação Ternária:** Uma representação intermediária que decompõe expressões complexas em operações simples.
2.  **Funções de Avaliação em C:** Um arquivo de código-fonte em C que permite compilar e avaliar a função objetivo e as restrições do problema.

## Visão Geral do Projeto

O fluxo de trabalho principal é definido pelo script `gera_tudo.sh`, que automatiza os seguintes passos para uma lista pré-definida de instâncias:

1.  **Clonagem do Repositório de Instâncias:** Baixa as instâncias do benchmark [MINLPLib](https://www.minlplib.org/minlplib_mod.zip) em formato `.mod` (AMPL).
2.  **Geração da Codificação Ternária:** O script `gera_codificacao_ternaria.py` utiliza a biblioteca [Lark](https://github.com/lark-parser/lark) para fazer o parsing do arquivo `.mod` e gerar dois arquivos de saída:
    * `.var`: Contém a definição das variáveis, seus limites e valores iniciais.
    * `.res`: Contém as restrições e a função objetivo convertidas para uma representação de código de três endereços (ex: `z1 = x + y`).
3.  **Decomposição Epífita (Rotacionador) (autoria de Guilherme Derenievicz):** Um executável chamado `rotaciona` processa os arquivos `.var` e `.res` para gerar uma decomposição Epífita da instância, armazenando arquivos finais no diretório `epifitas/`.
4.  **Geração das Funções em C:** O script `gera_funcoes_avaliacao.py` também faz o parsing do arquivo `.mod`, mas desta vez gera um arquivo `.c` contendo funções padronizadas para:
    * Definir os domínios das variáveis.
    * Avaliar a função objetivo e as violações das restrições para um dado vetor de entrada.
    * Informar o tamanho do problema (número de variáveis e restrições).

## Pré-requisitos

Antes de executar o projeto, certifique-se de que você tem os seguintes softwares instalados:

* **Git:** Para clonar o repositório com as instâncias AMPL.
* **Python 3:** Para executar os scripts de conversão.
* **Biblioteca Lark (Python):** Para o parsing dos modelos AMPL.
* **Compilador C (GCC):** Necessário para compilar a ferramenta `rotaciona` e os arquivos `.c` gerados.

## Como Usar

Para executar a conversão em lote para todas as instâncias listadas em `minlp_selecionadas.txt`, basta executar o script principal:

```bash
./gera_tudo.sh
```

O script cuidará de:
- Criar os diretórios de saída (`epifitas/` e `funcoes/`).
- Clonar o repositório `minlplib_ampl` (caso ainda não exista localmente) para o diretório `minlplib_mod/`.
- Iterar sobre a lista de instâncias, executar todas as etapas de conversão e organizar os arquivos de saída nos diretórios correspondentes.
- Arquivos intermediários (`.var`, `.res`) são criados e removidos automaticamente.

Ao final da execução, os resultados estarão disponíveis nos diretórios `epifitas/` e `funcoes/`.
