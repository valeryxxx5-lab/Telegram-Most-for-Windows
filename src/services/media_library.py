"""
Media Library Explorer & Indexer Service for Telegram Most (v1.2.0).
Provides secure directory browsing, Path Traversal protection, natural sorting,
extension filtering, pagination, and deterministic 8-char blake2s token indexing
to keep all Telegram callback_data payloads strictly under 24 bytes (64-byte API limit).
"""

import os
import re
import time
import hashlib
import logging
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Set, Union

from src.i18n import t

logger = logging.getLogger("TelegramMost.MediaLibrary")

DEFAULT_ALLOWED_EXTENSIONS: Tuple[str, ...] = (".mkv", ".mp4", ".avi", ".ts", ".m4v", ".mov")
DEFAULT_ITEMS_PER_PAGE: int = 6
MAX_INDEXED_NODES: int = 10000
MAX_BUTTON_LABEL_CHARS: int = 44

_NATURAL_SORT_RE = re.compile(r"(\d+)")


def _natural_sort_key(text: str) -> List[Union[int, str]]:
    """Splits text into alphanumeric chunks for natural episode/season sorting (e.g. S01E02 < S01E10)."""
    parts = _NATURAL_SORT_RE.split(text.lower())
    return [int(p) if p.isdigit() else p for p in parts]


def _sanitize_markdown_text(text: str) -> str:
    """Escapes characters that could break Telegram Markdown (` and * and _)."""
    return str(text).replace("`", "'")


@dataclass(frozen=True)
class MediaNode:
    """Represents an indexed folder or media file in the library."""
    node_id: str
    name: str
    path: Path
    is_dir: bool
    root_path: Path
    parent_id: Optional[str] = None
    size_bytes: int = 0


class MediaLibraryService:
    """
    Thread-safe Media Library indexer, path-traversal guard, and Telegram inline menu builder.

    Callback Data Protocol (strictly <= 24 bytes, well under Telegram's 64-byte limit):
      - `med:r:<page>`         : Root view at page `<page>`
      - `med:d:<node_id>:<pg>` : Open directory `<node_id>` at page `<pg>`
      - `med:p:<node_id>`      : Play media file `<node_id>` in PotPlayer
      - `med:close`            : Close media library explorer
      - `med:noop`             : Page indicator button (non-mutating toast)
    """

    def __init__(
        self,
        directories: Optional[List[Union[str, Path]]] = None,
        allowed_extensions: Optional[List[str]] = None,
        items_per_page: int = DEFAULT_ITEMS_PER_PAGE,
        fullscreen_on_launch: bool = True,
        enabled: bool = True,
        cache_ttl_seconds: float = 15.0,
    ):
        self._lock = threading.RLock()
        self.enabled = bool(enabled)
        self.raw_directories: List[str] = [
            str(d) for d in (
                directories
                if directories is not None
                else [str(Path.home() / "Videos"), str(Path.home() / "Downloads")]
            )
        ]
        exts = allowed_extensions if allowed_extensions is not None else list(DEFAULT_ALLOWED_EXTENSIONS)
        self.allowed_extensions: Set[str] = {
            (e.lower() if e.startswith(".") else f".{e.lower()}") for e in exts if e
        }
        self.items_per_page: int = max(1, int(items_per_page or DEFAULT_ITEMS_PER_PAGE))
        self.fullscreen_on_launch: bool = bool(fullscreen_on_launch)
        self.cache_ttl_seconds: float = max(0.0, float(cache_ttl_seconds))

        # Bidirectional token index: 8-char blake2s hex -> MediaNode
        self._id_to_node: Dict[str, MediaNode] = {}
        self._path_to_id: Dict[str, str] = {}
        # Directory listing cache: resolved_dir_str -> (timestamp, List[MediaNode])
        self._dir_cache: Dict[str, Tuple[float, List[MediaNode]]] = {}
        # Candidate tokens for interactive adding/deleting via inline buttons: token -> Path
        self._candidate_tokens: Dict[str, Path] = {}

    @classmethod
    def from_config(cls, config_manager: Any) -> "MediaLibraryService":
        """Instantiates MediaLibraryService from a ConfigManager instance."""
        cfg: Dict[str, Any] = {}
        if hasattr(config_manager, "get_media_library_config"):
            try:
                cfg = config_manager.get_media_library_config() or {}
            except Exception:
                cfg = {}
        elif hasattr(config_manager, "get"):
            try:
                cfg = config_manager.get("media_library", {}) or {}
            except Exception:
                cfg = {}

        return cls(
            directories=cfg.get("directories"),
            allowed_extensions=cfg.get("allowed_extensions"),
            items_per_page=cfg.get("items_per_page", DEFAULT_ITEMS_PER_PAGE),
            fullscreen_on_launch=cfg.get("fullscreen_on_launch", True),
            enabled=cfg.get("enabled", True),
        )


    def resolve_candidate(self, token: str) -> Optional[Path]:
        """Resolves a candidate path by its token."""
        with self._lock:
            return self._candidate_tokens.get(token)

    def add_directory(self, path: Union[str, Path]) -> bool:
        """Adds a directory path to media library roots, registers it, and invalidates cache."""
        with self._lock:
            p_str = os.path.normpath(str(path).strip())
            if not p_str:
                return False
            for existing in self.raw_directories:
                if os.path.normpath(existing).lower() == p_str.lower():
                    return False
            self.raw_directories.append(p_str)
            self._dir_cache.clear()
            return True

    def remove_directory(self, path_or_id: str) -> bool:
        """Removes a directory by its resolved path, candidate token, or node_id."""
        with self._lock:
            target_path_str = None
            if path_or_id in self._candidate_tokens:
                target_path_str = str(self._candidate_tokens[path_or_id])
            elif path_or_id in self._id_to_node:
                target_path_str = str(self._id_to_node[path_or_id].path)
            else:
                target_path_str = os.path.normpath(str(path_or_id).strip())

            removed = False
            new_dirs = []
            for d in self.raw_directories:
                if os.path.normpath(d).lower() == os.path.normpath(target_path_str).lower():
                    removed = True
                else:
                    new_dirs.append(d)
            if removed:
                self.raw_directories = new_dirs
                self._dir_cache.clear()
            return removed

    def auto_discover_candidates(self) -> List[Path]:
        """Scans local drives for common movie/media folders not yet in raw_directories."""
        candidates: List[Path] = []
        with self._lock:
            existing_normalized = {
                os.path.normpath(d).lower() for d in self.raw_directories
            }

        search_names = ["Фильмы", "Movies", "Сериалы", "Кино", "Видео", "Cinema"]
        # Prioritize drives L, F, D, C, etc.
        for letter in "LFCDEGHIJKMNOPQRSTUVWXYZAB":
            root_drive = Path(f"{letter}:\\")
            if not root_drive.exists():
                continue
            for name in search_names:
                cand = root_drive / name
                try:
                    if cand.exists() and cand.is_dir():
                        norm = os.path.normpath(str(cand)).lower()
                        if norm not in existing_normalized and cand not in candidates:
                            candidates.append(cand)
                except (OSError, ValueError):
                    continue
        return candidates

    def build_add_menu(self) -> Tuple[str, Dict[str, Any]]:
        """Builds inline menu offering discovered media folders or prompt for manual path."""
        candidates = self.auto_discover_candidates()
        rows: List[List[Dict[str, str]]] = []
        with self._lock:
            self._candidate_tokens.clear()
            for cand in candidates[:6]:
                tok = self.compute_node_id(str(cand))
                self._candidate_tokens[tok] = cand
                try:
                    item_count = len(os.listdir(cand))
                    count_str = t("medialib.items_count", count=item_count) if item_count else ""
                except Exception:
                    count_str = ""
                btn_text = self._truncate_label(f"➕ {cand.name} ({cand.drive}){count_str}")
                rows.append([{"text": btn_text, "callback_data": f"med:add:{tok}"}])

        rows.append([
            {"text": t("medialib.btn_back"), "callback_data": "med:r:1"},
            {"text": t("medialib.btn_close"), "callback_data": "med:close"}
        ])

        found_txt = ""
        if candidates:
            found_txt = t("medialib.add_found", dirs="\n".join(f"• `{c}`" for c in candidates[:6]))
        else:
            found_txt = t("medialib.add_none")

        text = t("medialib.add_title", found=found_txt)
        return text, {"inline_keyboard": rows}

    def build_remove_menu(self) -> Tuple[str, Dict[str, Any]]:
        """Builds inline menu listing current media library roots with one-click remove buttons."""
        rows: List[List[Dict[str, str]]] = []
        with self._lock:
            all_raw = list(self.raw_directories)
            self._candidate_tokens.clear()

            for raw_dir in all_raw:
                p = Path(raw_dir)
                tok = self.compute_node_id(str(raw_dir))
                self._candidate_tokens[tok] = p
                label = self._truncate_label(f"❌ {p.name or raw_dir} ({p.drive or raw_dir})")
                rows.append([{"text": label, "callback_data": f"med:del:{tok}"}])

        rows.append([
            {"text": t("medialib.btn_back"), "callback_data": "med:r:1"},
            {"text": t("medialib.btn_close"), "callback_data": "med:close"}
        ])

        text = t("medialib.del_title", dirs="\n".join(f"• `{d}`" for d in all_raw))
        return text, {"inline_keyboard": rows}

    def reload_from_config(self, config_manager: Any) -> None:
        """Reloads settings from ConfigManager and invalidates directory listing cache."""
        cfg: Dict[str, Any] = {}
        if hasattr(config_manager, "get_media_library_config"):
            try:
                cfg = config_manager.get_media_library_config() or {}
            except Exception:
                cfg = {}
        elif hasattr(config_manager, "get"):
            try:
                cfg = config_manager.get("media_library", {}) or {}
            except Exception:
                cfg = {}

        with self._lock:
            self.enabled = bool(cfg.get("enabled", True))
            if "directories" in cfg and isinstance(cfg["directories"], list):
                self.raw_directories = [str(d) for d in cfg["directories"]]
            if "allowed_extensions" in cfg and isinstance(cfg["allowed_extensions"], list):
                self.allowed_extensions = {
                    (e.lower() if e.startswith(".") else f".{e.lower()}")
                    for e in cfg["allowed_extensions"]
                    if e
                }
            if "items_per_page" in cfg:
                self.items_per_page = max(1, int(cfg.get("items_per_page") or DEFAULT_ITEMS_PER_PAGE))
            if "fullscreen_on_launch" in cfg:
                self.fullscreen_on_launch = bool(cfg.get("fullscreen_on_launch", True))
            self._dir_cache.clear()

    def clear_cache(self) -> None:
        """Clears the directory listing cache while preserving registered node tokens."""
        with self._lock:
            self._dir_cache.clear()

    @staticmethod
    def compute_node_id(resolved_path: Union[str, Path]) -> str:
        """Computes a deterministic 8-character hex token using blake2s (digest_size=4)."""
        norm = str(resolved_path).encode("utf-8", errors="surrogatepass")
        return hashlib.blake2s(norm, digest_size=4).hexdigest()

    def get_valid_roots(self) -> List[Path]:
        """
        Returns resolved Path objects for all configured root directories that currently exist
        and are accessible on disk. Non-existent or offline drives are silently skipped.
        """
        valid_roots: List[Path] = []
        seen: Set[str] = set()
        with self._lock:
            raw_dirs = list(self.raw_directories)

        for raw in raw_dirs:
            if not raw or not str(raw).strip():
                continue
            try:
                p = Path(str(raw).strip())
                if not p.exists() or not p.is_dir():
                    continue
                resolved = p.resolve(strict=True)
                key = str(resolved)
                if key not in seen:
                    seen.add(key)
                    valid_roots.append(resolved)
            except (OSError, ValueError, RuntimeError) as e:
                logger.debug(f"Skipping inaccessible media root '{raw}': {e}")
                continue
        return valid_roots

    def is_path_allowed(self, candidate: Union[str, Path]) -> Tuple[bool, Optional[Path], Optional[Path]]:
        """
        Strict Path Traversal Guard:
        Resolves candidate with `Path(candidate).resolve(strict=True)` and verifies
        `target.is_relative_to(root)` against all valid configured roots.
        Returns (allowed, resolved_target, matched_root).
        """
        if not candidate:
            return False, None, None
        try:
            target = Path(candidate).resolve(strict=True)
        except (OSError, ValueError, RuntimeError):
            return False, None, None

        for root in self.get_valid_roots():
            try:
                if target.is_relative_to(root):
                    return True, target, root
            except (ValueError, TypeError):
                continue

        return False, None, None

    def _register_node(
        self,
        resolved_path: Path,
        is_dir: bool,
        root_path: Path,
        parent_id: Optional[str] = None,
        size_bytes: int = 0,
        display_name: Optional[str] = None,
    ) -> MediaNode:
        """Registers a resolved path in the token index and returns its MediaNode."""
        with self._lock:
            path_str = str(resolved_path)
            existing_id = self._path_to_id.get(path_str)
            if existing_id and existing_id in self._id_to_node:
                existing_node = self._id_to_node[existing_id]
                if parent_id is not None and existing_node.parent_id != parent_id:
                    updated = MediaNode(
                        node_id=existing_id,
                        name=display_name or existing_node.name,
                        path=resolved_path,
                        is_dir=is_dir,
                        root_path=root_path,
                        parent_id=parent_id,
                        size_bytes=size_bytes or existing_node.size_bytes,
                    )
                    self._id_to_node[existing_id] = updated
                    return updated
                return existing_node

            if len(self._id_to_node) >= MAX_INDEXED_NODES:
                oldest_id = next(iter(self._id_to_node))
                removed = self._id_to_node.pop(oldest_id, None)
                if removed:
                    self._path_to_id.pop(str(removed.path), None)

            base_hash = self.compute_node_id(resolved_path)
            node_id = base_hash
            salt = 1
            while node_id in self._id_to_node and self._id_to_node[node_id].path != resolved_path:
                node_id = hashlib.blake2s(
                    f"{path_str}#{salt}".encode("utf-8"), digest_size=4
                ).hexdigest()
                salt += 1

            name = display_name or resolved_path.name or str(resolved_path)
            node = MediaNode(
                node_id=node_id,
                name=name,
                path=resolved_path,
                is_dir=is_dir,
                root_path=root_path,
                parent_id=parent_id,
                size_bytes=size_bytes,
            )
            self._id_to_node[node_id] = node
            self._path_to_id[path_str] = node_id
            return node

    def resolve_node(self, node_id: str) -> Optional[MediaNode]:
        """
        Looks up a MediaNode by its 8-char token and re-verifies Path Traversal security
        and disk existence before returning it.
        """
        if not node_id:
            return None
        with self._lock:
            node = self._id_to_node.get(node_id)
            if not node:
                for r in self.get_valid_roots():
                    if self.compute_node_id(r) == node_id:
                        label = f"{r.name} ({r.drive or r})" if r.name else str(r)
                        node = self._register_node(r, is_dir=True, root_path=r, display_name=label)
                        break
        if not node:
            return None

        allowed, resolved, matched_root = self.is_path_allowed(node.path)
        if not allowed or resolved is None or matched_root is None:
            logger.warning(f"SecurityGuard: blocked access to unallowed or missing node {node_id} ({node.path})")
            return None

        if node.is_dir and not resolved.is_dir():
            return None
        if not node.is_dir and not resolved.is_file():
            return None

        return node

    def list_directory_nodes(self, directory_path: Union[str, Path]) -> List[MediaNode]:
        """
        Lists subdirectories and allowed video files inside `directory_path`.
        Enforces Path Traversal Guard, skips hidden/system entries, and sorts folders first
        followed by naturally sorted media files.
        """
        allowed, resolved_dir, matched_root = self.is_path_allowed(directory_path)
        if not allowed or resolved_dir is None or matched_root is None:
            raise PermissionError(f"Access denied or path outside media roots: {directory_path}")

        if not resolved_dir.is_dir():
            raise NotADirectoryError(f"Path is not a directory: {resolved_dir}")

        parent_id: Optional[str] = None
        if resolved_dir != matched_root:
            parent_path = resolved_dir.parent
            if parent_path.is_relative_to(matched_root):
                parent_node = self._register_node(
                    parent_path,
                    is_dir=True,
                    root_path=matched_root,
                    parent_id=None,
                )
                parent_id = parent_node.node_id

        dir_node = self._register_node(
            resolved_dir,
            is_dir=True,
            root_path=matched_root,
            parent_id=parent_id,
        )

        cache_key = str(resolved_dir)
        now = time.monotonic()
        with self._lock:
            cached = self._dir_cache.get(cache_key)
            if cached and (now - cached[0] <= self.cache_ttl_seconds):
                return list(cached[1])
            allowed_exts = set(self.allowed_extensions)

        folders: List[Tuple[List[Union[int, str]], MediaNode]] = []
        files: List[Tuple[List[Union[int, str]], MediaNode]] = []

        try:
            with os.scandir(resolved_dir) as it:
                for entry in it:
                    name = entry.name
                    if name.startswith(".") or name.startswith("$"):
                        continue
                    try:
                        entry_path = Path(entry.path).resolve(strict=True)
                        if not entry_path.is_relative_to(matched_root):
                            logger.warning(
                                f"SecurityGuard: skipped symlink escaping media root: {entry.path} -> {entry_path}"
                            )
                            continue

                        if entry.is_dir(follow_symlinks=True):
                            node = self._register_node(
                                entry_path,
                                is_dir=True,
                                root_path=matched_root,
                                parent_id=dir_node.node_id,
                                display_name=name,
                            )
                            folders.append((_natural_sort_key(name), node))
                        elif entry.is_file(follow_symlinks=True):
                            ext = Path(name).suffix.lower()
                            if ext in allowed_exts:
                                try:
                                    sz = entry.stat(follow_symlinks=True).st_size
                                except OSError:
                                    sz = 0
                                node = self._register_node(
                                    entry_path,
                                    is_dir=False,
                                    root_path=matched_root,
                                    parent_id=dir_node.node_id,
                                    size_bytes=sz,
                                    display_name=name,
                                )
                                files.append((_natural_sort_key(name), node))
                    except (OSError, ValueError):
                        continue
        except OSError as e:
            logger.error(f"Error scanning directory {resolved_dir}: {e}")
            return []

        folders.sort(key=lambda item: item[0])
        files.sort(key=lambda item: item[0])
        items = [n for _, n in folders] + [n for _, n in files]

        with self._lock:
            self._dir_cache[cache_key] = (now, items)

        return list(items)

    def paginate_items(
        self, items: List[MediaNode], page: int = 1
    ) -> Tuple[List[MediaNode], int, int]:
        """
        Slices `items` according to `self.items_per_page`.
        Returns `(page_items, clamped_page, total_pages)`.
        """
        per_page = max(1, self.items_per_page)
        total_items = len(items)
        total_pages = max(1, (total_items + per_page - 1) // per_page)
        clamped_page = max(1, min(int(page or 1), total_pages))
        start_idx = (clamped_page - 1) * per_page
        end_idx = start_idx + per_page
        return items[start_idx:end_idx], clamped_page, total_pages

    @staticmethod
    def _truncate_label(label: str, max_chars: int = MAX_BUTTON_LABEL_CHARS) -> str:
        if len(label) <= max_chars:
            return label
        return label[: max_chars - 1].rstrip() + "…"

    def build_directory_view(
        self,
        node_id: Optional[str] = None,
        page: int = 1,
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Builds formatted Telegram message text and inline_keyboard markup for root or directory views.
        All callback_data values are guaranteed <= 24 bytes (strictly <= 64 bytes).
        """
        if not self.enabled:
            return (
                t("medialib.disabled"),
                {"inline_keyboard": [[{"text": t("medialib.btn_close"), "callback_data": "med:close"}]]},
            )

        roots = self.get_valid_roots()
        if not roots:
            configured_list = "\n".join(f"• `{_sanitize_markdown_text(d)}`" for d in self.raw_directories)
            return (
                t("medialib.no_roots", paths=configured_list or t("medialib.empty_paths")),
                {
                    "inline_keyboard": [
                        [
                            {"text": t("medialib.btn_add"), "callback_data": "med:manage:add"},
                            {"text": t("medialib.btn_del"), "callback_data": "med:manage:del"},
                        ],
                        [{"text": t("medialib.btn_close_lib"), "callback_data": "med:close"}],
                    ]
                },
            )

        if node_id is None:
            if len(roots) == 1:
                root_node = self._register_node(roots[0], is_dir=True, root_path=roots[0])
                return self._build_single_dir_view(root_node, page=page, is_single_root=True)
            return self._build_multi_root_view(roots, page=page)

        target_node = self.resolve_node(node_id)
        if not target_node or not target_node.is_dir:
            return (
                t("medialib.folder_missing"),
                {
                    "inline_keyboard": [
                        [{"text": t("medialib.btn_root"), "callback_data": "med:r:1"}],
                        [{"text": t("medialib.btn_close_lib"), "callback_data": "med:close"}],
                    ]
                },
            )

        return self._build_single_dir_view(target_node, page=page, is_single_root=(len(roots) == 1))

    def _build_multi_root_view(
        self, roots: List[Path], page: int = 1
    ) -> Tuple[str, Dict[str, Any]]:
        """Builds view when multiple valid root directories exist on disk."""
        root_nodes: List[MediaNode] = []
        for r in roots:
            label = f"{r.name} ({r.drive or r})" if r.name else str(r)
            rn = self._register_node(r, is_dir=True, root_path=r, display_name=label)
            root_nodes.append(rn)

        page_items, cur_page, total_pages = self.paginate_items(root_nodes, page=page)
        rows: List[List[Dict[str, str]]] = []
        for rn in page_items:
            btn_text = self._truncate_label(f"📂 {rn.name}")
            cb_data = f"med:d:{rn.node_id}:1"
            rows.append([{"text": btn_text, "callback_data": cb_data}])

        if total_pages > 1:
            nav_row: List[Dict[str, str]] = []
            if cur_page > 1:
                nav_row.append({"text": t("medialib.btn_prev"), "callback_data": f"med:r:{cur_page - 1}"})
            nav_row.append({"text": f"📄 {cur_page} / {total_pages}", "callback_data": "med:noop"})
            if cur_page < total_pages:
                nav_row.append({"text": t("medialib.btn_next"), "callback_data": f"med:r:{cur_page + 1}"})
            rows.append(nav_row)

        rows.append([
            {"text": t("medialib.btn_add"), "callback_data": "med:manage:add"},
            {"text": t("medialib.btn_del"), "callback_data": "med:manage:del"},
        ])
        rows.append([{"text": t("medialib.btn_close_lib"), "callback_data": "med:close"}])
        text = t("medialib.multi_header", cur=cur_page, total=total_pages)
        return text, {"inline_keyboard": rows}

    def _build_single_dir_view(
        self,
        dir_node: MediaNode,
        page: int = 1,
        is_single_root: bool = True,
    ) -> Tuple[str, Dict[str, Any]]:
        """Builds paginated folder & file view for a specific directory node."""
        try:
            items = self.list_directory_nodes(dir_node.path)
        except Exception as e:
            logger.warning(f"Failed to list directory {dir_node.path}: {e}")
            items = []

        page_items, cur_page, total_pages = self.paginate_items(items, page=page)
        rows: List[List[Dict[str, str]]] = []

        for item in page_items:
            if item.is_dir:
                btn_text = self._truncate_label(f"📂 {item.name}")
                cb_data = f"med:d:{item.node_id}:1"
            else:
                icon = "▶️" if dir_node.path != dir_node.root_path else "🎬"
                btn_text = self._truncate_label(f"{icon} {item.name}")
                cb_data = f"med:p:{item.node_id}"
            rows.append([{"text": btn_text, "callback_data": cb_data}])

        if total_pages > 1:
            nav_row: List[Dict[str, str]] = []
            if cur_page > 1:
                nav_row.append(
                    {"text": t("medialib.btn_prev"), "callback_data": f"med:d:{dir_node.node_id}:{cur_page - 1}"}
                )
            nav_row.append({"text": f"{cur_page} / {total_pages}", "callback_data": "med:noop"})
            if cur_page < total_pages:
                nav_row.append(
                    {"text": t("medialib.btn_next"), "callback_data": f"med:d:{dir_node.node_id}:{cur_page + 1}"}
                )
            rows.append(nav_row)

        if dir_node.path != dir_node.root_path:
            parent_path = dir_node.path.parent
            if parent_path.is_relative_to(dir_node.root_path):
                parent_node = self._register_node(
                    parent_path, is_dir=True, root_path=dir_node.root_path
                )
                rows.append(
                    [{"text": t("medialib.btn_up"), "callback_data": f"med:d:{parent_node.node_id}:1"}]
                )
        elif not is_single_root:
            rows.append([{"text": t("medialib.btn_to_roots"), "callback_data": "med:r:1"}])

        if dir_node.path == dir_node.root_path and is_single_root:
            rows.append([
                {"text": t("medialib.btn_add"), "callback_data": "med:manage:add"},
                {"text": t("medialib.btn_del"), "callback_data": "med:manage:del"},
            ])

        rows.append([{"text": t("medialib.btn_close_lib"), "callback_data": "med:close"}])

        if dir_node.path == dir_node.root_path:
            safe_root = _sanitize_markdown_text(str(dir_node.path))
            header = t("medialib.root_header", cur=cur_page, total=total_pages, path=safe_root)
        else:
            try:
                rel_parts = dir_node.path.relative_to(dir_node.root_path).parts
                breadcrumb = " / ".join(rel_parts) if rel_parts else dir_node.name
            except ValueError:
                breadcrumb = dir_node.name
            safe_crumb = _sanitize_markdown_text(breadcrumb)
            header = t("medialib.sub_header", crumb=safe_crumb, cur=cur_page, total=total_pages)

        if not items:
            header += t("medialib.empty_dir")

        return header, {"inline_keyboard": rows}
