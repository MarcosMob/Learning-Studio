---
name: practical-lab
description: >-
  Use esta skill quando o usuário pedir um exercício prático, desafio hands-on,
  laboratório de código, experimento reproduzível ou estudo de caso aplicado
  para consolidar qualquer tópico de estudo.
---

# Practical Lab

Cria laboratórios práticos reproduzíveis e progressivos para elevar o domínio do estudante do nível 2–3 (entendimento guiado) para o nível 4–5 (execução independente e casos de borda).

## Diretriz obrigatória de segurança e ética
- Todos os labs devem ser estritamente educacionais, executados em ambiente local isolado com dados sintéticos ou públicos autorizados.
- Nunca inclua credenciais reais, segredos ou dados pessoais/sensíveis.

## Onde salvar
- **Exercício focado em 1 tópico (30–90 min):** `exercicios/labs/<materia>/<topico>/`
- **Projeto integrador / portfólio (múltiplos tópicos):** `projetos/<materia>/<nome-projeto>/`

## Fluxo de execução

1. **Alinhar ao nível atual**
   - Leia `progresso/<materia>.md` para calibrar a dificuldade ao nível (0–5) do estudante.
   - Se houver `aulas/<materia>/<topico>/` ou `materias/<materia>/<topico>/notas.md`, reutilize o mesmo domínio/vocabulário para reforçar transferência de aprendizado.

2. **Escolher formato adequado ao domínio**
   - Adapte o laboratório à natureza do assunto (ex.: scripts/notebooks reproduzíveis com `seed` fixa, simulações locais, exercícios de análise de casos, projetos pequenos com testes automatizados).

3. **Estruturar a pasta do lab**
   Crie pelo menos:
   - `README.md` usando [templates/lab-brief.md](./templates/lab-brief.md) (contexto, pré-requisitos, tarefas em 3 níveis: aquecimento, desafio principal e edge case, além de critérios de sucesso).
   - Arquivos starter (`starter/` ou arquivos iniciais com `TODO` claros — sem entregar a solução pronta antes do aluno tentar).
   - `solucao/` (ou gabarito comentado separado, explicitamente marcado para consulta apenas após tentativa ou revisão).
   - Testes ou script de validação automatizada sempre que aplicável.

4. **Integrar com o `socratic-tutor`**
   - Ao final do lab, proponha uma revisão socrática sobre a solução do aluno para validar se ele consegue defender decisões e tratar edge cases (requisito para níveis 4 e 5 em `progresso/<materia>.md`).
