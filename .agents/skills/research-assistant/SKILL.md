---
name: research-assistant
description: >-
  Use esta skill quando o usuário pedir para pesquisar, coletar referências,
  revisar documentação oficial, papers, livros, vídeos/playlists do YouTube,
  repositórios GitHub ou videoaulas locais, ou estruturar notas técnicas sobre
  qualquer tópico de estudo e preparar insumos para uma aula-interativa.
---

# Research Assistant

Pesquisa estruturada com foco em fontes primárias e preparação de material base para estudo profundo, sessões do `socratic-tutor` e geração de `aula-interativa`.

## Quando usar
- Antes de criar uma `aula-interativa` sobre um tema novo ou técnico.
- Quando o usuário pedir resumo técnico com fontes verificadas, comparativos ou glossário de pré-requisitos.
- Para destrinchar capítulos de materiais colocados localmente em `conteudo/` (PDFs, livros, videoaulas `.mp4`/`.mp3` ou legendas `.srt`/`.vtt`).
- Para transformar **vídeos ou playlists do YouTube** em notas técnicas estruturadas com timestamps e fontes primárias.
- Para destrinchar módulos ou fluxos de **repositórios GitHub** clonados via `scripts/ingest_repo.py`, citando arquivos e linhas reais do código.
- Para preencher lacunas conceituais registradas em `progresso/<materia>.md`.

## Fluxo de execução

1. **Identificar escopo, matéria e fontes**
   - Determine a matéria (`<materia>`) e o slug em `kebab-case` do tópico (`<topico>`).
   - Verifique se já existe material em `materias/<materia>/<topico>/`, materiais locais em `conteudo/` ou histórico em `progresso/<materia>.md`.
   - **Se o usuário enviar um vídeo ou playlist do YouTube:** execute o script de ingestão para extrair metadados e transcrições em `conteudo/youtube/<slug>/` (pasta ignorada no Git):
     ```bash
     .venv/bin/python scripts/ingest_youtube.py "<URL>" --lang pt,pt-BR,en
     ```
     Para playlists extensas, use `--range 1-5` ou `--limit 5` para processar por blocos, e cite o vídeo com URL e timestamps (`[MM:SS]`) nas notas.
   - **Se o usuário enviar um repositório GitHub (`owner/repo` ou URL):** execute `python3 scripts/ingest_repo.py "<owner/repo>"` (com `--subdir` / `--focus` para repositórios grandes e `--private` se for privado), leia primeiro `conteudo/repos/<owner>-<repo>/repo-map.md` e depois inspecione apenas os arquivos do módulo/fluxo em estudo, citando caminhos e linhas reais em `notas.md`.
   - **Se o usuário enviar videoaulas/áudios locais em `conteudo/`:** leia diretamente o arquivo de mídia ou a legenda (`.srt`/`.vtt`/`.txt`) quando disponível.

2. **Priorizar fontes primárias**
   - Priorize documentação oficial, especificações técnicas (RFCs, normas), papers originais e livros-texto de referência.
   - Nunca invente citações, números ou benchmarks. Marque explicitamente quando um dado for ilustrativo.

3. **Produzir os artefatos em `materias/<materia>/<topico>/`**
   - Crie `notas.md` usando [templates/nota-pesquisa.md](./templates/nota-pesquisa.md).
   - Inclua sempre:
     - **Objetivo observável** (o que o estudante saberá explicar/aplicar ao fim).
     - **Mapa de pré-requisitos** (conceitos necessários antes deste tópico).
     - **Modelo mental e mecanismo central** (explicado sem jargão vazio).
     - **Caso concreto / exemplo calculado** (pronto para virar caso único na `aula-interativa`).
     - **Armadilhas comuns e misconcepções** (ótimo insumo para o `socratic-tutor`).
     - **Fontes primárias** com título, tipo, referência/URL e escopo.

4. **Integrar com o próximo passo do estúdio**
   - Ao finalizar, sugira o encadeamento ideal:
     - Transformar `notas.md` em aula visual com **`aula-interativa`**, ou
     - Iniciar diagnóstico/ensino ativo com **`socratic-tutor`**.
