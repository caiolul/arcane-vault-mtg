# Evolução do Arcane Vault

Este arquivo registra decisões de produto e alterações técnicas. Cada nova entrega deve acrescentar uma entrada sem apagar o histórico.

## 0.4.0 — integração e coerência

- Conectados os módulos de catálogo e análise que estavam presentes, mas sem rotas ou interface.
- Adicionada migração compatível com volumes antigos.
- Corrigido o nome do arquivo de tipos do frontend.
- Documentação revisada para refletir somente funcionalidades executáveis.
- Mantida a decisão de catálogo Oracle completo com imagens sob demanda.

## 0.3.0 — catálogo local e inteligência de decks

### Catálogo
- Substituído o enriquecimento exclusivamente sob demanda por sincronização opcional do `Oracle Cards` Bulk Data do Scryfall.
- Download e importação executados em segundo plano, com estado e progresso consultáveis pela interface.
- Importação em streaming (`ijson`) para não carregar o arquivo inteiro na memória.
- Mantido o enriquecimento unitário como fallback para cartas ausentes.
- Imagens continuam remotas e são carregadas pelas URLs do Scryfall; baixar todas as artes antecipadamente foi evitado para não tornar a instalação excessivamente pesada.

### Banco
- `card_cache` agora armazena Oracle ID, valor de mana, identidade de cor, palavras-chave, edição, raridade e número de coleção.
- `decks` agora guarda intenção (`fun`, `casual`, `optimized`, `cedh`), estratégia e win condition declaradas.
- Migração SQLite aditiva automática preserva instalações e volumes existentes.

### Análise
- Identificação de cor: monocolor, guildas, tricolores, quatro cores e five colors.
- Detecção inicial de tipos de criatura predominantes.
- Estratégias inferidas por evidências do texto Oracle.
- Win conditions classificadas como combate, burn, drain, mill ou vitória alternativa.
- Detecção conservadora de combos conhecidos. O sistema não trata qualquer sinergia como combo.
- Sugestão de bracket considera intenção, Game Changers, fast mana, mass land denial e combos conhecidos.
- Toda análise apresenta evidências, alertas e aviso de que bracket não é uma verdade matemática.

### Experiência
- Nova área de análise do deck.
- Objetivo, estratégia e win condition podem ser declarados pelo usuário.
- Deck ativo selecionável na navegação.
- Catálogo exibe estado, quantidade e progresso da atualização.
- Arrastar cartas para o painel do deck funciona no desktop; botão de adicionar permanece no mobile.
- Remoção de cartas diretamente no painel do deck.

### Limitações conhecidas
- O catálogo usa uma impressão representativa por nome; o inventário ainda não distingue edição/número de coleção.
- A lista de combos é pequena e explícita. Integração com uma base especializada está planejada.
- A atualização do catálogo não baixa todas as imagens; o navegador as obtém e armazena em cache conforme o uso.
- A inferência de estratégia usa regras explicáveis, não um modelo de linguagem.

## 0.2.1 — importação segura
- Duplicatas de `pasta + carta` são agrupadas e têm as quantidades somadas.
- Falhas de importação executam rollback e preservam o inventário anterior.
- Frontend aceita erros JSON ou texto simples.

## 0.2.0 — versão Docker
- FastAPI, React/Vite, SQLite persistente, Nginx e Docker Compose.
- Inventário por pastas, criação de decks e cache sob demanda do Scryfall.
