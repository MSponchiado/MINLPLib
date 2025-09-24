#!/usr/bin/env bash

RUN_EPIF="./rotaciona"
RUN_TERN="./gera_codificacao_ternaria.py"
RUN_FUNC="./gera_funcoes_avaliacao.py"
DIR_AMPL="./minlplib_mod"
DIR_EPIF="./epifitas"
DIR_FUNC="./funcoes"

instancias="./minlp_selecionadas.txt"
saida_rotacionador="./instancia_rotacionada.txt"
erro="./erro.txt"

if [[ -d ${DIR_EPIF} ]]; then
  rm -rf ${DIR_EPIF}
fi

if [[ -d ${DIR_FUNC} ]]; then
  rm -rf ${DIR_FUNC}
fi

if [[ ! -d ${DIR_AMPL} ]]; then
  git clone git@gitlab.c3sl.ufpr.br:mrscassenote/minlplib_ampl.git
fi

if [[ -f $erro ]]; then
  rm -rf $erro
fi

mkdir $DIR_EPIF
mkdir $DIR_FUNC

while read nome; do
  ampl="$DIR_AMPL/$nome.mod"
  saida_funcaoc="./$nome.mod.c"

  echo "***** $nome *****"

  # parser
  python3 $RUN_TERN $ampl

  # decomposição Epifita
  $RUN_EPIF $nome.mod.var $nome.mod.res

  # gera função C para evaluate
  python3 $RUN_FUNC $ampl

  if [[ $(tail -1 $saida_rotacionador | grep -c -x "f") == 1 ]]; then
    mv $saida_rotacionador $DIR_EPIF/${nome}.txt
    rm -rf $saida_rotacionador
  else
    echo "$nome" >> $erro
    rm -rf $saida_rotacionador
  fi

    mv $saida_funcaoc $DIR_FUNC/${nome}.c
  rm -rf $nome.mod.var $nome.mod.res
done < $instancias
# rm -rf $DIR_AMPL
