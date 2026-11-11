"""Markdown instruction packages. A skill never grants tools or credentials."""
from hashlib import sha256
from pathlib import Path
import re
from uuid import UUID

import yaml
from fastapi import HTTPException
from sqlalchemy import select

SKILL_VERSION = "markdown-skills:v3"
ROOT = Path(__file__).with_name("skill_packages")


class UniqueKeysLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        mapping = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in mapping:
                raise ValueError("Skill metadata keys must be unique strings")
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


def parse_skill(markdown: str, *, allow_legacy: bool = True) -> dict:
    if not isinstance(markdown, str) or len(markdown.encode("utf-8")) > 32768:
        raise ValueError("SKILL.md must be at most 32 KiB")
    lines = markdown.replace("\r\n", "\n").splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("SKILL.md requires YAML frontmatter with name and description")
    try:
        end = lines.index("---", 1)
        metadata = yaml.load("\n".join(lines[1:end]), Loader=UniqueKeysLoader)
    except (ValueError, yaml.YAMLError) as exc:
        raise ValueError("Invalid skill frontmatter") from exc
    fields = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    legacy = isinstance(metadata, dict) and ("tags" in metadata or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(metadata.get("name", ""))))
    if not isinstance(metadata, dict) or set(metadata) - (fields | ({"tags"} if allow_legacy else set())):
        raise ValueError("Invalid SKILL.md fields. Tool permissions are configured separately.")
    if legacy and not allow_legacy:
        raise ValueError("Use a lowercase hyphenated skill name and put tags inside metadata")
    for key, maximum in (("name", 100 if legacy else 64), ("description", 1024)):
        if not isinstance(metadata.get(key), str) or not 1 <= len(metadata[key].strip()) <= maximum:
            raise ValueError(f"Skill {key} is required (maximum {maximum} characters)")
    extra = metadata.get("metadata", {})
    if not isinstance(extra, dict) or len(extra) > 20 or any(not isinstance(k, str) or not isinstance(v, str) or len(v) > 2000 for k, v in extra.items()):
        raise ValueError("Skill metadata must be a bounded string-to-string map")
    for key, maximum in (("license", 1000), ("compatibility", 500), ("allowed-tools", 2000)):
        if key in metadata and (not isinstance(metadata[key], str) or len(metadata[key]) > maximum):
            raise ValueError(f"Invalid skill {key}")
    tags = metadata.get("tags", [tag.strip() for tag in extra.get("tags", "").split(",") if tag.strip()])
    if not isinstance(tags, list) or len(tags) > 12 or any(not isinstance(tag, str) or not 1 <= len(tag) <= 50 for tag in tags):
        raise ValueError("Invalid skill tags")
    body = "\n".join(lines[end + 1:]).strip()
    if not body:
        raise ValueError("Skill instructions cannot be empty")
    return {"name": metadata["name"].strip(), "description": metadata["description"].strip(),
            "tags": tags, "instructions": body, "markdown": markdown,
            "format": "legacy" if legacy else "agent-skills", "metadata": extra,
            "version": sha256(markdown.encode("utf-8")).hexdigest()}


SKILLS = {key: parse_skill((ROOT / key / "SKILL.md").read_text(encoding="utf-8"), allow_legacy=False)
          for key in ("explain", "research", "plan", "review")}


def validate_skill_ids(ids):
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate skills")
    for key in ids:
        if key not in SKILLS:
            try:
                if str(UUID(key)) != key:
                    raise ValueError("Use canonical skill IDs")
            except (ValueError, TypeError) as exc:
                raise ValueError("Unknown skill ID") from exc


async def resolve_skills(db, user_id, workspace_id, ids, *, lock=False):
    from app.db.models import AgentSkill
    result = []
    for key in sorted(ids):
        if key in SKILLS:
            item = {**SKILLS[key], "id": key, "revision": 1, "builtin": True}
        else:
            query = select(AgentSkill).where(AgentSkill.id == UUID(key), AgentSkill.owner_id == user_id,
                AgentSkill.workspace_id == workspace_id, AgentSkill.deleted_at.is_(None))
            if lock:
                query = query.with_for_update()
            row = await db.scalar(query.execution_options(populate_existing=True))
            if row is None:
                raise HTTPException(409, "A bound skill is no longer available in your workspace")
            item = {**parse_skill(row.markdown), "id": key, "revision": row.revision, "builtin": False}
        result.append(item)
    return result


def skill_instructions(ids, snapshots=None):
    available = snapshots if snapshots is not None else [{"id": key, **item} for key, item in SKILLS.items()]
    return "\n\n".join(f"Skill {item['name']}:\n{item['instructions']}" for item in available if item["id"] in ids)


def skill_manifest(snapshots):
    """Only metadata enters the initial actor prompt; bound bodies load on demand."""
    return [{key: item[key] for key in ("id", "name", "description", "version")} for item in snapshots]


async def check_skill_snapshot(db, context, ids, snapshots, *, lock=False):
    current = await resolve_skills(db, context.user_id, context.workspace_id, ids, lock=lock)
    if snapshots or any(key not in SKILLS for key in ids):
        if current != snapshots:
            raise HTTPException(409, "Skill content changed during execution. Retry with its latest revision.")
