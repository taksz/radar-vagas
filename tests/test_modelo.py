from modelo import Vaga


def _vaga(**extra):
    base = dict(
        id="gupy:1", fonte="gupy", titulo="Estágio em Dados", empresa="Acme",
        cidade="Brasília", uf="DF", modelo="remoto", nivel="estagio",
        areas=["dados", "python"], link="https://exemplo.com/1",
        publicada_em="2026-12-04",
    )
    base.update(extra)
    return Vaga(**base)


def test_vaga_ida_e_volta():
    v = _vaga(prazo="2026-12-20", vista_em="2026-12-04", encerrada_em=None, ausencias=2)
    d = v.para_dict()
    assert Vaga.de_dict(d) == v
    assert list(d) == [
        "id", "fonte", "titulo", "empresa", "cidade", "uf", "modelo", "nivel",
        "areas", "link", "publicada_em", "prazo", "vista_em", "encerrada_em",
        "ausencias",
    ]


def test_de_dict_tolera_chaves_opcionais_ausentes():
    d = _vaga().para_dict()
    for chave in ("prazo", "vista_em", "encerrada_em", "ausencias"):
        del d[chave]
    v = Vaga.de_dict(d)
    assert (v.prazo, v.vista_em, v.encerrada_em, v.ausencias) == (None, None, None, 0)
