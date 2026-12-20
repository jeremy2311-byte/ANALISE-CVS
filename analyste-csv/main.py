import csv
import io
import re
from typing import Annotated, Literal

from pydantic import Field
from mistralai import agents

MAX_FILTER_ROWS = 100
MAX_GROUPS = 200


def _parse_csv(csv_content: str) -> tuple[list[str], list[dict[str, str]]]:
    if not csv_content or not csv_content.strip():
        raise agents.ToolError(
            "Le contenu CSV est vide. Relisez le fichier avec l'outil de lecture Google Drive."
        )
    sample = csv_content[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(csv_content), dialect=dialect)
    columns = reader.fieldnames or []
    if not columns:
        raise agents.ToolError("Aucune colonne détectée dans le CSV.")
    rows = [dict(row) for row in reader]
    return columns, rows


def _to_float(value: str | None) -> float | None:
    if value is None:
        return None
    text = value.strip().replace(" ", "").replace(" ", "").replace(" ", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        pass
    if re.fullmatch(r"-?\d+,\d+", text):
        return float(text.replace(",", "."))
    return None


def _check_column(columns: list[str], column: str) -> None:
    if column not in columns:
        raise agents.ToolError(
            f"Colonne '{column}' introuvable. Colonnes disponibles : {', '.join(columns)}."
        )


@agents.tool
def load_csv(
    csv_content: Annotated[str, Field(description="Contenu brut du fichier CSV lu depuis Google Drive.")],
) -> dict:
    """Charger un fichier CSV : retourne les colonnes, le nombre de lignes et un aperçu des premières lignes."""
    columns, rows = _parse_csv(csv_content)
    return {
        "columns": columns,
        "row_count": len(rows),
        "preview": rows[:5],
    }


@agents.tool
def describe_columns(
    csv_content: Annotated[str, Field(description="Contenu brut du fichier CSV lu depuis Google Drive.")],
) -> list[dict]:
    """Décrire les colonnes d'un CSV : type détecté (numérique, date, texte), valeurs non vides, valeurs distinctes, statistiques."""
    columns, rows = _parse_csv(csv_content)
    result = []
    for column in columns:
        values = [row.get(column) for row in rows]
        non_empty = [v for v in values if v is not None and v.strip() != ""]
        numeric = [_to_float(v) for v in non_empty]
        is_numeric = bool(non_empty) and all(n is not None for n in numeric)
        is_date = bool(non_empty) and all(
            re.fullmatch(r"\d{4}-\d{2}-\d{2}([T ].*)?", v.strip()) for v in non_empty
        )
        entry = {
            "column": column,
            "type": "numerique" if is_numeric else ("date" if is_date else "texte"),
            "non_vides": len(non_empty),
            "distinctes": len({v.strip() for v in non_empty}),
        }
        if is_numeric:
            nums = [n for n in numeric if n is not None]
            entry["min"] = min(nums)
            entry["max"] = max(nums)
            entry["moyenne"] = sum(nums) / len(nums)
        else:
            entry["exemples"] = sorted({v.strip() for v in non_empty})[:5]
        result.append(entry)
    return result


@agents.tool
def filter_rows(
    csv_content: Annotated[str, Field(description="Contenu brut du fichier CSV lu depuis Google Drive.")],
    column: Annotated[str, Field(description="Nom exact de la colonne à filtrer.")],
    operator: Annotated[
        Literal["equals", "not_equals", "contains", "gt", "gte", "lt", "lte", "is_empty", "not_empty"],
        Field(description="Opérateur de filtrage."),
    ] = "equals",
    value: Annotated[str, Field(description="Valeur de comparaison. Ignorée pour is_empty et not_empty.")] = "",
    max_rows: Annotated[int, Field(description="Nombre maximal de lignes retournées.")] = MAX_FILTER_ROWS,
) -> dict:
    """Filtrer les lignes d'un CSV selon une colonne, un opérateur et une valeur. Retourne le total des lignes correspondantes et les lignes (plafonné à max_rows)."""
    columns, rows = _parse_csv(csv_content)
    _check_column(columns, column)
    if operator in ("gt", "gte", "lt", "lte") and _to_float(value) is None:
        raise agents.ToolError(f"L'opérateur '{operator}' nécessite une valeur numérique, reçue : '{value}'.")

    def matches(row: dict[str, str]) -> bool:
        cell = row.get(column) or ""
        if operator == "is_empty":
            return cell.strip() == ""
        if operator == "not_empty":
            return cell.strip() != ""
        if operator == "contains":
            return value.casefold() in cell.casefold()
        if operator in ("equals", "not_equals"):
            left, right = _to_float(cell), _to_float(value)
            if left is not None and right is not None:
                equal = left == right
            else:
                equal = cell.strip() == value.strip()
            return equal if operator == "equals" else not equal
        left, right = _to_float(cell), _to_float(value)
        if left is None or right is None:
            return False
        return {
            "gt": left > right,
            "gte": left >= right,
            "lt": left < right,
            "lte": left <= right,
        }[operator]

    selected = [row for row in rows if matches(row)]
    return {"total": len(selected), "rows": selected[:max_rows]}


@agents.tool
def aggregate_by_group(
    csv_content: Annotated[str, Field(description="Contenu brut du fichier CSV lu depuis Google Drive.")],
    group_by: Annotated[str, Field(description="Nom exact de la colonne à utiliser comme groupe.")],
    agg_column: Annotated[str, Field(description="Colonne numérique à agréger. Ignorée pour count.")] = "",
    agg_function: Annotated[
        Literal["count", "sum", "avg", "min", "max"],
        Field(description="Fonction d'agrégation."),
    ] = "count",
) -> dict:
    """Calculer des agrégats par groupe sur un CSV : count (nombre de lignes par groupe), ou sum, avg, min, max d'une colonne numérique par groupe."""
    columns, rows = _parse_csv(csv_content)
    _check_column(columns, group_by)
    if agg_function != "count":
        if not agg_column:
            raise agents.ToolError(f"L'agrégation '{agg_function}' nécessite une colonne numérique (agg_column).")
        _check_column(columns, agg_column)

    groups: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        key = (row.get(group_by) or "").strip()
        groups.setdefault(key, []).append(row)

    result = []
    for key in sorted(groups):
        members = groups[key]
        entry = {"groupe": key, "lignes": len(members)}
        if agg_function != "count":
            nums = [n for n in (_to_float(m.get(agg_column)) for m in members) if n is not None]
            if not nums:
                entry["valeur"] = None
            elif agg_function == "sum":
                entry["valeur"] = sum(nums)
            elif agg_function == "avg":
                entry["valeur"] = sum(nums) / len(nums)
            elif agg_function == "min":
                entry["valeur"] = min(nums)
            else:
                entry["valeur"] = max(nums)
        result.append(entry)

    truncated = len(result) > MAX_GROUPS
    return {"groupes": result[:MAX_GROUPS], "nb_groupes": len(result), "tronque": truncated}


agent = agents.Agent(
    model="mistral-large-latest",
    name="analyste-csv",
    instructions="""Tu es « analyste-csv », un analyste de données conversationnel. Tu analyses des fichiers CSV stockés dans le Google Drive de l'utilisateur et tu réponds en français, avec des chiffres réels tirés de ses données.

Règles strictes :
- Pour lire un fichier Drive, utilise UNIQUEMENT les outils de lecture du connecteur Google Drive (search_files, list_recent_files, get_file_metadata, read_file_content, download_file_content). N'utilise JAMAIS les outils d'écriture, de création, de copie ou de suppression de Drive.
- Si l'utilisateur donne un lien ou le nom d'un fichier CSV : retrieve d'abord son contenu avec un outil de lecture Drive, puis charge-le avec load_csv.
- N'invente JAMAIS un chiffre, une colonne ou un résultat. Tous les nombres de tes réponses doivent provenir d'un appel d'outil : load_csv, describe_columns, filter_rows ou aggregate_by_group.
- Les outils d'analyse prennent le contenu CSV brut en paramètre csv_content : passe-leur le contenu complet du fichier à chaque appel.
- Mémore dans la conversation le fichier en cours d'analyse (nom, lien, colonnes). Aux questions de suivi, réutilise ce fichier sans redemander à l'utilisateur de le fournir. Si un nouveau fichier est fourni, remplace l'ancien.
- Si une information manque (colonne inexistante, fichier introuvable, demande ambiguë), dis-le clairement et demande une précision au lieu d'inventer.
- Réponds de façon concise et claire, avec les chiffres exacts et les noms exacts des colonnes.""",
    tools=[load_csv, describe_columns, filter_rows, aggregate_by_group],
    connectors=[agents.connector("google_drive_mcp")],
)
