"""Motor de provador: FASHN VTON 1.5 guiado por colagem. Só peças de cima."""
import gc
import os
import random
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from compose import UserError, covered_arms, cut_garment, has, invented, on_white, paste, restore

HOME = Path(os.environ.get("DRAPIA_HOME") or Path(os.environ["LOCALAPPDATA"]) / "drapia")
STEPS = {"preview": 12, "final": 30}
MAX_INVENTED = .095  # limiar medido com uma única jaqueta; ver experiments/fashn/README.md
HEIGHT = 864


class Cancelled(Exception):
    pass


class FashnEngine:
    name = "fashn-vton-1.5+colagem"

    def __init__(self):
        self.pipe = None
        self._tick = lambda: None

    def load(self):
        if self.pipe:
            return
        import onnxruntime as ort
        import torch
        from fashn_vton import TryOnPipeline
        from fashn_vton.tryon_mmdit import TryOnModel
        from fashn_vton.utils import load_checkpoint

        class Pipeline(TryOnPipeline):
            def _setup_tryon_model(self):
                """O original monta o modelo na RAM (3,9 GB) antes dos pesos; aqui eles vão direto para a placa."""
                with torch.device("meta"):
                    model = TryOnModel()
                path = os.path.join(self.weights_dir, "model.safetensors")
                model.load_state_dict(load_checkpoint(path, device=str(self.device)), assign=True)
                self.tryon_model = model.to(self.device, dtype=self.inference_dtype).eval()

        weights = HOME / "fashn" / "weights"
        pipe = Pipeline(weights_dir=str(weights))
        self.cutter = ort.InferenceSession(str(weights / "u2netp.onnx"), providers=["CPUExecutionProvider"])
        step = pipe.tryon_model.forward_for_cfg

        def counted(*a, **k):  # chamado uma vez por passo: progresso e cancelamento
            self._tick()
            return step(*a, **k)

        pipe.tryon_model.forward_for_cfg = counted
        self.pipe = pipe

    def unload(self):
        """Devolve a memória da placa e do PC. A próxima prova carrega tudo de novo."""
        if not self.pipe:
            return
        import torch

        self.pipe = self.cutter = None
        self._tick = lambda: None  # o último tick segura as imagens da prova
        gc.collect()
        torch.cuda.empty_cache()

    def _parse(self, img):
        return np.asarray(self.pipe.hp_model.predict(img)).astype(np.uint8)

    def run(self, person, garment, quality, seed, progress, cancelled):
        """Devolve (imagem, metadados). `progress(texto, 0..1)`; `cancelled()` é consultado a cada passo."""
        progress("Carregando os modelos", 0)
        self.load()
        progress("Preparando as fotos", .02)
        scale = HEIGHT / person.shape[0]
        person = cv2.resize(person, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
        if max(garment.shape[:2]) > 1400:
            f = 1400 / max(garment.shape[:2])
            garment = cv2.resize(garment, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        if has(self._parse(garment), "face").mean() > .002:
            raise UserError("A foto da peça tem uma pessoa. Por enquanto, use uma foto da peça sozinha, em fundo liso.")
        labels = self._parse(person)
        mask = cut_garment(garment, self.cutter)
        garment = on_white(garment, mask)
        start = paste(person, labels, garment, mask)

        steps = STEPS[quality]
        # a prévia tenta de novo quando surge tecido que não é da peça; a final repete a escolha da pessoa
        attempts = 3 if quality == "preview" and seed is None else 1
        best = None
        for n in range(attempts):
            s = seed if seed is not None else random.randrange(1, 2**31)
            done = 0

            def tick():
                nonlocal done
                if cancelled():
                    raise Cancelled
                label = "Gerando" if n == 0 else f"Apareceu algo que não é da peça. Tentativa {n + 1} de {attempts}"
                progress(label, .05 + .9 * done / steps)
                done += 1

            self._tick = tick
            raw = np.array(self.pipe(person_image=Image.fromarray(start), garment_image=Image.fromarray(garment),
                                     category="tops", garment_photo_type="flat-lay", num_timesteps=steps,
                                     seed=s).images[0])
            size = raw.shape[1::-1]
            raw_labels = self._parse(raw)
            small = cv2.resize(labels, size, interpolation=cv2.INTER_NEAREST)
            odd = float(invented(raw, raw_labels, garment, mask))
            sleeves = covered_arms(small, raw_labels, mask)
            if sleeves > .5:  # manga inventada numa peça de manga curta
                odd = max(odd, sleeves)
            if best is None or odd < best[1]["invented"]:
                final = restore(cv2.resize(person, size, interpolation=cv2.INTER_AREA),
                                small, raw, raw_labels)
                best = final, {"seed": s, "steps": steps, "invented": round(odd, 4), "engine": self.name}
            if odd <= MAX_INVENTED:
                break
        best[1]["warning"] = best[1]["invented"] > MAX_INVENTED
        return best
