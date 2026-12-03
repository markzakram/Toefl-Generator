"""Jalur tanpa API: permintaan ditulis ke file, dijawab di luar generator, lalu batch disusun dari jawaban itu."""

import json
import zipfile

import pytest

from tests.test_listening import FakeClient as ListeningFake
from tests.test_listening import FakeEngine
from tests.test_reading import FakeClient as ReadingFake
from toefl_gen.antrean import FileClient, PendingAnswer
from toefl_gen.cli import main


def _answer_all(queue, broken=()):
    """Jawab setiap permintaan yang belum terjawab, seperti yang dilakukan Claude di aplikasi."""
    count = 0
    for path in sorted((queue / "permintaan").glob("*.json")):
        req = json.loads(path.read_text(encoding="utf-8"))
        answer = queue / "jawaban" / f"{req['kunci']}.json"
        if answer.exists():
            continue
        fake = ReadingFake() if "teks" in req["label"] else ListeningFake()
        data = fake.generate_json(req["system"], req["prompt"], req["schema"])
        if req["label"] in broken:
            data = {"rusak": True}
        answer.parent.mkdir(parents=True, exist_ok=True)
        answer.write_text(json.dumps(data), encoding="utf-8")
        count += 1
    return count


def test_file_client_menulis_permintaan_lalu_membaca_jawaban(tmp_path):
    client = FileClient(tmp_path)
    with pytest.raises(PendingAnswer):
        client.generate_json("sys", "prompt", {"type": "object"}, label="Paket 1 teks 1")
    request = json.loads(next((tmp_path / "permintaan").glob("*.json")).read_text(encoding="utf-8"))
    assert request["label"] == "Paket 1 teks 1" and request["schema"] == {"type": "object"}
    client.answer_path(request["kunci"]).parent.mkdir(parents=True)
    client.answer_path(request["kunci"]).write_text('{"ok": 1}', encoding="utf-8")
    assert client.generate_json("sys", "prompt", {"type": "object"}) == {"ok": 1}


def test_antrean_per_paket_sampai_batch_lengkap(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("toefl_gen.cli.EdgeTTS", FakeEngine)
    queue, out = tmp_path / "antrean", tmp_path / "hasil"
    base = ["generate", "--seed", "11", "--paket", "2", "--sections", "listening,reading", "--no-register",
            "--antrean", str(queue), "--out", str(out)]
    # Paket 1 saja: beberapa putaran karena Part A berurutan dalam satu paket.
    rounds = 0
    while main(base + ["--nomor", "1"]) == 3:
        assert _answer_all(queue) > 0
        rounds += 1
        assert rounds < 10
    assert "Paket 1 selesai" in capsys.readouterr().out
    assert not list((out / "seed-11").glob("P1/*.docx"))  # belum ada dokumen sebelum semua paket selesai
    # Batch lengkap masih menunggu paket 2.
    assert main(base) == 3
    labels = {json.loads(p.read_text(encoding="utf-8"))["label"] for p in (queue / "permintaan").glob("*.json")}
    assert any(label.startswith("Paket 2 ") for label in labels)
    while main(base) == 3:
        _answer_all(queue)
    archive = json.loads((out / "seed-11" / "batch.json").read_text(encoding="utf-8"))
    assert archive["info"]["model"] == "Claude Code (tanpa API)" and archive["info"]["biaya_api_usd"] == 0
    assert [len(p) for p in archive["sections"]["listening"]] == [50, 50]
    assert [len(p) for p in archive["sections"]["reading"]] == [50, 50]
    assert (out / "seed-11" / "P2" / "audio" / "P2_L_C_039.mp3").exists() and (out / "seed-11" / "P2" / "audio" / "P2_L_C_042.mp3").exists()


def test_jawaban_yang_tidak_lolos_validasi_menjadi_permintaan_perbaikan(tmp_path, capsys):
    queue, out = tmp_path / "antrean", tmp_path / "hasil"
    args = ["generate", "--seed", "12", "--paket", "1", "--sections", "reading", "--no-register",
            "--antrean", str(queue), "--out", str(out), "--nomor", "1"]
    assert main(args) == 3
    first = {json.loads(p.read_text(encoding="utf-8"))["label"] for p in (queue / "permintaan").glob("*.json")}
    broken = sorted(first)[:1]
    _answer_all(queue, broken=broken)
    capsys.readouterr()
    assert main(args) == 3
    printed = capsys.readouterr().out
    assert broken[0] in printed
    fixes = [json.loads(p.read_text(encoding="utf-8")) for p in (queue / "permintaan").glob("*.json")]
    assert any(r["label"] == broken[0] and "belum memenuhi aturan" in r["prompt"] for r in fixes)
    _answer_all(queue)
    assert main(args) == 0


def test_gabung_structure_dari_bank(tmp_path, monkeypatch):
    monkeypatch.setattr("toefl_gen.cli.EdgeTTS", FakeEngine)
    out = tmp_path / "hasil"
    assert main(["generate", "--seed", "21", "--paket", "2", "--sections", "structure", "--no-register", "--out", str(out)]) == 0
    queue = tmp_path / "antrean"
    args = ["generate", "--seed", "13", "--paket", "2", "--sections", "reading", "--no-register",
            "--antrean", str(queue), "--out", str(out)]
    while main(args) == 3:
        _answer_all(queue)
    target = out / "seed-13"
    assert main(["gabung-structure", "--batch", str(target), "--dari", str(out / "seed-21")]) == 0
    archive = json.loads((target / "batch.json").read_text(encoding="utf-8"))
    bank = json.loads((out / "seed-21" / "batch.json").read_text(encoding="utf-8"))
    assert archive["info"]["sections"] == "structure,reading"
    assert archive["sections"]["structure"] == bank["sections"]["structure"]
    assert "P2 = seed-21 P2" in archive["info"]["structure_dari"]
    assert (target / "P2" / "P2_structure_siadu.docx").exists() and (target / "P2" / "P2_structure.xlsx").exists()


def test_pisah_audio_batch_lama(tmp_path, monkeypatch):
    from toefl_gen.blueprint import load_blueprint
    monkeypatch.setattr("toefl_gen.cli.EdgeTTS", FakeEngine)
    grouped = load_blueprint()
    grouped["sections"]["listening"]["audio_mode"] = "group"
    monkeypatch.setattr("toefl_gen.cli.load_blueprint", lambda: grouped)
    queue, out = tmp_path / "antrean", tmp_path / "hasil"
    args = ["generate", "--seed", "14", "--paket", "1", "--sections", "listening", "--no-register",
            "--antrean", str(queue), "--out", str(out)]
    while main(args) == 3:
        _answer_all(queue)
    batch = out / "seed-14"
    audio = batch / "P1" / "audio"
    before = json.loads((batch / "batch.json").read_text(encoding="utf-8"))["sections"]["listening"][0]
    assert (audio / "P1_L_B_031-034.mp3").exists() and len(list(audio.glob("*.mp3"))) == 35
    assert main(["pisah-audio", "--batch", str(batch)]) == 0
    after = json.loads((batch / "batch.json").read_text(encoding="utf-8"))["sections"]["listening"][0]
    assert len(list(audio.glob("*.mp3"))) == 50 and not (audio / "P1_L_B_031-034.mp3").exists()
    assert "P1_L_B_031-034.mp3" not in json.loads((audio / "manifest.json").read_text(encoding="utf-8"))
    assert [(a["stem"], a["options"], a["key"], a["pembahasan"]) for a in after] == \
           [(b["stem"], b["options"], b["key"], b["pembahasan"]) for b in before]
    assert after[31]["meta"]["audio_file"] == "P1_L_B_032.mp3" and after[31]["meta"]["audio_seconds"]
    with zipfile.ZipFile(batch / "P1_audio.zip") as archive:
        assert len(archive.namelist()) == 50
