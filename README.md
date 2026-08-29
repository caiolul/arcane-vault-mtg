# Arcane Vault — versão local com Docker

Gerenciador de coleção e decks de Magic com backend Python/FastAPI, frontend React e cache local dos dados do Scryfall.

## Requisitos
- Docker Desktop no Windows/macOS, ou Docker Engine + Compose no Linux.

## Executar
```bash
docker compose up --build
```
Abra `http://localhost:3000`. A documentação da API fica em `http://localhost:8000/docs`.

Os dados ficam no volume Docker `arcane_data` e sobrevivem à recriação dos containers. Para parar: `docker compose down`. Não use `docker compose down -v` salvo se quiser apagar o banco.

## Importação
Aceita CSV com `folder_name`, `card_name`, `quanttity`, além das variantes corrigidas `folder`, `name`, `quantity`. A coluna `Unnamed: 0` é ignorada. Linhas repetidas com a mesma carta e pasta são consolidadas, somando suas quantidades.

## Scryfall
Ao abrir uma carta pela primeira vez, o backend consulta `https://api.scryfall.com/cards/named?exact=...` e salva arte, custo, tipo, texto Oracle, cores e legalidades no SQLite. Consultas seguintes usam o cache. Isso respeita a recomendação do Scryfall de identificar o cliente e manter intervalo entre requisições.

## Estrutura
- `backend/app`: API, banco, regras de inventário/deck e cliente Scryfall.
- `frontend/src`: interface responsiva.
- `docker-compose.yml`: execução local completa.
- `CONTEXT.md`: regras e próximos passos.
