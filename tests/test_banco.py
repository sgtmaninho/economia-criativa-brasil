"""Testes de integridade do BDNEC v2. Execute: pytest -q"""
import sqlite3
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def con():
    subprocess.run([sys.executable, str(RAIZ / "etl/build_db.py")], check=True)
    c = sqlite3.connect(RAIZ / "db/obec.db")
    yield c
    c.close()


def n(con, sql):
    return con.execute(sql).fetchone()[0]


def test_territorios(con):
    assert n(con, "SELECT COUNT(*) FROM dim_uf") == 27
    assert n(con, "SELECT COUNT(*) FROM dim_municipio") >= 5570


def test_integridade_referencial(con):
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []


def test_brasil_sem_sigilo_e_completo(con):
    anos = n(con, "SELECT COUNT(*) FROM dim_ano")
    assert n(con, "SELECT COUNT(*) FROM fato_criativa_brasil") == 36 * anos
    assert n(con, "SELECT SUM(sigilo) FROM fato_criativa_brasil") == 0


def test_criativa_menor_que_total(con):
    assert n(con, """SELECT COUNT(*) FROM (SELECT ano, SUM(pessoal_ocupado) po FROM fato_criativa_brasil GROUP BY ano) c
                     JOIN fato_economia_brasil e USING(ano) WHERE c.po >= e.pessoal_ocupado""") == 0


def test_participacao_plausivel(con):
    # economia criativa formal entre 1% e 6% do pessoal ocupado
    df = pd.read_sql("""SELECT c.ano, SUM(c.pessoal_ocupado) * 100.0 / e.pessoal_ocupado p
                        FROM fato_criativa_brasil c JOIN fato_economia_brasil e USING(ano) GROUP BY c.ano""", con)
    assert df.p.between(1, 6).all()


def test_assalariados_nao_excedem_ocupados(con):
    assert n(con, "SELECT COUNT(*) FROM fato_criativa_uf WHERE pessoal_assalariado > pessoal_ocupado") == 0


def test_taxonomia():
    t = pd.read_csv(RAIZ / "data/raw/taxonomia_cnae_setores_criativos.csv")
    assert t.cnae_classe.is_unique and len(t) == 36
    assert t.cnae_classe.str.match(r"^\d{2}\.\d{2}-\d$").all()


def test_dicionario_cobre_esquema(con):
    dic = pd.read_csv(RAIZ / "docs/dicionario_dados.csv")
    tabelas = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    for tab in tabelas:
        cols = {r[1] for r in con.execute(f"PRAGMA table_info({tab})")}
        assert cols == set(dic[dic.tabela == tab].campo), tab
