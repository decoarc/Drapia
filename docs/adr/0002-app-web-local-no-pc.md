# ADR 0002: Aplicação web local no PC em vez de app Android

- Status: aceito (o motor é provisório até o teste de qualidade)
- Data: 2026-12-24
- Substitui: ADR 0001 no que trata de Android

## Contexto

- O provador geométrico (`experiments/geometric/`) funcionou, mas o resultado não parece natural e foi rejeitado.
- O resultado desejado exige um modelo generativo. O Mobile-VTON, feito para celular, leva cerca de 80 s em um Xiaomi 17 Pro Max com Snapdragon 8 Gen 5 (arXiv 2603.00947) e proíbe uso comercial. O aparelho de referência seria um Galaxy Note 10, de 2019.
- O PC de desenvolvimento tem uma RTX 4070 Laptop de 8 GB.

## Decisão

- Aplicação web que roda no PC do usuário, como o ComfyUI: servidor local em Python e interface no navegador.
- O servidor escuta só em `127.0.0.1` por padrão. Abrir para a rede local (usar pelo celular) é uma opção futura e exige proteção de acesso.
- Continuam valendo: processamento local, sem API paga, fotos fora da nuvem, motor substituível.
- Primeiro motor a testar: FASHN VTON 1.5 (código e pesos Apache 2.0, cerca de 2 GB).
- `android/` fica parado, sem ser apagado.

## Consequências e pendências

- O usuário precisa de um PC com placa de vídeo. O mínimo só será definido depois de medir.
- O `fashn-human-parser`, usado pelo FASHN, herda a licença do SegFormer da NVIDIA. Ler os termos e, se preciso, substituí-lo antes de qualquer uso comercial.
- Importação por URL: a Zara recusou acesso por script (403). Prever colar, arrastar ou enviar a imagem. Atualização: a página abre no Chrome do usuário, então o link passa pela [extensão](../../extension/README.md).
