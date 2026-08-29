# Changelog

## 0.4.0 — integração completa do catálogo e análise
- Corrigido o import quebrado `./types`/`type.ts` em clones limpos.
- Sincronização Bulk Data do Scryfall conectada ao backend e ao frontend.
- Estado e progresso do catálogo disponíveis na interface.
- Migração aditiva preserva volumes das versões 0.2 e 0.3.
- Decks armazenam intenção, estratégia e win condition declaradas.
- `analysis.py` agora é consumido por `GET /decks/{id}/analysis`.
- Nova tela responsiva de análise com cores, tribos, estratégias, condições de vitória, combos, alertas e bracket.
- Drag-and-drop restaurado no desktop; botão de adicionar continua disponível.
- Documentação alinhada ao comportamento real.
- Build do frontend reproduzível com `package-lock.json` e `npm ci`.

## 0.3.0 — CRUD e experiência
- CRUD de decks, definição de comandante e decklists independentes.
- Skeletons, empty states, feedback e navegação mobile.
- Cliente Scryfall compartilhado e tratamento de erros temporários.
- Foreign keys SQLite e healthcheck no Compose.
