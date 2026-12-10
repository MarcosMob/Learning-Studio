---
name: flashcard-generator
description: >-
  Use esta skill quando o usuário pedir para gerar flashcards, criar baralhos
  de revisão espaçada ou transformar notas, aulas interativas e lacunas de
  sessões do socratic-tutor em cartões Markdown e TSV prontos para o Anki.
---

# Flashcard Generator

Transforma notas de estudo, aulas interativas e erros/lacunas detectados pelo `socratic-tutor` em flashcards atômicos de recuperação ativa (Markdown legível + arquivo `.tsv` importável no Anki).

## Princípios de qualidade dos cartões
- **Atomicidade:** 1 conceito ou decisão por cartão (evite listas gigantes).
- **Recuperação ativa real:** prefira perguntas de *por quê*, *previsão de comportamento*, *trade-off*, *diagnóstico* e *comparação* em vez de decoreba rasa.
- **Baseado em evidência:** priorize pontos onde o estudante hesitou ou errou no `socratic-tutor` (registrados em `progresso/<materia>.md`).
- **Sem ambiguidade:** a pergunta deve deixar claro o contexto e o formato esperado da resposta.

## Fluxo de execução

1. **Coletar insumos**
   - Leia o material fonte: `progresso/<materia>.md`, `materias/<materia>/<topico>/notas.md` e/ou `aulas/<materia>/<topico>/roteiro.md`.
   - Identifique de 8 a 20 unidades de conhecimento prioritárias (ou a quantidade solicitada).

2. **Gerar o baralho em Markdown**
   - Salve em `exercicios/flashcards/<materia>/<topico>.md` seguindo [templates/deck-template.md](./templates/deck-template.md).
   - Inclua tags padronizadas (`materia::<materia>`, `topico::<topico>`, `tipo::<conceito|cenario|edge-case|formula>`).

3. **Gerar arquivo pronto para Anki (`.tsv`)**
   - Salve em `exercicios/flashcards/<materia>/<topico>.tsv` separado por TAB (`\t`), com 3 colunas: `Frente\tVerso\tTags`.
   - Converta quebras de linha internas em `<br>` para importação limpa no Anki e evite tabs dentro dos textos.

4. **Atualizar referência de progresso**
   - Se o tópico existir em `progresso/<materia>.md`, registre o link para o baralho nas notas/próximos passos.
