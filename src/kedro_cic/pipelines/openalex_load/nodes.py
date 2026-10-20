"""Nodes for transforming OpenAlex raw resources into landing tables."""

import json

import pandas as pd
from pandas import json_normalize

_CORE_EXTRACTED_META_COLS = [
    "source_system",
    "entity_type",
    "extract_datetime",
    "extract_date",
    "institution_ror",
    "extract_filters",
    "extract_filter_label",
    "endpoint",
    "api_path",
]
_LEGACY_EXTRACTED_META_COLS = ["_filter_param", "_filter_value", "_extract_datetime"]
_EXTRACTED_META_COLS = [*_CORE_EXTRACTED_META_COLS, *_LEGACY_EXTRACTED_META_COLS]


def openalex_load_stage_entity(
    yearly_dev: pd.DataFrame,
) -> pd.DataFrame:
    """Mantiene una muestra dev en memoria para reutilizarla aguas abajo."""
    return yearly_dev.copy()

def _select_with_metadata(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    df = _add_openalex_extracted_metadata(df)
    return df.loc[:, [*columns, *_EXTRACTED_META_COLS]].copy()


def _stringify_object_columns(
    df: pd.DataFrame,
    exclude_columns: list[str] | None = None,
) -> pd.DataFrame:
    exclude_columns = set(exclude_columns or [])
    for column in df.columns:
        if column in exclude_columns:
            continue
        if pd.api.types.is_object_dtype(df[column]):
            df[column] = df[column].where(df[column].notna(), pd.NA).astype("string")
    return df


def _deserialize_json_value(value):
    if not isinstance(value, str):
        return value
    stripped = value.strip()
    if not stripped or stripped[0] not in "[{":
        return value
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        return value


def _deserialize_nested_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for column in df.columns:
        if pd.api.types.is_object_dtype(df[column]) or pd.api.types.is_string_dtype(
            df[column]
        ):
            df[column] = df[column].map(_deserialize_json_value)
    return df


def _serialize_nested_value(value):
    if value is None or value is pd.NA:
        return value
    if hasattr(value, "tolist") and not isinstance(value, (str, bytes)):
        value = value.tolist()
    if isinstance(value, (dict, list, tuple, set)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return value


def _serialize_nested_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for column in df.columns:
        if pd.api.types.is_object_dtype(df[column]):
            df[column] = df[column].map(_serialize_nested_value)
    return df


def _add_openalex_extracted_metadata(df: pd.DataFrame) -> pd.DataFrame:
    df = _deserialize_nested_columns(df)
    for col in _EXTRACTED_META_COLS:
        if col not in df.columns:
            df[col] = pd.NA
    df["extract_datetime"] = pd.to_datetime(df["extract_datetime"], errors="coerce")
    df["_extract_datetime"] = pd.to_datetime(df["_extract_datetime"], errors="coerce")
    if "extract_date" in df.columns:
        df["extract_date"] = pd.to_datetime(df["extract_date"], errors="coerce").dt.date
    return df


def _add_openalex_loaded_metadata(df: pd.DataFrame, load_datetime=None) -> pd.DataFrame:
    df = _serialize_nested_columns(df)
    if load_datetime is None:
        load_datetime = pd.Timestamp.now(tz="UTC").floor("s").tz_localize(None)
    load_datetime = pd.to_datetime(load_datetime)
    df["_load_datetime"] = load_datetime
    return df

def openalex_load_work(df_work_raw, load_datetime=None):
    """Limpia y transforma los datos de OpenAlex para su almacenamiento en una base de datos relacional."""
    df_work_raw = _add_openalex_extracted_metadata(df_work_raw)

    expected_columns = [
        'id',
        # 'doi', # doi existe en ids
        'title',
        'display_name',
        'publication_year',
        'publication_date',
        'ids',
        'language',
        'primary_location',
        'type',
        'type_crossref',
        # 'indexed_in',
        'open_access',
        # 'authorships',
        # 'institution_assertions',
        'countries_distinct_count',
        'institutions_distinct_count',
        # 'corresponding_author_ids',
        # 'corresponding_institution_ids',
        'apc_list',
        'apc_paid',
        'fwci',
        'has_fulltext',
        'fulltext_origin',
        'cited_by_count',
        'citation_normalized_percentile',
        'cited_by_percentile_year',
        'biblio',
        'is_retracted',
        'is_paratext',
        'primary_topic',
        # 'topics',
        # 'keywords',
        # 'concepts',
        # 'mesh',
        'locations_count',
        # 'locations',
        'best_oa_location',
        # 'sustainable_development_goals',
        # 'grants',
        # 'datasets',
        # 'versions',
        'referenced_works_count',
        # 'referenced_works',
        # 'related_works',
        # 'abstract_inverted_index',
        # 'abstract_inverted_index_v3',
        'cited_by_api_url',
        # 'counts_by_year',
        'updated_date',
        'created_date',
        *_CORE_EXTRACTED_META_COLS,
        '_filter_param',
        '_filter_value',
        '_extract_datetime',
    ]

    df_work = df_work_raw.reindex(columns=expected_columns).reset_index(drop=True).copy()

    # Agregar columnas faltantes con NaN
    for col in expected_columns:
        if col not in df_work.columns:
            df_work[col] = pd.NA

    # ids
    df_ids = pd.json_normalize(df_work['ids']).reset_index(drop=True)
    df_work = pd.concat([df_work, df_ids], axis=1)
    df_work.drop(columns=['ids'], inplace=True)

    # primary_location
    df_primary_location = pd.json_normalize(df_work['primary_location']).reset_index(drop=True)
    df_primary_location.rename(columns=lambda col: f'primary_location.{col}', inplace=True)
    df_primary_location.drop(columns=[
        'primary_location.source',
        'primary_location.source.issn',
        'primary_location.source.host_organization_lineage',
        'primary_location.source.host_organization_lineage_names'
        ],
        inplace=True,
        errors='ignore')

    df_work = pd.concat([df_work, df_primary_location], axis=1)
    df_work.drop(columns=['primary_location'], inplace=True)

    # openacess
    df_openaccess_expanded = pd.json_normalize(df_work['open_access'])
    df_work = pd.concat([df_work, df_openaccess_expanded], axis=1)
    df_work.drop(columns=['open_access'], inplace=True)

    # apc_list
    df_apc_list = pd.json_normalize(df_work['apc_list'])
    df_apc_list.rename(columns=lambda col: f'apc_list.{col}', inplace=True)
    df_work = pd.concat([df_work, df_apc_list], axis=1)
    df_work.drop(columns=['apc_list'], inplace=True)

    # apc_paid
    df_apc_paid = pd.json_normalize(df_work['apc_paid'])
    df_apc_paid.rename(columns=lambda col: f'apc_paid.{col}', inplace=True)
    df_work = pd.concat([df_work, df_apc_paid], axis=1)
    df_work.drop(columns=['apc_paid'], inplace=True)

    # citation_normalized_percentile
    df_citation_normalized_percentile = pd.json_normalize(df_work['citation_normalized_percentile'])
    df_citation_normalized_percentile.rename(columns=lambda col: f'citation_normalized_percentile.{col}', inplace=True)
    df_work = pd.concat([df_work, df_citation_normalized_percentile], axis=1)
    df_work.drop(columns=['citation_normalized_percentile'], inplace=True)

    # cited_by_percentile_year
    df_cited_by_percentile_year = pd.json_normalize(df_work['cited_by_percentile_year'])
    df_cited_by_percentile_year.rename(columns=lambda col: f'cited_by_percentile_year.{col}', inplace=True)
    df_work = pd.concat([df_work, df_cited_by_percentile_year], axis=1)
    df_work.drop(columns=['cited_by_percentile_year'], inplace=True)

    # biblio
    df_biblio = pd.json_normalize(df_work['biblio'])
    df_biblio.rename(columns=lambda col: f'biblio.{col}', inplace=True)
    df_work = pd.concat([df_work, df_biblio], axis=1)
    df_work.drop(columns=['biblio'], inplace=True)

    # primary_topic
    df_primary_topic = pd.json_normalize(df_work['primary_topic'])
    df_primary_topic.rename(columns=lambda col: f'primary_topic.{col}', inplace=True)
    df_work = pd.concat([df_work, df_primary_topic], axis=1)
    df_work.drop(columns=['primary_topic'], inplace=True)

    # best_oa_location
    df_best_oa_location = pd.json_normalize(df_work['best_oa_location'])
    df_best_oa_location.rename(columns=lambda col: f'best_oa_location.{col}', inplace=True)
    df_best_oa_location.drop(columns=[
        'best_oa_location.source.host_organization_lineage',
        'best_oa_location.source.host_organization_lineage_names',
        'best_oa_location.source.issn',
    ], inplace=True, errors='ignore')

    df_work = pd.concat([df_work, df_best_oa_location], axis=1)
    df_work.drop(columns=['best_oa_location'], inplace=True)

    df_work = _add_openalex_loaded_metadata(df_work, load_datetime=load_datetime)

    # Convertir tipos de datos automáticamente
    df_work = df_work.convert_dtypes()

    return df_work

def openalex_load_work_authorships(df_work_raw):

    df_work_raw = _add_openalex_extracted_metadata(df_work_raw)

    # Seleccionar las columnas necesarias y convertir los tipos de datos
    df_work2authorships = df_work_raw[['id', 'authorships', '_filter_param', '_filter_value', '_extract_datetime']].convert_dtypes()
    df_work2authorships.rename(columns={"id": "work_id"}, inplace=True)

    # Expandir la lista de authorships
    df_work2authorships_exploded = df_work2authorships.explode('authorships', ignore_index=True)

    # Normalizar la información de authorships
    df_authorships_norm = pd.json_normalize(df_work2authorships_exploded['authorships'])
    df_authorships_norm.rename(
        columns={
            "author.id": "author_id",
            "author.display_name": "author_display_name",
            "author.orcid": "author_orcid",
        },
        inplace=True,
    )

    # Combinar work_id con la información normalizada de authorships
    df_work2authorships = df_work2authorships_exploded[
        ['work_id', '_filter_param', '_filter_value', '_extract_datetime']
    ].join(df_authorships_norm)

    # Asegurar presencia de columnas aunque no vengan en todos los payloads
    for col in ["author_id", "author_display_name", "author_orcid", "author_position", "institutions"]:
        if col not in df_work2authorships.columns:
            df_work2authorships[col] = pd.NA

    # Extraer la relación work-author
    df_work2author = df_work2authorships[
        [
            'work_id',
            'author_id',
            'author_display_name',
            'author_orcid',
            'author_position',
            '_filter_param',
            '_filter_value',
            '_extract_datetime',
        ]
    ]

    # Expandir la lista de instituciones asociadas a cada autor
    df_work2institution_exploded = df_work2authorships.explode('institutions', ignore_index=True)

    # Normalizar la información de instituciones
    df_institution_norm = pd.json_normalize(df_work2institution_exploded['institutions'])
    df_institution_norm.drop(columns=['lineage'], errors='ignore', inplace=True)

    # Combinar author_id con la información normalizada de instituciones
    df_author2institution = df_work2institution_exploded[
        ['author_id', '_filter_param', '_filter_value', '_extract_datetime']
    ].join(df_institution_norm)

    # Combinar work_id con la información normalizada de instituciones
    df_work2institution = df_work2institution_exploded[
        ['work_id', '_filter_param', '_filter_value', '_extract_datetime']
    ].join(df_institution_norm)

    df_work2author = _add_openalex_loaded_metadata(df_work2author)
    df_work2institution = _add_openalex_loaded_metadata(df_work2institution)
    df_author2institution = _add_openalex_loaded_metadata(df_author2institution)

    return df_work2author, df_work2institution, df_author2institution


def openalex_load_work_concept(df_work_raw, load_datetime=None):
    df_work_raw = _add_openalex_extracted_metadata(df_work_raw)

    df_work = _select_with_metadata(df_work_raw, ['id', 'concepts'])
    df_work = df_work.convert_dtypes()

    df_work2concepts_exploded = df_work.explode('concepts').reset_index(drop=True)
    df_work2concepts_norm = pd.json_normalize(df_work2concepts_exploded['concepts'])
    df_work2concepts_norm.rename(columns={'id':'concept_id'}, inplace=True)

    df_work2concepts = pd.concat(
        (df_work2concepts_exploded.loc[:, ['id', *_EXTRACTED_META_COLS]], df_work2concepts_norm),
        axis=1,
    )

    df_work2concepts = _add_openalex_loaded_metadata(df_work2concepts, load_datetime=load_datetime)

    return df_work2concepts


def openalex_load_work_corresponding_author_ids(df_work_raw, load_datetime=None):
    df_work_raw = _add_openalex_extracted_metadata(df_work_raw)

    df_work = _select_with_metadata(df_work_raw, ['id', 'corresponding_author_ids'])
    df_work = df_work.convert_dtypes()

    df_work2corresponding_author_ids = df_work.explode('corresponding_author_ids')

    df_work2corresponding_author_ids = _add_openalex_loaded_metadata(
        df_work2corresponding_author_ids,
        load_datetime=load_datetime,
    )

    return df_work2corresponding_author_ids


def openalex_load_work_location(df_work_raw, load_datetime=None):

    df_work_raw = _add_openalex_extracted_metadata(df_work_raw)

    df_work_location = df_work_raw.explode('locations').reset_index(drop=True)

    df_locations = json_normalize(df_work_location['locations'])
    df_locations.rename(columns={'id': 'location_id'}, inplace=True)

    df_work_location = pd.concat(
        [df_work_location.loc[:, ['id', *_EXTRACTED_META_COLS]], df_locations],
        axis=1,
    )

    df_work_location.columns = df_work_location.columns.str.replace('.', '_')

    df_work_location = df_work_location[[
        'id',
        'source_id', 'source_display_name', 'source_is_core', 'source_type',
        'source_host_organization', 'source_host_organization_name',
        'is_accepted', 'is_oa', 'is_published', 'landing_page_url',
        'license', 'license_id', 'pdf_url', 'version',
        # 'source_host_organization_lineage', 'source_host_organization_lineage_names', 'source_issn',
        'source_is_in_doaj', 'source_is_oa', 'source_issn_l',
        *_EXTRACTED_META_COLS,
    ]]

    df_work_location = _add_openalex_loaded_metadata(df_work_location, load_datetime=load_datetime)

    return df_work_location


def openalex_load_work_referenced_works(df_work_raw, load_datetime=None):
    df_work_raw = _add_openalex_extracted_metadata(df_work_raw)

    df_work = _select_with_metadata(df_work_raw, ['id', 'referenced_works'])
    df_work = df_work.convert_dtypes()
    df_work2referenced_works_exploded =  df_work.explode('referenced_works')
    df_work2referenced_works = df_work2referenced_works_exploded.reset_index(drop=True)

    df_work2referenced_works = _add_openalex_loaded_metadata(
        df_work2referenced_works,
        load_datetime=load_datetime,
    )

    return df_work2referenced_works


def openalex_load_work_topics(df_work_raw, load_datetime=None):
    df_work_raw = _add_openalex_extracted_metadata(df_work_raw)

    df_work = _select_with_metadata(df_work_raw, ['id', 'topics'])
    df_work = df_work.convert_dtypes()

    # Proceso topics
    df_work2topics_exploded = df_work.explode('topics')
    df_work2topics_norm = pd.json_normalize(df_work2topics_exploded['topics'])
    df_work2topics_exploded = df_work2topics_exploded.reset_index(drop=True)
    df_work2topics_norm.rename(columns={'id':'topic_id'}, inplace=True)

    # Creación de df con work y sus topics
    df_work2topics = pd.concat(
        (df_work2topics_exploded.loc[:, ['id', *_EXTRACTED_META_COLS]], df_work2topics_norm),
        axis=1,
    )

    df_work2topics = _add_openalex_loaded_metadata(df_work2topics, load_datetime=load_datetime)

    return df_work2topics

def openalex_load_author(df: pd.DataFrame)-> pd.DataFrame:

    df_author = df.drop(
        columns=[
            'display_name_alternatives',
            'summary_stats',
            'ids',
            'affiliations',
            'last_known_institutions',
            'topics',
            'topic_share',
            'x_concepts',
            'counts_by_year',
            'works_api_url'
        ]
    )

    if 'parsed_longest_name' in df_author.columns:
        df_parsed_longest_name = json_normalize(df_author['parsed_longest_name']).reset_index(drop=True)
        df_parsed_longest_name.rename(
            columns=lambda col: f'parsed_longest_name.{col}',
            inplace=True,
        )
        df_author = pd.concat(
            [df_author.drop(columns=['parsed_longest_name']).reset_index(drop=True), df_parsed_longest_name],
            axis=1,
        )

    df_author = _add_openalex_extracted_metadata(df_author)
    df_author = df_author.convert_dtypes()
    df_author = _add_openalex_loaded_metadata(df_author)

    return df_author


def openalex_load_author_institution_year(df: pd.DataFrame)-> pd.DataFrame:

    # Selecciono columna con id de author y afiliación
    df_author = _select_with_metadata(df, ['id', 'affiliations'])
    df_author = df_author.convert_dtypes()

    # Proceso columna 'affiliations'
    df_author = df_author.explode('affiliations').reset_index(drop=True)
    affiliation_expanded = pd.json_normalize(df_author["affiliations"])
    affiliation_expanded = affiliation_expanded.loc[:,['institution.id','years']]

    df_author2affiliation = pd.concat([df_author, affiliation_expanded], axis=1)
    df_author2affiliation.drop(columns=["affiliations"], inplace=True)
    df_author2affiliation = df_author2affiliation.explode('years')

    df_author2affiliation.rename(columns={'institution.id':'institution_id'}, inplace=True)
    df_author2affiliation = df_author2affiliation.convert_dtypes()

    df_author2affiliation = _add_openalex_loaded_metadata(df_author2affiliation)

    return df_author2affiliation


def openalex_load_author_topic(df: pd.DataFrame)-> pd.DataFrame:

    df_author = _select_with_metadata(df, ['id', 'topics'])
    df_author = df_author.convert_dtypes()

    # proceso 'topics'
    df_author2topic_exploded = df_author.explode('topics').reset_index(drop=True)

    df_author2topic_norm = pd.json_normalize(df_author2topic_exploded['topics'])
    df_author2topic_norm = df_author2topic_norm.loc[:,['count','id','domain.id','field.id','subfield.id']]
    df_author2topic_norm = df_author2topic_norm.rename(columns={'id':'id_topic'})

    df_author2topic = pd.concat([df_author2topic_exploded, df_author2topic_norm], axis=1)
    df_author2topic = df_author2topic.drop(columns=['topics'])

    df_author2topic.rename(columns={'domain.id':'domain_id'}, inplace=True)
    df_author2topic.rename(columns={'field.id':'field_id'}, inplace=True)
    df_author2topic.rename(columns={'subfield.id':'subfield_id'}, inplace=True)

    df_author2topic = _add_openalex_loaded_metadata(df_author2topic)

    return df_author2topic

def openalex_load_institution(df_institution_raw):

    df_institution_raw = _add_openalex_extracted_metadata(df_institution_raw)

    expected_columns = [
        'id',
        'ror',
        'display_name',
        'country_code',
        'type',
        'type_id',
        'lineage',
        'homepage_url',
        'image_url',
        'image_thumbnail_url',
        'display_name_acronyms',
        'display_name_alternatives',
        'repositories',
        'works_count',
        'cited_by_count',
        'summary_stats',
        'ids',
        'geo',
        'international',
        'associated_institutions',
        'counts_by_year',
        'roles',
        'topics',
        'topic_share',
        'is_super_system',
        'works_api_url',
        'updated_date',
        'created_date',
        *_CORE_EXTRACTED_META_COLS,
        '_filter_param',
        '_filter_value',
        '_extract_datetime',
    ]
    df_institution = df_institution_raw.reindex(columns=expected_columns).reset_index(drop=True).copy()

    df_institution = _add_openalex_loaded_metadata(df_institution)

    df_institution = _stringify_object_columns(
        df_institution,
        exclude_columns=[
            "extract_datetime",
            "_extract_datetime",
            "extract_date",
            "_load_datetime",
        ],
    )
    df_institution = df_institution.convert_dtypes()

    return df_institution


def openalex_load_source(
    df_source_raw: pd.DataFrame,
    load_datetime=None,
) -> pd.DataFrame:
    """Prepara fuentes de OpenAlex conservando su payload y procedencia."""
    df_source = _add_openalex_extracted_metadata(df_source_raw)
    df_source = _add_openalex_loaded_metadata(
        df_source,
        load_datetime=load_datetime,
    )
    df_source = _stringify_object_columns(
        df_source,
        exclude_columns=[
            "extract_datetime",
            "_extract_datetime",
            "extract_date",
            "_load_datetime",
        ],
    )
    return df_source.convert_dtypes()
