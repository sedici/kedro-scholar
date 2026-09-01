import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd
from bs4 import BeautifulSoup

GOOGLE_SCHOLAR_URL = "https://scholar.google.com"


def _source_file(partition_id: str) -> str:
    filename = Path(partition_id).name
    return filename if Path(filename).suffix else f"{filename}.html"


def _parse_observed_on(source_file: str) -> pd.Timestamp | None:
    match = re.search(r"(\d{4}-\d{2}-\d{2})", source_file)
    return pd.Timestamp(match.group(1)) if match else None


def _parse_scholar_user_id(
    soup: BeautifulSoup,
    source_file: str | None = None,
) -> str | None:
    selectors = [
        '.gsc_a_at[href*="user="]',
        'a[href*="citation_for_view="][href*="user="]',
    ]
    for node in (node for selector in selectors for node in soup.select(selector)):
        users = parse_qs(urlparse(node.get("href", "")).query).get("user")
        if users:
            return users[0]

    filename_match = re.match(r"(.+)_\d{4}-\d{2}-\d{2}(?:[.]html)?$", source_file or "")
    if filename_match:
        return filename_match.group(1)

    return None


def _parse_integer(raw_text: str | None) -> int | None:
    if not raw_text:
        return None
    digits = re.sub(r"[^\d]", "", raw_text)
    return int(digits) if digits else None


def _parse_profile_metrics(soup: BeautifulSoup) -> dict[str, int | None]:
    rows = soup.select("#gsc_rsb_st tbody tr")
    values = [
        [
            _parse_integer(node.get_text(" ", strip=True))
            for node in row.select(".gsc_rsb_std")
        ]
        for row in rows
    ]

    def metric(row_index: int, column_index: int) -> int | None:
        try:
            return values[row_index][column_index]
        except IndexError:
            return None

    since_header = soup.select("#gsc_rsb_st thead .gsc_rsb_sth")
    since_year = (
        _parse_integer(since_header[-1].get_text(" ", strip=True))
        if len(since_header) > 1
        else None
    )

    return {
        "metrics_since_year": since_year,
        "cited_by_count_total": metric(0, 0),
        "cited_by_count_since": metric(0, 1),
        "h_index_total": metric(1, 0),
        "h_index_since": metric(1, 1),
        "i10_index_total": metric(2, 0),
        "i10_index_since": metric(2, 1),
    }


def _extract_googlescholar_profile(
    source_file: str,
    soup: BeautifulSoup,
    load_datetime: pd.Timestamp,
) -> dict:
    scholar_user_id = _parse_scholar_user_id(soup, source_file)
    profile_name_node = soup.select_one("#gsc_prf_in")
    profile_name = (
        profile_name_node.get_text(" ", strip=True) if profile_name_node else None
    )
    affiliation_nodes = [
        node
        for node in soup.select("#gsc_prf_i > .gsc_prf_il")
        if node.get("id") not in {"gsc_prf_ivh", "gsc_prf_int"}
    ]
    organization_node = soup.select_one("#gsc_prf_i .gsc_prf_ila")
    verified_email_node = soup.select_one("#gsc_prf_ivh")
    interest_nodes = soup.select("#gsc_prf_int .gsc_prf_inta")
    orcid_match = re.search(
        r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b",
        profile_name or "",
        flags=re.IGNORECASE,
    )

    row = {
        "source_file": source_file,
        "source_system": "googlescholar",
        "entity_type": "profile",
        "scholar_user_id": scholar_user_id,
        "profile_name": profile_name,
        "profile_url": (
            f"{GOOGLE_SCHOLAR_URL}/citations?user={scholar_user_id}"
            if scholar_user_id
            else None
        ),
        "orcid": orcid_match.group(0) if orcid_match else None,
        "affiliation": (
            affiliation_nodes[0].get_text(" ", strip=True)
            if affiliation_nodes
            else None
        ),
        "organization_name": (
            organization_node.get_text(" ", strip=True) if organization_node else None
        ),
        "organization_url": (
            organization_node.get("href") if organization_node else None
        ),
        "verified_email": (
            verified_email_node.get_text(" ", strip=True)
            if verified_email_node
            else None
        ),
        "interests": json.dumps(
            [node.get_text(" ", strip=True) for node in interest_nodes],
            ensure_ascii=False,
        ),
        "observed_on": _parse_observed_on(source_file),
        "_load_datetime": load_datetime,
    }
    row.update(_parse_profile_metrics(soup))
    return row


def _extract_googlescholar_profile_publications(
    source_file: str,
    soup: BeautifulSoup,
    load_datetime: pd.Timestamp,
) -> list[dict]:
    scholar_user_id = _parse_scholar_user_id(soup, source_file)
    observed_on = _parse_observed_on(source_file)
    rows = []

    for position, publication in enumerate(soup.select(".gsc_a_tr"), start=1):
        title_node = publication.select_one(".gsc_a_at")
        publication_url = title_node.get("href") if title_node else None
        publication_query = parse_qs(urlparse(publication_url or "").query)
        publication_reference = publication_query.get("citation_for_view", [None])[0]
        scholar_publication_id = (
            publication_reference.split(":", 1)[1]
            if publication_reference and ":" in publication_reference
            else publication_reference
        )
        detail_nodes = publication.select(".gsc_a_t .gs_gray")
        year_node = publication.select_one(".gsc_a_y")
        cited_by_node = publication.select_one(".gsc_a_c a")
        cited_by_url = cited_by_node.get("href") if cited_by_node else None
        cited_by_query = parse_qs(urlparse(cited_by_url or "").query)

        rows.append(
            {
                "source_file": source_file,
                "source_system": "googlescholar",
                "entity_type": "profile_publication",
                "scholar_user_id": scholar_user_id,
                "scholar_publication_id": scholar_publication_id,
                "position": position,
                "title": (title_node.get_text(" ", strip=True) if title_node else None),
                "authors": (
                    detail_nodes[0].get_text(" ", strip=True) if detail_nodes else None
                ),
                "publication_details": (
                    detail_nodes[1].get_text(" ", strip=True)
                    if len(detail_nodes) > 1
                    else None
                ),
                "publication_year": (
                    _parse_integer(year_node.get_text(" ", strip=True))
                    if year_node
                    else None
                ),
                "cited_by_count": (
                    _parse_integer(cited_by_node.get_text(" ", strip=True))
                    if cited_by_node
                    else None
                ),
                "scholargoogle_cluster_id": cited_by_query.get("cites", [None])[0],
                "publication_url": publication_url,
                "cluster_url": cited_by_url if "cites" in cited_by_query else None,
                "observed_on": observed_on,
                "_load_datetime": load_datetime,
            }
        )

    return rows


def _extract_googlescholar_profile_coauthors(
    source_file: str,
    soup: BeautifulSoup,
    load_datetime: pd.Timestamp,
) -> list[dict]:
    scholar_user_id = _parse_scholar_user_id(soup, source_file)
    observed_on = _parse_observed_on(source_file)
    rows = []

    for position, coauthor in enumerate(
        soup.select("#gsc_rsb_co .gsc_rsb_aa"), start=1
    ):
        profile_node = coauthor.select_one(".gsc_rsb_a_desc a[href]")
        profile_url = profile_node.get("href") if profile_node else None
        coauthor_user_ids = parse_qs(urlparse(profile_url or "").query).get("user")
        detail_nodes = coauthor.select(".gsc_rsb_a_ext")

        rows.append(
            {
                "source_file": source_file,
                "source_system": "googlescholar",
                "entity_type": "profile_coauthor",
                "scholar_user_id": scholar_user_id,
                "coauthor_scholar_user_id": (
                    coauthor_user_ids[0] if coauthor_user_ids else None
                ),
                "position": position,
                "coauthor_name": (
                    profile_node.get_text(" ", strip=True) if profile_node else None
                ),
                "coauthor_profile_url": profile_url,
                "coauthor_affiliation": (
                    detail_nodes[0].get_text(" ", strip=True) if detail_nodes else None
                ),
                "coauthor_verified_email": (
                    detail_nodes[1].get_text(" ", strip=True)
                    if len(detail_nodes) > 1
                    else None
                ),
                "observed_on": observed_on,
                "_load_datetime": load_datetime,
            }
        )

    return rows


def _extract_googlescholar_profile_citations_by_year(
    source_file: str,
    soup: BeautifulSoup,
    load_datetime: pd.Timestamp,
) -> list[dict]:
    scholar_user_id = _parse_scholar_user_id(soup, source_file)
    observed_on = _parse_observed_on(source_file)
    years = soup.select("#gsc_rsb_cit .gsc_g_t")
    citation_counts = soup.select("#gsc_rsb_cit .gsc_g_al")

    return [
        {
            "source_file": source_file,
            "source_system": "googlescholar",
            "entity_type": "profile_citation_year",
            "scholar_user_id": scholar_user_id,
            "year": _parse_integer(year.get_text(" ", strip=True)),
            "cited_by_count": _parse_integer(citation_count.get_text(" ", strip=True)),
            "observed_on": observed_on,
            "_load_datetime": load_datetime,
        }
        for year, citation_count in zip(years, citation_counts, strict=True)
    ]


def parse_googlescholar_profile(
    html_partitions: dict,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Parse manually downloaded Google Scholar profile pages."""
    load_datetime = pd.Timestamp.now().floor("s")
    profiles = []
    publications = []
    coauthors = []
    citations_by_year = []

    for partition_id, partition_value in sorted(html_partitions.items()):
        html_text = partition_value() if callable(partition_value) else partition_value
        source_file = _source_file(partition_id)
        soup = BeautifulSoup(html_text, "html.parser")
        profiles.append(
            _extract_googlescholar_profile(source_file, soup, load_datetime)
        )
        publications.extend(
            _extract_googlescholar_profile_publications(
                source_file,
                soup,
                load_datetime,
            )
        )
        coauthors.extend(
            _extract_googlescholar_profile_coauthors(
                source_file,
                soup,
                load_datetime,
            )
        )
        citations_by_year.extend(
            _extract_googlescholar_profile_citations_by_year(
                source_file,
                soup,
                load_datetime,
            )
        )

    return (
        pd.DataFrame(profiles).convert_dtypes(),
        pd.DataFrame(publications).convert_dtypes(),
        pd.DataFrame(coauthors).convert_dtypes(),
        pd.DataFrame(citations_by_year).convert_dtypes(),
    )


def prepare_googlescholar_landing(data: pd.DataFrame) -> pd.DataFrame:
    """Pass a parsed snapshot to its landing dataset."""
    return data.convert_dtypes()
