#!/usr/bin/env bash

# --- Configurações ---
# Para o script ao encontrar qualquer erro
set -e

RUN_EPIF="./rotaciona"
RUN_TERN="./gera_codificacao_ternaria.py"
RUN_FUNC="./gera_funcoes_avaliacao.py"
DIR_AMPL="./minlplib/mod"
DIR_EPIF="./epifitas"
DIR_FUNC="./funcoes"

INSTANCIAS_LST="./minlp_selecionadas.txt"
SAIDA_ROTACIONADOR="./instancia_rotacionada.txt"
ARQUIVO_ERRO="./erro.txt"

# --- Limpeza Inicial ---
# Limpa os diretórios de saída e o arquivo de erro de execuções anteriores
echo "Limpando ambiente de execuções anteriores..."
rm -rf "${DIR_EPIF}" "${DIR_FUNC}" "${ARQUIVO_ERRO}"

# --- Preparação do Ambiente ---
# Cria os diretórios de saída. O "-p" evita erro se já existirem.
mkdir -p "${DIR_EPIF}" "${DIR_FUNC}"

# Verifica se a biblioteca MINLP existe. Se não, baixa e descompacta.
if [[ ! -d "${DIR_AMPL}" ]]; then
  echo "Diretório ${DIR_AMPL} não encontrado."
  echo "Baixando e descompactando a MINLP lib..."
  wget https://www.minlplib.org/minlplib_mod.zip
  unzip minlplib_mod.zip
  rm minlplib_mod.zip # Opcional: remove o arquivo .zip após descompactar
fi

# --- Processamento das Instâncias ---
echo "Iniciando o processamento das instâncias..."
while read -r nome; do
  # Ignora linhas em branco no arquivo de instâncias
  if [[ -z "$nome" ]]; then
    continue
  fi

  ampl="${DIR_AMPL}/${nome}.mod"
  saida_funcaoc="./${nome}.mod.c"

  echo "***** Processando: $nome *****"

  # 1. Parser para ternário
  python3 "${RUN_TERN}" "${ampl}"

  # 2. Decomposição Epifita
  "${RUN_EPIF}" "${nome}.mod.var" "${nome}.mod.res"

  # 3. Gera função C para avaliação
  python3 "${RUN_FUNC}" "${ampl}"

  # Verifica se a última linha do arquivo de saída é "f" (indicando falha, talvez?)
  # Se o resultado for 1, significa que a última linha é "f", então movemos para o diretório de sucesso.
  # Se for 0, significa que não é "f", então registramos o erro.
  if [[ $(tail -1 "${SAIDA_ROTACIONADOR}" | grep -c -x "f") == 1 ]]; then
    mv "${SAIDA_ROTACIONADOR}" "${DIR_EPIF}/${nome}.txt"
  else
    echo "${nome}" >> "${ARQUIVO_ERRO}"
  fi
  # Limpa o arquivo de saída do rotacionador para a próxima iteração
  rm -f "${SAIDA_ROTACIONADOR}"

  # Move o arquivo .c gerado e limpa arquivos temporários
  mv "${saida_funcaoc}" "${DIR_FUNC}/${nome}.c"
  rm -f "${nome}.mod.var" "${nome}.mod.res"

done < "${INSTANCIAS_LST}"

echo "Processamento concluído!"
# A linha abaixo para remover o diretório da biblioteca está comentada.
# Descomente se quiser apagar os arquivos da MINLP lib no final.
# rm -rf "${DIR_AMPL}"

