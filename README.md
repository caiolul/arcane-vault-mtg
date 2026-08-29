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
Use **Atualizar Scryfall** para baixar o Bulk Data `Oracle Cards` e importar uma representação de cada carta funcional no SQLite em segundo plano. A interface mostra o estado e a quantidade processada. A consulta individual continua como fallback para cartas ainda ausentes no catálogo.

As imagens não são baixadas em massa: suas URLs são armazenadas e o navegador carrega apenas as artes utilizadas.

## Análise de decks
Selecione um deck e abra **Análise**. O sistema identifica cores, possíveis tribos, estratégias, win conditions, combos conhecidos e sugere um bracket Commander com explicação. O usuário pode declarar intenção, estratégia e win condition para contextualizar o resultado.

A análise é heurística e explicável; não substitui a conversa pré-jogo.

## Compatibilidade do banco
Na inicialização, uma migração aditiva inclui as colunas introduzidas nas versões 0.3 e 0.4 sem apagar o volume existente.

## Estrutura
- `backend/app`: API, banco, regras de inventário/deck e cliente Scryfall.
- `frontend/src`: interface responsiva.
- `docker-compose.yml`: execução local completa.
- `CONTEXT.md`: regras e próximos passos.
- `EVOLUTION.md`: histórico das entregas e limitações.
- `CHANGELOG.md`: resumo por versão.
