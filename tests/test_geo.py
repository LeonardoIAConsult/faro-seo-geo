"""Tests de GEO multi-motor: normalización de dominio, gating por key, evaluación."""
import _geo_engines as ge
import geo_citation as gc


def test_domain_of_url():
    assert ge.domain_of("https://www.example.com/blog/x") == "example.com"
    assert ge.domain_of("http://Ejemplo.COM/a") == "ejemplo.com"


def test_domain_of_title_like_domain():
    assert ge.domain_of("example.com") == "example.com"
    assert ge.domain_of("Sitio Sin Dominio") == ""


def test_engines_gated_without_keys(monkeypatch):
    # sin ninguna key, los tres motores devuelven None (se saltan)
    for k in ("GOOGLE_GENERATIVE_AI_API_KEY", "OPENAI_API_KEY", "PERPLEXITY_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    assert ge.gemini("q") is None
    assert ge.openai("q") is None
    assert ge.perplexity("q") is None


def test_engines_registry_has_three():
    assert set(ge.ENGINES) == {"gemini", "openai", "perplexity"}


def test_evaluate_cited_by_source():
    # acme-test.com = brand.domain de la config de test (conftest) -> CITADO como fuente
    status, comps = gc.evaluate("respuesta", ["acme-test.com", "competidor.com"])
    assert status.startswith("CITADO")
    assert "competidor.com" in comps


def test_evaluate_mentioned_only():
    # "acme corp" está en brand.names de la config de test (conftest) -> mencionado, no citado
    status, _ = gc.evaluate("según Acme Corp, la IA...", ["otro.com"])
    assert "mencionado" in status


def test_evaluate_absent():
    status, comps = gc.evaluate("respuesta genérica", ["a.com", "b.com"])
    assert status == "ausente"
    assert set(comps) == {"a.com", "b.com"}


def test_best_picks_highest():
    assert gc.best(["ausente", "CITADO (fuente)", "mencionado (texto)"]).startswith("CITADO")
    assert gc.best(["ausente", "mencionado (texto)"]) == "mencionado (texto)"
    assert gc.best([]) == "ausente"


def _correr_main(monkeypatch, tmp_path, engines):
    monkeypatch.setattr(gc, "ENGINES", engines)
    monkeypatch.setattr(gc, "QUERIES", ["q1", "q2"])
    monkeypatch.setattr(gc, "HIST", tmp_path / "hist.json")
    monkeypatch.setattr(gc, "TMP", tmp_path)
    monkeypatch.setattr(gc.time, "sleep", lambda s: None)
    monkeypatch.setattr(gc.sys, "argv", ["geo_citation.py", "--no-gsc"])
    return gc.main()


def _motor_ok(q, model=None):
    return {"answer": "respuesta", "sources": ["a.com"]}


def test_motor_caido_se_avisa_sin_filtrar_la_key(monkeypatch, tmp_path, capsys):
    import requests

    def caido(q):
        r = requests.Response()
        r.status_code = 404
        raise requests.HTTPError("x?key=SECRETA", response=r)

    assert _correr_main(monkeypatch, tmp_path, {"gemini": _motor_ok, "openai": caido}) == 0
    out = capsys.readouterr().out
    assert "AVISO: el motor openai fallo en 2 de 2 preguntas (HTTPError HTTP 404)" in out
    assert "SECRETA" not in out


def test_motor_sin_key_no_da_aviso(monkeypatch, tmp_path, capsys):
    motores = {"gemini": _motor_ok, "openai": lambda q: None}
    assert _correr_main(monkeypatch, tmp_path, motores) == 0
    assert "AVISO" not in capsys.readouterr().out


def _snap(tmp_path):
    import json
    return json.loads((tmp_path / "geo_citation.json").read_text(encoding="utf-8"))


def test_pregunta_sin_ningun_motor_no_cuenta_como_ausente(monkeypatch, tmp_path, capsys):
    def a_medias(q, model=None):
        if q == "q2":
            raise RuntimeError("caido")
        return {"answer": "r", "sources": ["acme-test.com"]}

    _correr_main(monkeypatch, tmp_path, {"gemini": a_medias})
    s = _snap(tmp_path)
    assert [r["status"] for r in s["detalle"]] == ["CITADO (fuente)", "sin dato"]
    assert (s["queries"], s["medidas"], s["tasa_citacion"]) == (2, 1, 1.0)
    assert "Sin dato: 1 de 2" in capsys.readouterr().out


def test_todos_los_motores_caidos_no_pide_la_key(monkeypatch, tmp_path, capsys):
    def caido(q, model=None):
        raise TimeoutError("red") if q == "q1" else ValueError("json")

    assert _correr_main(monkeypatch, tmp_path, {"gemini": caido}) == 1
    out = capsys.readouterr().out
    assert "aunque hay key configurada" in out and "Pon GOOGLE" not in out
    assert "fallo en 2 de 2 preguntas (TimeoutError x1, ValueError x1)" in out


def test_historial_guarda_el_modelo_de_cada_motor(monkeypatch, tmp_path):
    monkeypatch.delenv("GEO_GEMINI_MODEL", raising=False)
    monkeypatch.setenv("GEO_OPENAI_MODEL", "modelo-x")
    _correr_main(monkeypatch, tmp_path, {"gemini": _motor_ok, "openai": lambda q: _motor_ok(q)})
    s = _snap(tmp_path)
    assert s["modelos"] == {"gemini": ge.modelo_gemini(), "openai": "modelo-x"}


def test_openai_modelo_por_defecto_y_por_entorno(monkeypatch):
    import requests
    usados = []

    class R:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": "r", "annotations": [
                {"url_citation": {"url": "https://www.acme-test.com/a"}}]}}]}

    def post(url, **kw):
        usados.append((url, kw["json"]["model"]))
        return R()

    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    monkeypatch.delenv("GEO_OPENAI_MODEL", raising=False)
    assert ge.openai("q")["sources"] == ["acme-test.com"]
    monkeypatch.setenv("GEO_OPENAI_MODEL", "otro")
    ge.openai("q")
    assert [m for _, m in usados] == ["gpt-5-search-api", "otro"]
    assert all(u.endswith("/v1/chat/completions") for u, _ in usados)


def test_informe_geo_distingue_sin_dato():
    import report_build as rb
    base = {"engines": ["gemini"], "queries": 3, "citado": 1, "mencionado": 0, "tasa_citacion": 0.5,
            "top_competidores": [], "detalle": []}
    txt = "\n".join(rb.geo_lines({**base, "medidas": 2}))
    assert "1/2" in txt and "Sin dato en 1 preguntas" in txt
    assert "Sin dato" not in "\n".join(rb.geo_lines(base))            # snapshot viejo, sin "medidas"
    assert "Tasa: **sin dato**" in "\n".join(rb.geo_lines({**base, "citado": 0, "medidas": 0}))
