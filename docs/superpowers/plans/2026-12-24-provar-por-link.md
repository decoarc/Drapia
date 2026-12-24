# Provar por link: plano

**Objetivo:** colar o link de um produto e usar uma das fotos da loja como peça.
**Desenho:** [design](../specs/2026-12-24-provar-por-link-design.md). Execução direta, sem subagentes e sem commits até o usuário autorizar.

## Contrato

- `bridge.js` marca `<html data-drapia-ext>`; sem a marca, a página explica a instalação.
- Página para extensão: `postMessage({drapia: "buscar", id, url})` e `{drapia: "parar", id}`.
- Extensão para página: `{drapia: "foto", id, n, data}` (data URL), `{drapia: "fim", id}`, `{drapia: "erro", id, text}`.

## Tarefas

- [x] 1. `extension/tests/e2e.mjs`: Chrome temporário com loja falsa. Ver falhar.
- [x] 2. `extension/`: `manifest.json`, `worker.js`, `bridge.js`, `permit.html`, `permit.js`.
- [x] 3. `app/static/`: campo de link, escolha da foto, erros.
- [x] 4. Testes passando; instruções em `extension/README.md`; spec atualizada.
- [ ] 5. Com o usuário: instalar e provar a jaqueta real pelo link; testar outras lojas.

## Entradas que mais podem incomodar (cobertas em 1)

- Texto de compartilhamento com o link no meio: usar o link.
- Parte das fotos falha: mostrar as que vieram.
- Loja sem dados do produto, só `og:image`: usar essa foto.
- Cancelar ou buscar outro link no meio: fechar a aba e ignorar respostas antigas.
- Página da loja que nunca responde: avisar em 20 s.
