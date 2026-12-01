---
'@bula-clara/ui': patch
---

O Spinner deixa de usar o ProgressBar do React Aria e monta a barra de progresso sem valor à mão (mesmo papel `progressbar`, mesmo nome). O módulo do ProgressBar é o mesmo de onde o Button tira o contexto, então importar o componente levava o formatador de números para o JavaScript inicial do app, mesmo sem nenhuma tela inicial usar o Spinner.
