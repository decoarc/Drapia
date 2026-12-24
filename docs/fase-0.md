# Fase 0: viabilidade técnica (web local no PC)

Gate: um motor de provador rodando offline no PC, com resultado que o usuário considere natural, e relatório de tempo, memória de vídeo e licença. Contexto: [ADR 0002](adr/0002-app-web-local-no-pc.md). O plano anterior, para Android, foi substituído.

- [x] Provador geométrico: funciona, **rejeitado** por não parecer natural. Evidência: `experiments/geometric/README.md`.
- [x] Rodar o FASHN VTON 1.5 com a foto e a jaqueta do teste anterior. Evidência: `experiments/fashn/README.md`.
- [x] Medir tempo e pico de memória de vídeo na RTX 4070 Laptop (8 GB): cerca de 40 s por imagem, 5,5 GB no PyTorch.
- [ ] Testar mais casos: camiseta, calça, vestido, peça vestida em modelo, pose difícil.
- [ ] Avaliar rosto, mãos, estampas, logotipos e cor em relação à peça original.
- [ ] Se a qualidade não bastar: comparar com o FLUX.2 Klein 4B comprimido.
- [ ] Ler as licenças de todos os componentes auxiliares.
- [ ] Rodar com a rede desligada depois de baixar os modelos.
- [ ] Veredito em `docs/fase-0-relatorio.md`.

Interface web mínima criada em `app/` antes do gate, para facilitar os testes que faltam. Guarda-roupa, conjuntos e wishlist só depois dele.
