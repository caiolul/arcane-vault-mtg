# Contexto técnico e funcional

## Decisões atuais
- Backend: Python 3.12 + FastAPI + SQLAlchemy.
- Banco local: SQLite persistido em volume Docker.
- Frontend: React + TypeScript + Vite, servido por Nginx.
- Catálogo: API oficial do Scryfall com cache sob demanda.
- Sem login nesta fase: uso pessoal e local.

## Regras
- Commander: objetivo de 100 cartas e suporte a comandante.
- Construído: mínimo de 60 cartas.
- Um deck não pode consumir mais cópias de uma carta do que a soma disponível no inventário.
- Importar um inventário substitui o inventário anterior, mas mantém decks.

## Próximas melhorias
1. Movimentar cartas/quantidades entre pastas.
2. Validação de identidade de cor e singleton de Commander.
3. Edição e exclusão de decks; sideboard; categorias internas.
4. Importação em lote do Scryfall e fila visual de progresso.
5. Curva de mana, distribuição de cores e tipos.
6. Testes de regras e migrações Alembic.
