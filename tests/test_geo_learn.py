"""Tests de geo_learn: clasificación de trayectorias + next-actions."""
import json

import geo_learn as gl


def test_status_val():
    assert gl._status_val("CITADO (fuente)") == 2
    assert gl._status_val("mencionado (texto)") == 1
    assert gl._status_val("ausente") == 0


def _hist(tmp_path):
    # 2 snapshots: A gana cita, B la pierde, C sigue ausente (hueco)
    snaps = {"snapshots": [
        {"date": "2026-07-20", "tasa_citacion": 0.33, "engines": ["gemini"], "queries": 3,
         "top_competidores": [{"dominio": "rival.com", "apariciones": 2}],
         "detalle": [
             {"query": "A", "status": "ausente", "competidores": ["rival.com"]},
             {"query": "B", "status": "CITADO (fuente)", "competidores": []},
             {"query": "C", "status": "ausente", "competidores": ["rival.com"]},
         ]},
        {"date": "2026-07-27", "tasa_citacion": 0.33, "engines": ["gemini"], "queries": 3,
         "top_competidores": [{"dominio": "rival.com", "apariciones": 2}],
         "detalle": [
             {"query": "A", "status": "CITADO (fuente)", "competidores": []},
             {"query": "B", "status": "ausente", "competidores": ["rival.com"]},
             {"query": "C", "status": "ausente", "competidores": ["rival.com"]},
         ]},
    ]}
    h = tmp_path / "hist.json"
    h.write_text(json.dumps(snaps), encoding="utf-8")
    return h


def test_classification_and_actions(tmp_path, monkeypatch):
    monkeypatch.setattr(gl, "HIST", _hist(tmp_path))
    monkeypatch.setattr(gl, "LEARN", tmp_path / "learn.md")
    monkeypatch.setattr(gl, "ACTIONS", tmp_path / "actions.json")
    rc = gl.main()
    assert rc == 0
    act = json.loads((tmp_path / "actions.json").read_text(encoding="utf-8"))
    tipos = {o["query"]: o["tipo"] for o in act["objetivos"]}
    assert tipos.get("C") == "hueco persistente"   # ausente en ambas
    assert tipos.get("B") == "cita perdida"         # perdió la cita
    assert "rival.com" in act["competidores_a_estudiar"]
    # el learnings se acumuló
    assert (tmp_path / "learn.md").exists()


def test_learnings_accumulates(tmp_path, monkeypatch):
    monkeypatch.setattr(gl, "HIST", _hist(tmp_path))
    monkeypatch.setattr(gl, "LEARN", tmp_path / "l.md")
    monkeypatch.setattr(gl, "ACTIONS", tmp_path / "a.json")
    gl.main()
    n1 = (tmp_path / "l.md").read_text(encoding="utf-8").count("corrida de aprendizaje")
    gl.main()
    n2 = (tmp_path / "l.md").read_text(encoding="utf-8").count("corrida de aprendizaje")
    assert n2 == n1 + 1   # cada corrida agrega una observación (se acumula)


def _correr(tmp_path, monkeypatch, snaps):
    h = tmp_path / "h.json"
    h.write_text(json.dumps({"snapshots": snaps}), encoding="utf-8")
    monkeypatch.setattr(gl, "HIST", h)
    monkeypatch.setattr(gl, "LEARN", tmp_path / "l.md")
    monkeypatch.setattr(gl, "ACTIONS", tmp_path / "a.json")
    return gl.main()


def _corrida(fecha, tasa, status, motor):
    return {"date": fecha, "tasa_citacion": tasa, "engines": ["gemini"], "queries": 1,
            "detalle": [{"query": "A", "status": status, "por_motor": {"gemini": motor}}]}


CITADA = "CITADO (fuente)"


def test_corrida_vieja_sin_medir_no_mueve_la_tendencia(tmp_path, monkeypatch):
    # asi quedo guardada una caida total antes de existir "sin dato"
    assert _correr(tmp_path, monkeypatch, [
        _corrida("2026-01-01", 1.0, CITADA, CITADA),
        _corrida("2026-01-08", 0.0, "ausente", "error: 429"),
        _corrida("2026-01-15", 1.0, CITADA, CITADA)]) == 0
    act = json.loads((tmp_path / "a.json").read_text(encoding="utf-8"))
    assert act["tendencia"] == 0


def test_pregunta_sin_dato_no_es_cita_perdida(tmp_path, monkeypatch):
    ult = _corrida("2026-01-08", 1.0, "sin dato", "error: 429")
    ult["detalle"].append({"query": "B", "status": CITADA, "por_motor": {"gemini": CITADA}})
    assert _correr(tmp_path, monkeypatch, [_corrida("2026-01-01", 1.0, CITADA, CITADA), ult]) == 0
    act = json.loads((tmp_path / "a.json").read_text(encoding="utf-8"))
    assert act["objetivos"] == []


def test_ultima_corrida_sin_medir_no_escribe_aprendizaje(tmp_path, monkeypatch):
    assert _correr(tmp_path, monkeypatch, [
        _corrida("2026-01-01", 1.0, CITADA, CITADA),
        _corrida("2026-01-08", 0.0, "sin dato", "error: 429")]) == 1
    assert not (tmp_path / "l.md").exists() and not (tmp_path / "a.json").exists()


def test_formato_viejo_con_error_no_sale_como_ausente(tmp_path, monkeypatch):
    # antes de existir "sin dato", una pregunta sin respuesta se guardaba como "ausente"
    ult = _corrida("2026-01-08", 0.5, "ausente", "error: 429")
    ult["detalle"].append({"query": "B", "status": "ausente", "por_motor": {"gemini": "ausente"}})
    assert _correr(tmp_path, monkeypatch, [ult]) == 0
    act = json.loads((tmp_path / "a.json").read_text(encoding="utf-8"))
    assert [o["query"] for o in act["objetivos"]] == ["B"]
