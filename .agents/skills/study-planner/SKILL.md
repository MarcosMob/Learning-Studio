---
name: study-planner
description: >-
  Use esta skill quando o usuário pedir para planejar estudos, criar novas
  matérias, transformar uma playlist do YouTube ou um repositório GitHub em
  roadmap dedicado, escolher o que estudar hoje, montar ou revisar roadmaps,
  organizar revisões espaçadas ou analisar o progresso geral no estúdio.
---

# Study Planner

Planeja trilhas de estudo, cria novas matérias no padrão do estúdio, escolhe a melhor próxima sessão com base em evidências de `progresso/` e orquestra revisões espaçadas combinando `aula-interativa`, `socratic-tutor`, `flashcard-generator` e `practical-lab`.

## Fluxo de execução

1. **Ler estado atual do estúdio**
   - Leia `progresso/dashboard.md` e os arquivos existentes em `progresso/*.md`.
   - Leia `materias/<materia>/roadmap.md` da matéria solicitada (ou crie a estrutura caso seja uma matéria nova, usando [templates/roadmap.md](./templates/roadmap.md) e `progresso/template-materia.md`).

2. **Aplicar regra de priorização**
   Ordem de prioridade ao recomendar o que estudar hoje:
   1. **Revisões vencidas (D+1, D+3, D+7, D+21):** tópicos cuja coluna `Próxima Revisão` esteja hoje ou no passado → acionar `socratic-tutor` (revisão rápida) ou revisar `exercicios/flashcards/`.
   2. **Lacunas abertas (Nível 1–2):** subskills iniciadas que ficaram travadas → acionar micro-`aula-interativa` focada no ponto de bloqueio ou `practical-lab` guiado.
   3. **Consolidação para autonomia (Nível 3 → 4):** tópicos entendidos teoricamente mas ainda sem prática independente → acionar `practical-lab` + retorno ao `socratic-tutor`.
   4. **Novo tópico do roadmap (Nível 0):** próximo item com pré-requisitos satisfeitos → propor Ciclo A (`research-assistant` → `aula-interativa` → `socratic-tutor`) ou Ciclo B (diagnóstico `socratic-tutor` primeiro).

3. **Calcular datas de revisão espaçada**
   Use o intervalo padrão baseado no nível atingido no `socratic-tutor`:
   - Nível 1–2 → revisar em **+1 dia**
   - Nível 3 → revisar em **+3 dias**
   - Nível 4 → revisar em **+7 dias**
   - Nível 5 → revisão de manutenção em **+21 dias**

4. **Atualizar roadmaps e dashboard (incluindo playlists do YouTube)**
   - Ao criar/reestruturar uma trilha, use [templates/roadmap.md](./templates/roadmap.md).
   - **Se o usuário fornecer uma playlist do YouTube para virar trilha de estudos:**
     1. Extraia o índice ordenado sem baixar transcrições pesadas ainda:
        ```bash
        .venv/bin/python scripts/ingest_youtube.py "<URL_PLAYLIST>" --metadata-only
        ```
     2. Leia `conteudo/youtube/<slug>/playlist-index.md` e agrupe os vídeos em módulos coerentes dentro de `materias/<materia>/roadmap.md` (registrando a URL e a duração de referência de cada aula/bloco) e crie `progresso/<materia>.md` a partir de `progresso/template-materia.md`.
     3. Quando o usuário iniciar um tópico da playlist, acione `research-assistant` baixando apenas a transcrição do(s) vídeo(s) daquele módulo (`--range N-M`).
   - **Se o usuário fornecer um repositório GitHub (`owner/repo` ou URL) para estudar a arquitetura/código:**
     1. Faça o clone raso e gere o mapa de estrutura sem ler o código inteiro de uma vez:
        ```bash
        python3 scripts/ingest_repo.py "<owner/repo>"
        ```
        *(Use `--private` para repositórios privados autenticados via `gh_token` do `.env`, ou `--subdir <pasta> --focus <tema>` quando o alvo já for um subsistema específico.)*
     2. Leia `conteudo/repos/<owner>-<repo>/repo-map.md`.
     3. **Regra para repositórios grandes (`> 150` arquivos ou múltiplos subsistemas):** **nunca** tente ler ou mapear o repositório inteiro de uma vez. Escolha (ou alinhe com o usuário) um **módulo ou fluxo específico** (ex.: autenticação, roteamento, motor de agendamento, camada de persistência) e monte um **roadmap dedicado** focado naquele recorte — opcionalmente usando `--subdir` + `--focus` para isolar apenas os arquivos relevantes.
     4. Crie `materias/<materia>/roadmap.md` e `progresso/<materia>.md` dividindo o estudo em tópicos progressivos (visão geral → fluxo principal → estruturas/decisões → edge cases), listando os caminhos reais dos arquivos em `conteudo/repos/<owner>-<repo>/repo/` para cada módulo.
     5. Ao avançar em cada tópico do roadmap, acione `research-assistant` (notas citando arquivos e linhas reais), seguido de `aula-interativa`, `socratic-tutor` e `flashcard-generator`.
   - Mantenha `progresso/dashboard.md` sincronizado com o foco atual da semana e as próximas revisões.

5. **Entregar plano acionável**
   - Apresente uma recomendação direta (bloco de 30, 60 ou 90 minutos) especificando **qual skill acionar em cada etapa** e pergunte se o usuário quer começar imediatamente.
