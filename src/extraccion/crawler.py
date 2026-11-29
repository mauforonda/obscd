"""Crawler and downloader for OBSCD E-Dossier spreadsheets."""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from unpivotr import to_slug
from urllib3.util.retry import Retry

DEFAULT_START_URL = "https://obscd.mingobierno.gob.bo/node/350"
SPREADSHEET_EXTENSIONS = (".xlsx", ".xls", ".csv", ".ods")
USER_AGENT = "Mozilla/5.0"


@dataclass
class DossierFile:
    """Metadata for a spreadsheet discovered in the OBSCD E-Dossier."""

    apartado_node: str
    apartado_title: str
    subapartado_node: str
    subapartado_title: str
    link_text: str
    url: str
    filename: str
    local_path: str = ""

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def build_session() -> requests.Session:
    """Create a requests Session configured with retries and User-Agent."""
    session = requests.Session()
    retries = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "HEAD"],
    )
    adapter = HTTPAdapter(max_retries=retries)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": USER_AGENT})
    return session


def _extract_node_id(url: str) -> str:
    match = re.search(r"/node/(\d+)", url)
    return match.group(1) if match else url


def _clean_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_apartados(html: str, base_url: str) -> list[tuple[str, str]]:
    """Extract main apartado (url, title) pairs from the main E-Dossier HTML."""
    soup = BeautifulSoup(html, "html.parser")
    container = soup.select_one("div.view-dossier-apartados-principales") or soup
    seen: set[str] = set()
    results: list[tuple[str, str]] = []

    for anchor in container.select("a[href*='/node/']"):
        href = anchor.get("href", "").strip()
        if not href or not re.search(r"/node/\d+$", urlparse(href).path):
            continue
        full_url = urljoin(base_url, href)
        if full_url in seen:
            continue
        seen.add(full_url)

        num_el = anchor.select_one(".obscd-dossier-numero")
        title_el = anchor.select_one(".obscd-dossier-titulo")
        if num_el and title_el:
            title = f"{_clean_ws(num_el.get_text())} {_clean_ws(title_el.get_text())}"
        else:
            title = _clean_ws(anchor.get_text())
        results.append((full_url, title))

    return results


def parse_subapartados(html: str, base_url: str) -> list[tuple[str, str]]:
    """Extract subapartado (url, title) pairs from an apartado page."""
    soup = BeautifulSoup(html, "html.parser")
    container = soup.select_one("div.view-dossier-subapartados")
    if container is None:
        return []

    seen: set[str] = set()
    results: list[tuple[str, str]] = []
    for anchor in container.select("a[href*='/node/']"):
        href = anchor.get("href", "").strip()
        if not href or not re.search(r"/node/\d+$", urlparse(href).path):
            continue
        full_url = urljoin(base_url, href)
        if full_url in seen:
            continue
        seen.add(full_url)

        title_el = anchor.select_one("h3, .obscd-dossier-titulo, .field-content")
        title = _clean_ws(title_el.get_text() if title_el else anchor.get_text())
        results.append((full_url, title))

    return results


def parse_spreadsheet_links(html: str, base_url: str) -> list[tuple[str, str]]:
    """Extract spreadsheet (url, link_text) pairs from an apartado/subapartado page."""
    soup = BeautifulSoup(html, "html.parser")
    container = soup.select_one("div.view-dossier-archivos") or soup
    seen: set[str] = set()
    results: list[tuple[str, str]] = []

    for anchor in container.select("a[href]"):
        href = anchor.get("href", "").strip()
        if not href:
            continue
        path_lower = unquote(urlparse(href).path).lower()
        if not path_lower.endswith(SPREADSHEET_EXTENSIONS):
            continue
        full_url = urljoin(base_url, href)
        if full_url in seen:
            continue
        seen.add(full_url)
        link_text = _clean_ws(anchor.get_text()) or Path(unquote(urlparse(full_url).path)).name
        results.append((full_url, link_text))

    return results


def _extract_page_title(html: str, fallback: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    h2 = soup.select_one("article h2")
    if h2 and _clean_ws(h2.get_text()):
        return _clean_ws(h2.get_text())
    if soup.title and soup.title.string:
        return _clean_ws(soup.title.string.replace("| OBSCD", ""))
    return fallback


def _safe_filename(url: str, fallback_prefix: str = "archivo") -> str:
    raw_name = Path(unquote(urlparse(url).path)).name
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", raw_name).strip()
    return cleaned or f"{fallback_prefix}.xlsx"


def crawl_dossier(
    start_url: str = DEFAULT_START_URL,
    timeout: int = 25,
    max_workers: int = 6,
    catalog_dir: Path | None = None,
    session: requests.Session | None = None,
) -> list[DossierFile]:
    """Crawl OBSCD E-Dossier via BFS and discover all downloadable spreadsheets."""
    sess = session or build_session()

    def fetch(url: str) -> str:
        resp = sess.get(url, timeout=timeout)
        if resp.status_code == 403 and "view-dossier-apartados-principales" in resp.text:
            return resp.text
        resp.raise_for_status()
        return resp.text

    root_html = fetch(start_url)
    apartados = parse_apartados(root_html, start_url)

    visited_nodes: set[str] = {start_url}
    # Queue tuples: (url, apartado_node, apartado_title, subapartado_node, subapartado_title)
    queue: deque[tuple[str, str, str, str, str]] = deque()
    for ap_url, ap_title in apartados:
        if ap_url not in visited_nodes:
            visited_nodes.add(ap_url)
            queue.append((ap_url, _extract_node_id(ap_url), ap_title, "", ""))

    discovered: list[DossierFile] = []
    seen_file_urls: set[str] = set()

    while queue:
        batch = list(queue)
        queue.clear()

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            htmls = list(pool.map(lambda item: fetch(item[0]), batch))

        for (page_url, ap_node, ap_title, sub_node, sub_title), html in zip(
            batch, htmls, strict=True
        ):
            page_title = _extract_page_title(html, sub_title or ap_title)
            resolved_ap_title = ap_title or page_title
            resolved_sub_title = page_title if sub_node else ""

            for sub_url, s_title in parse_subapartados(html, page_url):
                if sub_url not in visited_nodes:
                    visited_nodes.add(sub_url)
                    queue.append(
                        (
                            sub_url,
                            ap_node,
                            resolved_ap_title,
                            _extract_node_id(sub_url),
                            s_title,
                        )
                    )

            for file_url, link_text in parse_spreadsheet_links(html, page_url):
                if file_url in seen_file_urls:
                    continue
                seen_file_urls.add(file_url)
                discovered.append(
                    DossierFile(
                        apartado_node=ap_node,
                        apartado_title=resolved_ap_title,
                        subapartado_node=sub_node,
                        subapartado_title=resolved_sub_title,
                        link_text=link_text,
                        url=file_url,
                        filename=_safe_filename(file_url),
                    )
                )

    if catalog_dir is not None:
        save_catalog(discovered, catalog_dir)

    return discovered


def save_catalog(entries: list[DossierFile], catalog_dir: Path) -> None:
    """Persist discovered spreadsheet catalog to JSON and CSV."""
    catalog_dir.mkdir(parents=True, exist_ok=True)
    rows = [entry.to_dict() for entry in entries]

    json_path = catalog_dir / "catalog.json"
    json_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    csv_path = catalog_dir / "catalog.csv"
    fieldnames = list(DossierFile.__dataclass_fields__.keys())
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def load_catalog(catalog_path: Path) -> list[DossierFile]:
    """Load catalog entries from catalog.json."""
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    return [DossierFile(**item) for item in data]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _assign_unique_target(entry: DossierFile, raw_dir: Path, used_paths: set[Path]) -> Path:
    apartado_slug = to_slug(entry.apartado_title).lower() or f"node_{entry.apartado_node}"
    target_dir = raw_dir / apartado_slug
    target = target_dir / entry.filename

    if target in used_paths:
        stem = target.stem
        suffix = target.suffix
        url_hash = hashlib.sha1(entry.url.encode("utf-8")).hexdigest()[:6]
        target = target_dir / f"{stem}_{url_hash}{suffix}"

    used_paths.add(target)
    return target


def download_catalog(
    entries: list[DossierFile],
    raw_dir: Path,
    force: bool = False,
    max_workers: int = 8,
    timeout: int = 30,
    session: requests.Session | None = None,
) -> list[dict[str, object]]:
    """Download all spreadsheets in the catalog into raw_dir/<apartado_slug>/."""
    sess = session or build_session()
    raw_dir.mkdir(parents=True, exist_ok=True)

    used_paths: set[Path] = set()
    targets = [_assign_unique_target(entry, raw_dir, used_paths) for entry in entries]

    def download_one(pair: tuple[DossierFile, Path]) -> dict[str, object]:
        entry, target = pair
        target.parent.mkdir(parents=True, exist_ok=True)
        entry.local_path = str(target)

        if target.exists() and target.stat().st_size > 0 and not force:
            return {
                "url": entry.url,
                "local_path": str(target),
                "status": "skipped",
                "bytes": target.stat().st_size,
                "sha256": _sha256_file(target),
                "error": None,
            }

        try:
            resp = sess.get(entry.url, timeout=timeout)
            resp.raise_for_status()
            tmp_path = target.with_suffix(target.suffix + ".part")
            tmp_path.write_bytes(resp.content)
            tmp_path.replace(target)
            return {
                "url": entry.url,
                "local_path": str(target),
                "status": "ok",
                "bytes": len(resp.content),
                "sha256": _sha256_file(target),
                "error": None,
            }
        except Exception as exc:
            return {
                "url": entry.url,
                "local_path": str(target),
                "status": "error",
                "bytes": 0,
                "sha256": None,
                "error": str(exc),
            }

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        results = list(pool.map(download_one, zip(entries, targets, strict=True)))

    return results
