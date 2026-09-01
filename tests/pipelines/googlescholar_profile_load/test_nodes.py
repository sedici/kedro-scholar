import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[3] / "src"))

from kedro_cic.pipelines.googlescholar_profile_load.nodes import (  # noqa: E402
    parse_googlescholar_profile,
)

PROFILE_HTML = """
<html>
  <body>
    <div id="gsc_prf_i">
      <div id="gsc_prf_in">Ada Ejemplo (ORCID:0000-0001-2345-6789)</div>
      <div class="gsc_prf_il">
        Investigadora, <a class="gsc_prf_ila" href="https://scholar.google.com/citations?view_op=view_org&amp;org=123">Universidad Ejemplo</a>
      </div>
      <div class="gsc_prf_il" id="gsc_prf_ivh">Correo verificado de ejemplo.edu</div>
      <div class="gsc_prf_il" id="gsc_prf_int">
        <a class="gsc_prf_inta">Ciencia abierta</a>
      </div>
    </div>
    <table id="gsc_rsb_st">
      <thead><tr><th></th><th>Total</th><th>Desde 2021</th></tr></thead>
      <tbody>
        <tr><td>Citas</td><td class="gsc_rsb_std">1.234</td><td class="gsc_rsb_std">456</td></tr>
        <tr><td>Índice h</td><td class="gsc_rsb_std">20</td><td class="gsc_rsb_std">10</td></tr>
        <tr><td>Índice i10</td><td class="gsc_rsb_std">30</td><td class="gsc_rsb_std">15</td></tr>
      </tbody>
    </table>
    <div id="gsc_rsb_cit">
      <span class="gsc_g_t">2023</span>
      <span class="gsc_g_t">2024</span>
      <a class="gsc_g_a"><span class="gsc_g_al">8</span></a>
      <a class="gsc_g_a"><span class="gsc_g_al">13</span></a>
    </div>
    <div id="gsc_rsb_co">
      <div class="gsc_rsb_aa">
        <span class="gsc_rsb_a_desc">
          <a href="https://scholar.google.com/citations?user=coauthor1">Beto Ejemplo</a>
          <span class="gsc_rsb_a_ext">Universidad Ejemplo</span>
          <span class="gsc_rsb_a_ext">Correo verificado de ejemplo.edu</span>
        </span>
      </div>
    </div>
    <table>
      <tr class="gsc_a_tr">
        <td class="gsc_a_t">
          <a class="gsc_a_at" href="https://scholar.google.com/citations?user=abc123&amp;citation_for_view=abc123:publication1">Título de prueba</a>
          <div class="gs_gray">Ada Ejemplo; Beto Ejemplo</div>
          <div class="gs_gray">Revista de prueba 1 (2)</div>
        </td>
        <td class="gsc_a_c"><a href="https://scholar.google.com/scholar?cites=987654">Citado por 12</a></td>
        <td class="gsc_a_y"><span>2024</span></td>
      </tr>
    </table>
  </body>
</html>
"""

EXPECTED_TOTAL_CITATIONS = 1234
EXPECTED_RECENT_H_INDEX = 10
EXPECTED_PUBLICATION_YEAR = 2024
EXPECTED_PUBLICATION_CITATIONS = 12
EXPECTED_YEAR_CITATIONS = 13
EXPECTED_CITATION_YEARS = 2


def test_parse_googlescholar_profile_extracts_profile_and_publications():
    profile, publication, coauthor, citation_year = parse_googlescholar_profile(
        {"abc123_2026-09-01": PROFILE_HTML}
    )

    assert len(profile) == 1
    assert profile.loc[0, "source_file"] == "abc123_2026-09-01.html"
    assert profile.loc[0, "scholar_user_id"] == "abc123"
    assert profile.loc[0, "profile_name"] == "Ada Ejemplo (ORCID:0000-0001-2345-6789)"
    assert profile.loc[0, "orcid"] == "0000-0001-2345-6789"
    assert profile.loc[0, "organization_name"] == "Universidad Ejemplo"
    assert profile.loc[0, "cited_by_count_total"] == EXPECTED_TOTAL_CITATIONS
    assert profile.loc[0, "h_index_since"] == EXPECTED_RECENT_H_INDEX
    assert profile.loc[0, "observed_on"] == pd.Timestamp("2026-09-01")

    assert len(publication) == 1
    assert publication.loc[0, "scholar_user_id"] == "abc123"
    assert publication.loc[0, "scholar_publication_id"] == "publication1"
    assert publication.loc[0, "title"] == "Título de prueba"
    assert publication.loc[0, "authors"] == "Ada Ejemplo; Beto Ejemplo"
    assert publication.loc[0, "publication_details"] == "Revista de prueba 1 (2)"
    assert publication.loc[0, "publication_year"] == EXPECTED_PUBLICATION_YEAR
    assert publication.loc[0, "cited_by_count"] == EXPECTED_PUBLICATION_CITATIONS
    assert publication.loc[0, "scholargoogle_cluster_id"] == "987654"
    assert publication.loc[0, "observed_on"] == pd.Timestamp("2026-09-01")

    assert len(coauthor) == 1
    assert coauthor.loc[0, "scholar_user_id"] == "abc123"
    assert coauthor.loc[0, "coauthor_scholar_user_id"] == "coauthor1"
    assert coauthor.loc[0, "coauthor_name"] == "Beto Ejemplo"
    assert coauthor.loc[0, "coauthor_affiliation"] == "Universidad Ejemplo"

    assert len(citation_year) == EXPECTED_CITATION_YEARS
    assert citation_year.loc[1, "year"] == EXPECTED_PUBLICATION_YEAR
    assert citation_year.loc[1, "cited_by_count"] == EXPECTED_YEAR_CITATIONS
