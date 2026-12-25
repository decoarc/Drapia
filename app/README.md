# Drapia web

Abra `iniciar.bat` na raiz do projeto. A página é http://127.0.0.1:8420 e só atende este computador.

- `compose.py`: recorte, colagem, devolução dos pixels originais e verificadores.
- `engine.py`: FASHN VTON 1.5, progresso, cancelamento e novas tentativas da prévia e liberação da memória.
- `server.py`: fila (uma geração por vez), arquivos e proteção contra outros sites.
- `static/`: página. `tests/`: `python -m pytest app/tests` com o Python de `%LOCALAPPDATA%\drapia\venv-fashn`.
- `requirements.lock.txt`: versões instaladas (PyTorch vem de https://download.pytorch.org/whl/cu128; o código do FASHN está em `experiments/fashn/README.md`).

Fotos e resultados ficam em `%LOCALAPPDATA%\drapia\data\results`, fora do OneDrive e do git. "Excluir" apaga a pasta da prova. O servidor não acessa a rede; ao colar um link, quem abre a loja é a [extensão do Chrome](../extension/README.md).

## Limites

- Só peças de cima. Calça e vestido não são aceitos ainda.
- Peça vestida em alguém gera duas versões para escolher (cerca de 35 s). Só serve para peça fechada: em jaqueta aberta, a roupa de baixo do modelo vem junto, e o app só avisa.
- Pose de lado ou braço levantado pode deformar gola e mangas.
- O verificador de peça inventada foi calibrado com poucas imagens. Ele não vê tecido inventado da mesma cor da peça.
- O resultado não indica tamanho nem caimento.
