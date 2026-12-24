# Extensão do Drapia

Permite provar uma peça colando o link do produto. Abre a loja em uma aba de fundo do seu Chrome, traz as fotos do produto para o Drapia e fecha a aba.

## Instalar (uma vez)

1. No Chrome, abra `chrome://extensions`.
2. Ligue **Modo do desenvolvedor**, no canto superior direito.
3. Clique em **Carregar sem compactação** e escolha esta pasta, `extension`.
4. Recarregue a página do Drapia.

Não mova nem apague a pasta: o Chrome lê a extensão dela. Depois de uma atualização do código, clique no botão de recarregar da extensão em `chrome://extensions`.

## Acesso

- Conversa só com `http://127.0.0.1:8420`.
- Vem liberada para `zara.com`. Em outra loja, pede permissão só para aquele site.
- Não recebe a foto da pessoa. Se a loja bloquear a página, para e pede a imagem.

## Testes

`node extension/tests/e2e.mjs` usa um Chrome temporário e uma loja falsa local, sem internet. Não cobre o clique em "Permitir" na janela do Chrome nem lojas reais.
