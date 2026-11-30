"""Pembuatan tanpa Claude API: permintaan ditulis ke file, jawabannya ditulis oleh Claude di aplikasi Claude Code.

`FileClient` menggantikan `ClaudeClient`. Setiap kali generator butuh teks dari Claude, permintaannya (system, prompt,
dan schema JSON) disimpan di `<antrean>/permintaan/<kunci>.json`. Jawaban ditulis ke `<antrean>/jawaban/<kunci>.json`
berisi objek JSON yang sesuai schema. Jalankan generator lagi: jawaban dibaca, divalidasi dengan aturan yang sama
seperti hasil API, lalu disimpan ke cache batch. Jawaban yang gagal validasi menghasilkan permintaan baru berisi
daftar perbaikan.
"""

import hashlib
import json
from pathlib import Path

from .common import GenerationError


class PendingAnswer(GenerationError):
    """Permintaan sudah ditulis dan menunggu jawaban."""


class FileClient:
    accepts_label = True

    def __init__(self, root):
        self.root = Path(root)

    @staticmethod
    def key(system, prompt):
        return hashlib.sha256((system + "\n\n" + prompt).encode("utf-8")).hexdigest()[:20]

    def answer_path(self, key):
        return self.root / "jawaban" / f"{key}.json"

    def request_path(self, key):
        return self.root / "permintaan" / f"{key}.json"

    def generate_json(self, system, prompt, schema, label="", **_):
        key = self.key(system, prompt)
        answer = self.answer_path(key)
        if answer.exists():
            try:
                return json.loads(answer.read_text(encoding="utf-8"))
            except ValueError as e:
                raise GenerationError(f"{label}: jawaban {answer.name} bukan JSON yang valid ({e})") from e
        request = self.request_path(key)
        request.parent.mkdir(parents=True, exist_ok=True)
        request.write_text(json.dumps({"kunci": key, "label": label, "jawaban_ke": str(answer), "system": system,
                                       "prompt": prompt, "schema": schema}, ensure_ascii=False, indent=1),
                           encoding="utf-8")
        raise PendingAnswer(f"{label}: menunggu jawaban di {answer}")
