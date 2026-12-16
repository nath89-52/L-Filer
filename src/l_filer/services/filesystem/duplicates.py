from __future__ import annotations

import hashlib
import os
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

CHUNK_SIZE = 1024 * 1024
PARTIAL_SIZE = 64 * 1024
DETECTION_MODES = ("hash", "name", "size", "name_size")


class ScanCancelled(Exception):
    pass


@dataclass
class DuplicateGroup:
    size: int
    files: list[Path]
    file_sizes: dict[Path, int] = field(default_factory=dict)
    mode: str = "hash"

    @property
    def wasted(self) -> int:
        """Estimation de l'espace hors d'un fichier conservé."""
        sizes = [self.file_sizes.get(path, self.size) for path in self.files]
        return max(0, sum(sizes) - max(sizes, default=0))


@dataclass
class ScanResult:
    groups: list[DuplicateGroup] = field(default_factory=list)
    errors: list[tuple[Path, str]] = field(default_factory=list)


def _hash_file(path: Path, limit: int | None = None) -> bytes:
    h = hashlib.blake2b()
    remaining = limit
    with open(path, "rb") as f:
        while True:
            n = CHUNK_SIZE if remaining is None else min(CHUNK_SIZE, remaining)
            if n == 0:
                break
            data = f.read(n)
            if not data:
                break
            h.update(data)
            if remaining is not None:
                remaining -= len(data)
    return h.digest()


def find_duplicates(
    roots: Iterable[Path],
    min_size: int = 1,
    skip_hidden: bool = False,
    should_cancel: Callable[[], bool] = lambda: False,
    on_progress: Callable[[str, int], None] | None = None,
    mode: str = "hash",
) -> ScanResult:
    """Find duplicate candidates using hash, name, size, or name + size."""
    if mode not in DETECTION_MODES:
        raise ValueError(f"Mode de détection inconnu : {mode}")

    result = ScanResult()
    file_sizes: dict[Path, int] = {}

    def progress(stage: str, count: int) -> None:
        if should_cancel():
            raise ScanCancelled
        if on_progress:
            on_progress(stage, count)

    # Parcours unique de tous les dossiers, en dédupliquant les chemins/inodes.
    paths: list[Path] = []
    seen_inodes: set[tuple[int, int]] = set()
    seen_paths: set[Path] = set()
    count = 0
    for root in roots:
        root = Path(root)
        if not root.is_dir():
            result.errors.append((root, "Dossier inaccessible ou inexistant"))
            continue
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            if skip_hidden:
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                filenames = [n for n in filenames if not n.startswith(".")]
            for name in filenames:
                original = Path(dirpath) / name
                try:
                    if original.is_symlink():
                        continue
                    path = original.resolve()
                    if path in seen_paths:
                        continue
                    st = original.stat()
                except OSError as exc:
                    result.errors.append((original, repr(exc)))
                    continue
                seen_paths.add(path)
                if st.st_size < min_size:
                    continue
                inode = (st.st_dev, st.st_ino)
                if st.st_ino and inode in seen_inodes:
                    continue
                seen_inodes.add(inode)
                paths.append(path)
                file_sizes[path] = st.st_size
                count += 1
                if count % 200 == 0:
                    progress("Parcours", count)

    buckets: dict[object, list[Path]] = defaultdict(list)
    if mode == "name":
        for path in paths:
            buckets[path.name.casefold()].append(path)
    elif mode == "size":
        for path in paths:
            buckets[file_sizes[path]].append(path)
    elif mode == "name_size":
        for path in paths:
            buckets[(path.name.casefold(), file_sizes[path])].append(path)
    else:
        by_size: dict[int, list[Path]] = defaultdict(list)
        for path in paths:
            by_size[file_sizes[path]].append(path)
        done = 0
        for size, same_size_paths in by_size.items():
            if len(same_size_paths) < 2:
                continue
            for partial_group in _split(same_size_paths, PARTIAL_SIZE, result, progress):
                for full_group in _split(partial_group, None, result, progress):
                    done += 1
                    result.groups.append(
                        DuplicateGroup(size=size, files=sorted(full_group),
                                       file_sizes={p: size for p in full_group}, mode=mode)
                    )
            progress("Comparaison", done)

    if mode != "hash":
        for candidates in buckets.values():
            if len(candidates) >= 2:
                ordered = sorted(candidates)
                result.groups.append(
                    DuplicateGroup(
                        size=file_sizes[ordered[0]],
                        files=ordered,
                        file_sizes={p: file_sizes[p] for p in ordered},
                        mode=mode,
                    )
                )

    result.groups.sort(key=lambda g: g.wasted, reverse=True)
    return result


def _split(paths, limit, result, progress) -> list[list[Path]]:
    """Regroupe les fichiers par hash et conserve les groupes de 2+ fichiers."""
    buckets: dict[bytes, list[Path]] = defaultdict(list)
    for path in paths:
        progress("Hash", 0)
        try:
            buckets[_hash_file(path, limit)].append(path)
        except OSError as exc:
            result.errors.append((path, repr(exc)))
    return [g for g in buckets.values() if len(g) >= 2]
