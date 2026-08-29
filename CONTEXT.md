# Contexto técnico e funcional

## Decisões atuais
- Backend: Python 3.12 + FastAPI + SQLAlchemy.
- Banco local: SQLite persistido em volume Docker.
- Frontend: React + TypeScript + Vite, servido por Nginx.
- Catálogo: Bulk Data `Oracle Cards` do Scryfall em SQLite, com busca unitária como fallback.
- Sem login nesta fase: uso pessoal e local.

## Regras
- Commander: objetivo de 100 cartas e suporte a comandante.
- Construído: mínimo de 60 cartas.
- Cada deck não pode usar mais cópias de uma carta do que existe no inventário. Decklists diferentes são independentes.
- Importar um inventário substitui o inventário anterior, mas mantém decks.
- A análise automática deve sempre explicar suas evidências e permitir correção pelo usuário.
- Bracket é uma sugestão; intenção e conversa pré-jogo continuam necessárias.
- "Tribo" significa tipo de criatura; Izzet/Golgari etc. são combinações de cores.

## Próximas melhorias
1. Validação de identidade de cor e singleton ao adicionar cartas.
2. Curva de mana, fontes coloridas e distribuição de tipos.
3. Identificar edição e impressão exatas no inventário.
4. Integrar base ampla de combos e detectar peças ausentes.
5. Movimentar cartas entre pastas e adicionar sideboard.
6. Substituir a migração aditiva por Alembic antes de mudanças destrutivas.

Veja `EVOLUTION.md` para o histórico completo.
