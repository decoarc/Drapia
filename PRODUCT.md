# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Hoje o Drapia é usado por uma pessoa, no próprio computador, para provar roupas em foto antes de comprar. A intenção é disponibilizar o app a outras pessoas depois. A página precisa ser amigável para qualquer público, não só para quem a construiu.

Situação: a pessoa está escolhendo uma peça, muitas vezes numa loja online, e não tem como experimentá-la. Ela quer ver a peça em si e guardar o produto para decidir a compra depois.

## Product Purpose

Provar uma peça numa foto da própria pessoa, ver o resultado de perto, e salvar produtos com o link e as informações da peça para uma compra futura.

O sucesso é a pessoa conseguir provar, inspecionar o resultado e reencontrar o produto salvo, sem mandar as fotos do corpo para fora do computador.

## Positioning

Um provador e um guarda-roupa de produtos que rodam no computador da pessoa. As fotos do corpo ficam neste PC. O resultado é uma visualização da peça informada, não uma indicação de tamanho ou caimento. Um provador que envia a foto do corpo para um serviço remoto não copia essa regra.

## Operating Context

Página aberta no navegador em `http://127.0.0.1:8420`, a partir de `iniciar.bat`. O servidor escuta só neste computador.

Fluxo atual, a preservar: escolher a foto da pessoa e a foto da peça (arquivo, arrastar ou colar); ou colar o link do produto e escolher uma foto da loja, com a extensão do Chrome. Gerar a prova, comparar com o original, guardar no guarda-roupa, guardar fotos, rever o histórico, baixar e excluir.

Fotos, peças e resultados ficam em `%LOCALAPPDATA%\drapia\data`. O servidor não acessa a rede. Ao colar um link, a extensão do Chrome abre a loja e devolve as fotos do produto.

O computador de desenvolvimento tem uma RTX 4070 Laptop com 8 GB.

## Capabilities and Constraints

Já existe na página: prova com foto da pessoa e da peça; colar, arrastar e escolher arquivo; buscar fotos pelo link do produto; progresso e cancelamento; comparar antes e depois; histórico; guardar, editar, buscar e excluir peças e fotos; baixar e excluir a prova.

O guarda-roupa atual guarda nome, tipo e observações. Ainda não guarda o link do produto nem os dados da peça para uma compra futura. A lista de desejos com link, loja e preço está no escopo e ainda não foi construída.

Pedido confirmado nesta conversa, ainda não construído:
- Perfil do usuário, no qual a pessoa adiciona uma foto de corpo inteiro.
- Zoom no visualizador do resultado.
- Salvar produtos com o link e as informações da peça, para querer comprar depois.

Regras do produto, já definidas nos testes e no escopo:
- O resultado precisa parecer natural.
- O provador só veste a peça informada.
- A jaqueta pode sair aberta ou fechada.
- O restante da foto (rosto, pose, fundo) não deve mudar.
- Tudo roda no PC: sem nuvem, sem API paga, fotos só neste computador.
- O motor de IA pode ser trocado sem refazer o resto.
- O resultado é uma visualização. Não indica tamanho nem caimento.
- A página fala português.

Estado em aberto, com efeito no que a página consegue mostrar hoje:
- O motor FASHN foi removido a pedido. O FLUX.2 Klein 4B, em 4 bits, foi o resultado escolhido para seguir e ainda não está ligado ao app. Sem motor, a página não sobe.
- Calças, vestidos, conjuntos e a lista de desejos ainda não estão no app. O provador construído até aqui aceita peça de cima.
- Oferecer o Drapia a outras pessoas é intenção futura. Hoje o app atende só este computador. Contas e nuvem estão fora desta versão.
- Quais campos além do link e das informações da peça entram no produto salvo (loja, preço, data) não foram fechados. O escopo cita link, loja e preço datado.

## Brand Commitments

O nome na página é Drapia. O README ainda chama o nome de provisório.

A voz da página é direta, em português. A frase atual do cabeçalho é: "Suas fotos ficam neste computador."

Não há logotipo nem outro arquivo de marca.

Preferência visual registrada: a página segue o visual habitual de um provador, escolhido para esta interface.

## Evidence on Hand

Há fotos e resultados de teste no computador, fora do repositório, em `%LOCALAPPDATA%\drapia\data`. O teste do Klein 4B ficou em `%LOCALAPPDATA%\drapia\klein\`.

Não há depoimentos, usuários externos, imprensa ou peças de marca. Não fabricar esses materiais.

## Product Principles

1. As fotos do corpo ficam neste computador.
2. A prova mostra a peça que a pessoa informou, e o resto da foto permanece.
3. O resultado serve para ver a peça, não para indicar tamanho.
4. Um produto salvo guarda o link e as informações para a compra depois.
5. Qualquer pessoa deve conseguir usar a página, sem conhecer o projeto por dentro.

## Accessibility & Inclusion

A página deve ser amigável para todos os públicos. Nenhum padrão de acessibilidade específico foi pedido. Teclado, contraste e leitura em tela estreita fazem parte dessa exigência.
