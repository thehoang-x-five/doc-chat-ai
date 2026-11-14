"""Create and restore-verify complete local reference repositories, without deletion.

Archives include .git, tracked, dirty, untracked and ignored files. They may
contain credentials and must remain in the ignored local storage directory.
The public receipt contains fingerprints and counts, never file contents.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tarfile
import tempfile
from datetime import datetime, timezone


PROJECT = Path(__file__).resolve().parents[2]
REPOSITORIES = ("DeepTutor", "openagents", "xiajiao")


def digest_file(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":")).encode()).hexdigest()


def git(repo, *arguments):
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
    result = subprocess.run(["git", "-C", str(repo), *arguments], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode:
        raise RuntimeError(f"Git verification failed: {arguments[0]} in {repo.name}")
    return result.stdout


def git_state(repo):
    # Hashes preserve byte-level comparisons without exposing private diffs.
    return {"head": git(repo, "rev-parse", "HEAD").decode().strip(),
            "refs_sha256": hashlib.sha256(git(repo, "show-ref")).hexdigest(),
            "status_sha256": hashlib.sha256(git(repo, "status", "--porcelain=v1", "-z",
                                                 "--untracked-files=all")).hexdigest(),
            "unstaged_diff_sha256": hashlib.sha256(git(repo, "diff", "--binary")).hexdigest(),
            "staged_diff_sha256": hashlib.sha256(git(repo, "diff", "--cached", "--binary")).hexdigest()}


def inventory(repo):
    files, directories = {}, []
    for folder, dirnames, filenames in os.walk(repo, followlinks=False):
        for name in sorted(dirnames + filenames):
            path = Path(folder) / name
            info = path.lstat()
            # Refuse junctions/symlinks rather than silently archive outside data
            # or produce an archive that needs privileged links to restore.
            if stat.S_ISLNK(info.st_mode) or (getattr(info, "st_file_attributes", 0)
                                            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
                raise RuntimeError(f"Linked entry needs an explicit archival policy in {repo.name}")
            relative = path.relative_to(repo).as_posix()
            if path.is_dir():
                directories.append(relative)
            elif path.is_file():
                files[relative] = {"bytes": info.st_size, "sha256": digest_file(path)}
            else:
                raise RuntimeError(f"Unsupported filesystem entry in {repo.name}")
    return {"directories": sorted(directories), "files": dict(sorted(files.items()))}


def inside(path, parent):
    path, parent = path.resolve(), parent.resolve()
    if path == parent or not path.is_relative_to(parent):
        raise RuntimeError("The archive/restore target must stay within its intended storage directory")
    return path


def archive_one(repo, output):
    if repo.is_symlink() or repo.is_junction() or not (repo / ".git").is_dir():
        raise RuntimeError(f"Expected a normal repository with local .git: {repo.name}")
    starting_git = git_state(repo)
    before = inventory(repo)
    archive = inside(output / f"{repo.name}-{starting_git['head'][:12]}.tar.gz", output)
    if archive.exists():
        raise RuntimeError(f"Archive already exists; use a new output directory: {repo.name}")
    with tarfile.open(archive, "w:gz", compresslevel=1) as stream:
        stream.add(repo, arcname=repo.name, recursive=False)
        for relative in before["directories"]:
            stream.add(repo / relative, arcname=f"{repo.name}/{relative}", recursive=False)
        for relative in before["files"]:
            stream.add(repo / relative, arcname=f"{repo.name}/{relative}", recursive=False)
    checksum = digest_file(archive)
    restore_root = inside(Path(tempfile.mkdtemp(prefix="_restore-", dir=output)), output)
    try:
        with tarfile.open(archive, "r:gz") as stream:
            for entry in stream.getmembers():
                if (not entry.isfile() and not entry.isdir()) or not (
                        entry.name == repo.name or entry.name.startswith(repo.name + "/")):
                    raise RuntimeError("Unexpected archive entry")
                inside(restore_root / entry.name, restore_root)
            stream.extractall(restore_root, filter="data")
        restored = restore_root / repo.name
        if inventory(restored) != before or git_state(restored) != starting_git:
            raise RuntimeError(f"Independent restore differs from source: {repo.name}")
        git(restored, "fsck", "--full")
        if inventory(repo) != before or git_state(repo) != starting_git:
            raise RuntimeError(f"Source changed during archive: {repo.name}")
        if digest_file(archive) != checksum:
            raise RuntimeError(f"Archive checksum changed after readback: {repo.name}")
    finally:
        # Resolve again immediately before recursive cleanup; never remove a ref.
        shutil.rmtree(inside(restore_root, output))
    private = output / f"{repo.name}.manifest.json"
    private.write_text(json.dumps({"source": str(repo), "git": starting_git,
                                   "inventory": before}, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"name": repo.name, **starting_git, "source_path": str(repo),
            "archive_path": str(archive.relative_to(PROJECT)).replace("\\", "/"),
            "archive_sha256": checksum, "archive_bytes": archive.stat().st_size,
            "source_files": len(before["files"]), "source_directories": len(before["directories"]),
            "source_bytes": sum(item["bytes"] for item in before["files"].values()),
            "complete_tree_sha256": digest(before), "restore_tree_equal": True,
            "restore_git_equal": True, "restored_git_fsck": "passed",
            "source_unchanged": True, "repo_retained": repo.exists()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-root", type=Path, required=True)
    parser.add_argument("--stamp", required=True, help="A new safe local run name")
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    if not args.stamp or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in args.stamp):
        parser.error("stamp must contain only letters, digits, hyphens or underscores")
    storage = PROJECT / "server" / "storage" / "reference-archives"
    output = inside(storage / args.stamp, storage)
    if output.exists():
        raise RuntimeError("Use a new stamp; existing archives are preserved")
    git(PROJECT, "check-ignore", str(output / "archive.tar.gz"))
    output.mkdir(parents=True)
    receipt = {"schema": "reference-restore-verification:v1",
               "measured_at_utc": datetime.now(timezone.utc).isoformat(),
               "scope": "Full local repositories including .git and dirty/untracked/ignored files; no source deletion. "
                        "Archives and private manifests stay in ignored local storage and may contain secrets.",
               "repositories": []}
    for name in REPOSITORIES:
        receipt["repositories"].append(archive_one(args.reference_root / name, output))
        print(json.dumps({"repo": name, "restore_verified": True}), flush=True)
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"receipt": str(args.receipt), "verified_repositories": len(REPOSITORIES)}))


if __name__ == "__main__":
    main()
