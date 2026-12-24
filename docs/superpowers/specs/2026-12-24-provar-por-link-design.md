# Provar uma peça pelo link do produto

Situação: aprovado, construído e confirmado pelo usuário em 2026-12-24; falta anotar o resultado por loja.

## Por quê

Hoje é preciso salvar ou copiar a foto da peça. O usuário quer enviar só o link do produto.

## Como funciona para o usuário

1. Cola o link no quadro da peça, com Ctrl+V ou no campo "ou cole o link do produto".
2. A loja abre em uma aba de fundo do Chrome por alguns segundos e se fecha.
3. O Drapia mostra as fotos do produto. O usuário escolhe uma, de preferência a da peça sozinha.
4. A foto entra no quadro da peça e o resto segue como hoje.

## Caminhos considerados

| Caminho | Troca |
|---|---|
| **A. Extensão do Chrome (escolhido pelo usuário)** | Usa o navegador da pessoa, que a Zara aceitou. Exige instalar a extensão uma vez |
| B. Busca direta pelo servidor do Drapia | Sem extensão, mas a Zara responde 403 |
| C. Botão na página da loja | Exige a mesma extensão e a pessoa não cola o link. Pode entrar depois |

## O que foi verificado (2026-12-24, uma peça da Zara, no Chrome do usuário)

- A página traz a lista de fotos nos dados do produto (JSON-LD, `ProductGroup.image`).
- As fotos baixam de dentro da página em 1920 × 2880, sem precisar de print.
- Não verificado: outras lojas; o mesmo download em loja real pela extensão própria, com a aba de fundo (com loja falsa, funciona).

## Partes

**Extensão (`extension/`, Manifest V3, sem dependências)**
- Conversa só com a página do Drapia em `http://127.0.0.1:8420`.
- Recebe um link `https`, abre a aba de fundo, lê as fotos do JSON-LD (`Product` ou `ProductGroup`) e, na falta dele, a `og:image`. Baixa até 12 fotos de dentro da página e as devolve.
- Fecha só a aba que abriu.
- Já vem com permissão para a Zara. Em uma loja nova, pede permissão só para aquele site, em vez de acesso a todos.

**Página (`app/static/`)**
- Campo de link, escolha entre as fotos e mensagens de erro. A foto escolhida vira um arquivo comum e usa o envio que já existe.
- Sem a extensão instalada, explica como instalar.

**Servidor e motor:** sem mudança.

## Quando algo dá errado

| Caso | O que acontece |
|---|---|
| Loja bloqueia, pede CAPTCHA ou não lista fotos | Para, traz a aba da loja para a frente e pede para colar a imagem. Nunca tenta contornar o bloqueio |
| Demora mais de 20 s | Mesmo aviso |
| Link inválido ou que não é `https` | Aviso no quadro, nada é aberto |
| Foto com a roupa em modelo | Recusada ao provar, como hoje, até o item B4 |

## Limites

- A foto da pessoa nunca passa pela extensão. A loja vê só uma visita comum do navegador.
- O Drapia passa a precisar de internet apenas ao usar um link.
- Fora desta etapa: aceitar peça em modelo (B4), guardar preço e loja (C4), outros navegadores, publicar na Chrome Web Store, escolher a foto sozinho.

## Pronto quando

- Colar o link da jaqueta da Zara e escolher a foto da peça sozinha resulta em uma prova, sem copiar imagem.
- Os casos de erro acima foram vistos funcionando.
- Links de outras lojas que o usuário usa foram testados e o resultado de cada uma anotado.
