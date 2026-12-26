# Drapia: feito, falta e próximo passo

Situação em 2026-12-26. Visão completa do produto: [PROJECT_SCOPE.md](../PROJECT_SCOPE.md). Itens marcados com **(proposta)** ainda dependem da sua confirmação.

## 1. Resumo

O Drapia é um guarda-roupa digital com provador virtual que roda no próprio PC, pelo navegador, sem enviar fotos para a nuvem.

Hoje existe **um provador que veste uma peça de cima em uma foto**, com guarda-roupa e fotos salvas. Conjuntos e lista de desejos ainda não existem.

**Próximo passo (a confirmar com você):** usar o guarda-roupa com peças reais e fechar a Fase 0; depois, calças (B2).

## 2. Regras do produto

Definidas por você durante os testes ou no escopo:

1. O resultado precisa parecer natural. Colagem simples não serve.
2. O provador só veste a peça informada. Não pode inventar outra, como uma camisa sob a jaqueta.
3. A jaqueta pode sair aberta ou fechada.
4. O restante da foto (rosto, pernas, fundo) não deve mudar.
5. Tudo roda no PC: sem nuvem, sem API paga, e as fotos ficam só no computador.
6. O motor de IA pode ser trocado sem refazer o resto.
7. O resultado é uma visualização. Não indica tamanho nem caimento.

## 3. O que foi feito

### Decisões
- App Android trocado por página web local ([ADR 0002](adr/0002-app-web-local-no-pc.md)). A pasta `android/` está parada.
- Provador por colagem testado e **rejeitado** por não parecer natural ([registro](../experiments/geometric/README.md)).
- FASHN VTON 1.5 escolhido como motor provisório ([registro](../experiments/fashn/README.md)).

### Página (`app/`, aberta por `iniciar.bat`)

| Função | Situação |
|---|---|
| Colar a foto da pessoa e a da peça (Ctrl+V) | Testado na página |
| Escolher arquivo ou arrastar a foto | Testado na página com eventos simulados |
| Buscar a foto da peça pelo link do produto (extensão do Chrome) | Feito. Você instalou a extensão e confirmou que funciona em 2026-12-24 |
| Gerar prévia, ver o progresso e cancelar | Testado na página |
| Comparar antes e depois, ver o histórico | Testado na página |
| Peça vestida em modelo: duas versões para escolher e aviso sobre jaqueta aberta | Testado na página com o motor real e uma camisa (39 s) |
| Gerar versão final | Feito, imagem final gerada com a jaqueta |
| Baixar e excluir | Excluir testado na página; em Baixar, o link entrega a imagem, mas o clique não foi feito |
| Liberar os modelos após 5 minutos sem provas | Feito, medido com o motor real |
| Guarda-roupa e minhas fotos: guardar, editar, buscar, excluir e provar sem reenviar | Testado na página com motor simulado |
| Tela estreita (390 px) | Conferida, sem rolagem lateral |
| Aviso e nova tentativa quando surge tecido que não é da peça | Feito, calibrado com uma só jaqueta |
| Recusa de acesso vindo de outros sites | Coberto por teste automático |

Os 28 testes automáticos passaram na última execução. Eles usam um motor simulado: não avaliam a qualidade das imagens.

### Medições (RTX 4070 Laptop, 8 GB)

| Medida | Valor |
|---|---|
| Prévia | 18 a 21 s (31 s na primeira) |
| Versão final | cerca de 55 s, com o carregamento |
| Memória da placa de vídeo | cerca de 6,8 GB em uso |
| RAM, pico ao carregar | 3,6 GB (antes da correção: 6,4 GB) |
| Memória reservada com os modelos carregados | cerca de 7,8 GB (antes: 9,3 GB) |
| Memória reservada após liberar | cerca de 3,3 GB, estável em 5 ciclos |
| Memória da placa após liberar | menos de 0,2 GB |

A primeira prova depois de uma pausa volta a levar cerca de 30 s. Com a mesma semente, a segunda prova de uma sessão difere levemente da primeira (média de 0,4 em 255); isso já ocorria antes da correção.

### Qualidade observada

| Caso | Resultado |
|---|---|
| Jaqueta em homem de shorts | Natural e sem camisa inventada. Na final, gola dobrada e zíper do bolso esquerdo incompleto |
| Camiseta cinza em mulher | Bom, após corrigir mangas inventadas |
| Camiseta branca em homem | Bom |
| Camiseta azul em homem de braço erguido | Defeito na gola |

São poucos casos: mostram que o caminho é viável, não que a qualidade está garantida.

## 4. O que falta

### A. Terminar a Fase 0 (viabilidade)

| # | Item | Pronto quando |
|---|---|---|
| A1 | Teste com fotos e peças reais | **Aprovado por você em 2026-12-24** ("agradável"), sem anotação por peça |
| A2 | Consumo de RAM | **Feito em 2026-12-24** |
| A3 | Funcionar sem internet | **Quase:** prova completa com as conexões do Python bloqueadas e nenhuma tentativa de acesso. Falta uma com o Wi-Fi desligado |
| A4 | Testes pendentes da página | **Quase:** falta só clicar em Baixar e arrastar um arquivo real |
| A5 | Licenças | Termos de todos os componentes lidos. O `fashn-human-parser` herda a licença NVIDIA do SegFormer (ver riscos). Obrigatório antes de uso comercial |
| A6 | Relatório | Veredito em `docs/fase-0-relatorio.md` |

**A2 tem um motivo concreto:** em 2026-12-24 o servidor foi encerrado porque o PC ficou com pouca RAM. Não se sabe se a causa foi o Drapia, mas ele pesava: montava o modelo inteiro na RAM antes de enviá-lo à placa e o mantinha até a janela ser fechada. Os dois pontos foram corrigidos.

### B. Melhorar o provador
- B1. Fidelidade de detalhes: gola, zíper, bolsos, estampas e logotipos.
- B2. Calças, shorts e saias.
- B3. Vestidos e macacões.
- B4. Foto de peça vestida em modelo, comum em lojas. **Feito para peça fechada em 2026-12-24.** Testado com 5 peças ([registro](../experiments/fashn/README.md)): viável para peça fechada, mas nenhum dos dois modos venceu em todas. Com jaqueta aberta, a camiseta do modelo vem junto, o que fere a regra 2; o app não detecta esse caso, só avisa. Falta separar a jaqueta da roupa de baixo.
- B5. Várias peças na mesma foto.
- B6. Poses difíceis e fotos de lado ou de costas.

### C. Construir o resto do produto

| # | Módulo | Pronto quando |
|---|---|---|
| C1 | Guarda-roupa | **Feito em 2026-12-26, falta seu uso com peças reais.** Só peças de cima, como o provador. Cadastrar, editar, buscar e excluir peças; provar uma peça salva sem enviá-la de novo |
| C2 | Minhas fotos | **Feito em 2026-12-26, falta seu uso.** Guardar, trocar e excluir as fotos da pessoa |
| C3 | Conjuntos e coleções | Salvar combinações de peças próprias e desejadas |
| C4 | Lista de desejos | Guardar link, loja e preço datado; somar o que falta comprar |
| C5 | Importar por link | Fotos pelo link: feito ([desenho](superpowers/specs/2026-12-24-provar-por-link-design.md)), confirmado por você em 2026-12-24; falta anotar quais lojas funcionam. Nome, loja e preço ficam com C4 |
| C6 | Backup | Exportar e importar tudo, sem fotos do corpo nos arquivos compartilhados por padrão |

### Fora desta versão
Contas, rede social, nuvem, pagamentos, afiliados, recomendação de tamanho e app de celular.

## 5. Teste A1 (aprovado em 2026-12-24)

**Você faz:**
1. Feche programas pesados e abra `iniciar.bat`.
2. Use uma foto sua de frente, com o corpo inteiro e os braços soltos.
3. Prove de 3 a 5 peças de cima que usaria de verdade. Inclua uma com estampa ou logotipo e uma de manga longa. A foto deve mostrar só a peça, em fundo liso.
4. Para cada uma, anote:

| Peça | Parece natural? | É a mesma peça? | Inventou algo? | O que incomodou |
|---|---|---|---|---|
| | | | | |

**Critério de aprovação (proposta):** pelo menos 4 de cada 5 peças naturais e reconhecíveis, e nenhuma roupa inventada.

**Depois do teste (proposta):**

| Resultado | O que fazer |
|---|---|
| Aprovado | Fechar a Fase 0 e seguir a ordem abaixo |
| Natural, mas com detalhes errados | Fazer B1 antes de qualquer outra coisa |
| Não natural | Comparar com o FLUX.2 Klein 4B comprimido, ainda não testado neste PC |

**Ordem após a aprovação (proposta):** guarda-roupa e minhas fotos (C1, C2) → calças (B2) → vestidos (B3) → várias peças (B5) → conjuntos (C3) → lista de desejos e importação (C4, C5) → backup (C6). O guarda-roupa vem primeiro porque torna o provador útil no dia a dia. B6 entra conforme a necessidade.

**Em paralelo, sem depender do seu teste:** A5 e o que resta de A3 e A4.

## 6. Riscos

- **Tecido inventado da mesma cor da peça** passa despercebido pelo verificador.
- **Licença:** o `fashn-human-parser` herda a licença NVIDIA do SegFormer, que só permite pesquisa ou avaliação. Para vender o produto, ele terá de ser trocado ou licenciado.
- **Computador mínimo:** só foi testado neste PC. Não se sabe se funciona com menos de 8 GB de memória de vídeo.

## 7. Decisões suas

1. O critério de aprovação da seção 5 está bom?
2. A ordem está certa, ou calças vêm antes do guarda-roupa?
3. O produto será só para você ou poderá ser vendido? Isso define a urgência das licenças.
