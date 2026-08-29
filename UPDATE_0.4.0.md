# Aplicação da atualização 0.4.0

Esta atualização parte do commit `998665e`.

## Corrige
- Módulo `analysis.py` existente, mas desconectado.
- Documentação que anunciava Bulk Data sem endpoints correspondentes.
- Import quebrado: `main.tsx` procurava `types.ts`, mas o repositório possuía `type.ts`.
- Ausência de intenção, estratégia e win condition no modelo de deck.
- Falta de migração para volumes SQLite antigos.

## Aplicar
Extraia o ZIP na raiz do projeto, preservando os caminhos. Depois remova o arquivo antigo:

```bash
rm frontend/src/type.ts
```

No Windows PowerShell:

```powershell
Remove-Item frontend/src/type.ts
```

Reconstrua:

```bash
docker compose down
docker compose up --build
```

Não use `docker compose down -v`.

## Primeiro uso
1. Abra a aplicação.
2. Use **Atualizar Scryfall** e aguarde o estado `Catálogo local atualizado`.
3. Selecione um deck e abra **Análise**.
4. Informe intenção, estratégia e win condition declaradas.

## Validação executada
- Build de produção Vite.
- Compilação sintática de todo o backend.
- Testes existentes do analisador.
- Verificação de whitespace do diff.
