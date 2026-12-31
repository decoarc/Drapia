---
name: Drapia
description: Provador local com o visual habitual de uma ferramenta de prova.
colors:
  primary: "#2563eb"
  primary-deep: "#1d4ed8"
  on-primary: "#ffffff"
  ink: "#111827"
  secondary: "#4b5563"
  ground: "#f3f4f6"
  panel: "#ffffff"
  wash: "#f9fafb"
  line: "#e5e7eb"
  line-strong: "#d1d5db"
  danger: "#b42318"
  selection: "#dbeafe"
typography:
  title:
    fontFamily: "Source Sans 3, sans-serif"
    fontSize: "20px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  body:
    fontFamily: "Source Sans 3, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.45
  label:
    fontFamily: "Source Sans 3, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.45
rounded:
  control: "8px"
  drop: "10px"
  panel: "12px"
spacing:
  tight: "8px"
  base: "16px"
  section: "28px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.control}"
    padding: "12px 14px"
  button-primary-hover:
    backgroundColor: "{colors.primary-deep}"
    textColor: "{colors.on-primary}"
  button-secondary:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "9px 14px"
  input:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "9px 12px"
---

# Design System: Drapia

## Overview

**Creative North Star: "O provador habitual"**

A página é uma ferramenta clara para provar uma peça. O fundo é cinza frio, os painéis são brancos, e a ação principal é azul. A pessoa encontra as fotos à esquerda, o resultado à direita e o que já guardou logo abaixo.

O visual recusa o protótipo cinza com Segoe UI e qualquer enfeite que esconda a prova. Fotos reais ocupam os quadros. O texto permanece em português e direto.

**Key Characteristics:**
- Fundo cinza frio e painéis brancos com borda fina
- Source Sans 3 em toda a página
- Azul só na ação principal, na seleção e no foco
- Fotos da pessoa, da peça e do resultado em tamanho de leitura

## Colors

A paleta é neutra e fria, com um azul de ação.

### Primary
- **Azul de prova** (#2563eb): botão Provar, Guardar, item selecionado e anel de foco.
- **Azul pressionado** (#1d4ed8): hover do botão principal.
- **Branco sobre o azul** (#ffffff): texto do botão principal.

### Neutral
- **Tinta** (#111827): títulos e texto principal.
- **Texto de apoio** (#4b5563): dicas, legendas e a frase do cabeçalho.
- **Chão** (#f3f4f6): fundo da página.
- **Painel** (#ffffff): cabeçalho, formulário, resultado e diálogo.
- **Lavagem** (#f9fafb): quadro vazio e fundo das fotos.
- **Linha** (#e5e7eb): borda dos painéis.
- **Linha forte** (#d1d5db): borda de botão, campo e quadro tracejado.
- **Erro** (#b42318): mensagens de falha.
- **Seleção de texto** (#dbeafe): fundo da seleção.

### Named Rules
**The One Blue Rule.** O azul marca a ação principal, a seleção e o foco. O resto da página fica em cinza e branco.

## Typography

**Body Font:** Source Sans 3, with sans-serif fallback

A face é a mesma em título, corpo e controles. O título da página é 20px em negrito. O corpo é 15px. Dicas e legendas são 14px na cor de apoio.

### Hierarchy
- **Title** (700, 20px, 1.2, -0.02em): nome Drapia no cabeçalho.
- **Body** (400, 15px, 1.45): texto da página e controles.
- **Label** (400, 14px, 1.45): dicas, legendas e texto de apoio.

## Layout

O cabeçalho tem 60px. A área principal usa duas colunas: o formulário até 400px e o resultado no restante. O espaçamento externo é 28px no desktop e 16px abaixo de 820px. Abaixo dessa largura, as colunas empilham. Guarda-roupa, fotos e histórico seguem na mesma página, em grade de cards.

## Elevation & Depth

A página é plana. Painéis, cards e diálogos se separam pelo fundo branco e pela borda fina. Não há sombra de elevação.

## Shapes

Painéis e diálogos usam canto de 12px. Quadros de foto usam 10px. Botões e campos usam 8px. O quadro vazio tem borda tracejada; o quadro preenchido tem borda sólida.

## Components

### Buttons
Controles retangulares com canto de 8px. O principal é azul com texto branco e peso 700. O secundário é branco com borda cinza. Desabilitado fica a 45% de opacidade. O foco mostra um anel azul de 3px.

### Inputs
Campos brancos com borda cinza forte, canto de 8px e o mesmo tipo do corpo. O placeholder usa a cor de apoio.

### Cards
Cards de peça e de foto são painéis brancos com imagem contida e o nome embaixo. O card em uso ganha borda azul.

### Photo drops
Dois quadros lado a lado, proporção 3/4. Vazios, mostram o nome e a instrução. Preenchidos, mostram a foto inteira, sem corte.

### Result
O resultado fica num painel branco. A comparação com a foto original usa uma faixa arrastável sobre a imagem.

### Dialogs
Diálogos são painéis brancos com canto de 12px sobre um véu escuro.

## Do's and Don'ts

### Do:
- **Do** manter o fundo #f3f4f6, os painéis brancos e o azul #2563eb na ação principal.
- **Do** usar Source Sans 3 nos títulos, no corpo e nos controles.
- **Do** mostrar a foto inteira nos quadros e no resultado.
- **Do** deixar Provar como o único botão azul de largura total do formulário.

### Don't:
- **Don't** voltar à Segoe UI ou ao azul antigo #1f4fd1.
- **Don't** cortar a foto da peça ou da pessoa para preencher o quadro.
- **Don't** usar sombra larga nos painéis, cards ou diálogos.
- **Don't** esconder a frase de que as fotos ficam neste computador.
