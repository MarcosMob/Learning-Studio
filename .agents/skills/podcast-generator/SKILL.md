---
name: podcast-generator
description: >-
  Use esta skill quando o usuário pedir para gerar um podcast em áudio (.mp3)
  sobre um tópico ou capítulo estudado, criar um episódio em diálogo entre dois
  apresentadores a partir de notas/aulas ou preparar um pacote de fontes e
  prompts para o NotebookLM.
---

# Podcast Generator

Transforma notas de pesquisa (`materias/<materia>/<topico>/notas.md`) e roteiros de aulas interativas (`aulas/<materia>/<topico>/`) em dois formatos complementares de estudo em áudio:

1. **Podcast automatizado local (`.mp3`):** diálogo natural entre dois apresentadores sintetizado direto no terminal via `edge-tts` (vozes neurais) e salvo em `aulas/<materia>/<topico>/podcast/<topico>.mp3`, acompanhado de transcrição em Markdown.
2. **Pacote pronto para o NotebookLM (`notebooklm/`):** pasta dentro da aula com as fontes limpas (`.md` / `.pdf`) e `PROMPT-NOTEBOOKLM.md` pronto para colar no campo *Customize* do *Audio Overview*.

## Vozes padrão (Português-BR · `edge-tts`)
- **Host A (Especialista / Guia):** `pt-BR-AntonioNeural` (tom claro, explicativo, experiente)
- **Host B (Curioso / Perguntador):** `pt-BR-FranciscaNeural` (faz perguntas práticas, testa analogias, levanta pegadinhas comuns)

*(Para outros idiomas, ajuste o campo `voice` em `roteiro-podcast.json` usando `edge-tts --list-voices`.)*

## Fluxo de execução

### Modo 1 — Podcast automatizado em `.mp3` (terminal)
1. **Preparar ambiente (primeira vez):**
   - Verifique se `.venv/bin/python` possui `edge-tts`. Caso não exista:
     ```bash
     python3 -m venv .venv
     .venv/bin/pip install edge-tts
     ```
2. **Ler as fontes do tópico:**
   - Leia `materias/<materia>/<topico>/notas.md` e (se existir) `aulas/<materia>/<topico>/roteiro.md`.
3. **Escrever o roteiro de diálogo (`roteiro-podcast.json`):**
   - Salve em `aulas/<materia>/<topico>/podcast/roteiro-podcast.json` usando [templates/roteiro-podcast.json](./templates/roteiro-podcast.json).
   - Regras de escrita para áudio:
     - Frases faladas naturais (evite bullets, barras `/` ou siglas que o TTS lê mal; escreva a pronúncia natural quando necessário).
     - Turnos curtos e dinâmicos (2 a 4 frases por fala, alternando Host A e Host B) para soar como conversa real.
     - Abra com um gancho concreto (caso único) e feche com resumo + 2–3 perguntas relâmpago para recuperação ativa.
     - Duração sugerida: 25–45 turnos (~6–11 minutos) para um capítulo completo.
4. **Sintetizar o `.mp3` e a transcrição `.md`:**
   ```bash
   .venv/bin/python .agents/skills/podcast-generator/scripts/generate_podcast.py \
     aulas/<materia>/<topico>/podcast/roteiro-podcast.json \
     --out aulas/<materia>/<topico>/podcast/<topico>.mp3
   ```
5. **Validar a entrega:**
   - Confirme tamanho > 0 e informe duração estimada, link clicável para o `.mp3` e transcrição `.md`.

### Modo 2 — Pacote pronto para o NotebookLM (`notebooklm/`)
1. Crie a pasta `aulas/<materia>/<topico>/notebooklm/`.
2. Copie para lá as fontes do tópico em ordem numerada:
   - `01-notas-<topico>.md` (a partir de `materias/<materia>/<topico>/notas.md`)
   - `02-roteiro-aula-interativa.md` (se houver aula em `aulas/<materia>/<topico>/roteiro.md`)
   - `03-apostila-aula-<topico>.pdf` *(opcional — gerada com `.agents/skills/aula-interativa/scripts/pdf.mjs`)*
   - `04-livro-<topico>.pdf` *(opcional — recorte local de um PDF em `conteudo/`, compactado com Ghostscript `gs` e mantido fora do Git)*
3. Crie `aulas/<materia>/<topico>/notebooklm/PROMPT-NOTEBOOKLM.md` a partir de [templates/PROMPT-NOTEBOOKLM.md](./templates/PROMPT-NOTEBOOKLM.md), preenchendo os pontos obrigatórios, o caso único e os 5 mitos/pegadinhas do tema.
4. Ao final, entregue o caminho da pasta e sugira retomar o **`socratic-tutor`** após ouvir o episódio.
