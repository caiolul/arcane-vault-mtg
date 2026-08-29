# Contexto técnico e funcional

## Decisões atuais
- Backend: Python 3.12 + FastAPI + SQLAlchemy.
- Banco local: SQLite persistido em volume Docker.
- Frontend: React + TypeScript + Vite, servido por Nginx.
- Catálogo: Bulk Data `Default Cards` do Scryfall em SQLite, com busca unitária como fallback.
- Sem login nesta fase: uso pessoal e local.

## Regras
- Commander: objetivo de 100 cartas e suporte a comandante.
- Construído: mínimo de 60 cartas.
- Um deck não pode consumir mais cópias de uma carta do que a soma disponível no inventário.
- Importar um inventário substitui o inventário anterior, mas mantém decks.
- A análise automática deve sempre explicar suas evidências e permitir correção pelo usuário.
- Bracket é uma sugestão; intenção e conversa pré-jogo continuam necessárias.
- "Tribo" significa tipo de criatura; Izzet/Golgari etc. são combinações de cores.

## Próximas melhorias
1. Identificar edição e impressão exatas durante a importação do inventário.
2. Validação de identidade de cor e singleton de Commander ao adicionar cartas.
3. Integrar base ampla de combos e detectar peças ausentes.
4. Curva de mana, fontes coloridas e distribuição de tipos.
5. Movimentar cartas entre pastas; editar/excluir decks; sideboard.
6. Substituir a migração aditiva por Alembic.

Veja `EVOLUTION.md` para o histórico completo.
