"""
Skills Manager - Core installation and management logic.

Handles:
- Installing skills/plugins from GitHub repos or local paths
- Listing installed skills
- Removing skills
- Parsing SKILL.md frontmatter and plugin.json manifests
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

import yaml

from alex_agent.skills_manager.models import (
    InstallScope,
    InstalledSkill,
    PluginManifest,
    SkillMetadata,
    SkillType,
)


class SkillsManager:
    """Manage Claude Code skills and plugins installation."""

    # Standard directories for skills
    PROJECT_SKILLS_DIR = ".claude/skills"
    USER_SKILLS_DIR = os.path.expanduser("~/.claude/skills")
    REGISTRY_FILE = ".claude/skills_registry.json"

    def __init__(self, project_root: Optional[str] = None):
        self.project_root = Path(project_root or os.getcwd())
        self.project_skills_path = self.project_root / self.PROJECT_SKILLS_DIR
        self.user_skills_path = Path(self.USER_SKILLS_DIR)
        self.registry_path = self.project_root / self.REGISTRY_FILE
        self._registry = self._load_registry()

    # ── Registry ──────────────────────────────────────────────

    def _load_registry(self) -> dict:
        """Load the skills registry (tracks what's installed and from where)."""
        if self.registry_path.exists():
            with open(self.registry_path) as f:
                return json.load(f)
        return {"version": 1, "skills": {}}

    def _save_registry(self):
        """Persist the skills registry."""
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.registry_path, "w") as f:
            json.dump(self._registry, f, indent=2)

    # ── Install ───────────────────────────────────────────────

    def install_from_github(
        self,
        repo_url: str,
        scope: InstallScope = InstallScope.PROJECT,
        subdirectory: str = "",
    ) -> InstalledSkill:
        """
        Install a skill or plugin from a GitHub repository.

        Args:
            repo_url: GitHub URL (e.g., https://github.com/user/repo)
            scope: Where to install (project or user level)
            subdirectory: Optional subdirectory within the repo

        Returns:
            InstalledSkill record
        """
        repo_url = self._normalize_github_url(repo_url)
        repo_name = self._extract_repo_name(repo_url)

        # Clone to temp directory
        with tempfile.TemporaryDirectory() as tmp_dir:
            clone_path = Path(tmp_dir) / repo_name
            self._git_clone(repo_url, str(clone_path))

            source_path = clone_path / subdirectory if subdirectory else clone_path
            if not source_path.exists():
                raise FileNotFoundError(
                    f"Subdirectory '{subdirectory}' not found in repository"
                )

            # Detect what type of extension this is
            skill_type = self._detect_type(source_path)

            # Determine install target
            if scope == InstallScope.USER:
                target_base = self.user_skills_path
            else:
                target_base = self.project_skills_path

            target_dir = target_base / repo_name
            target_dir.mkdir(parents=True, exist_ok=True)

            # Copy files (excluding .git)
            self._copy_skill_files(source_path, target_dir)

            # Parse metadata
            metadata = self._parse_skill_metadata(target_dir)
            manifest = self._parse_plugin_manifest(target_dir)

            name = (
                manifest.name if manifest
                else metadata.name if metadata
                else repo_name
            )

            installed = InstalledSkill(
                name=name,
                source=repo_url,
                install_path=str(target_dir),
                scope=scope,
                skill_type=skill_type,
                metadata=metadata,
                version=manifest.version if manifest else "",
            )

            # Update registry
            self._registry["skills"][name] = {
                "source": repo_url,
                "install_path": str(target_dir),
                "scope": scope.value,
                "type": skill_type.value,
                "version": installed.version,
            }
            self._save_registry()

            return installed

    def install_from_local(
        self,
        local_path: str,
        scope: InstallScope = InstallScope.PROJECT,
    ) -> InstalledSkill:
        """
        Install a skill from a local directory.

        Args:
            local_path: Path to skill/plugin directory
            scope: Where to install

        Returns:
            InstalledSkill record
        """
        source = Path(local_path).resolve()
        if not source.exists():
            raise FileNotFoundError(f"Path not found: {local_path}")

        skill_type = self._detect_type(source)
        dir_name = source.name

        if scope == InstallScope.USER:
            target_base = self.user_skills_path
        else:
            target_base = self.project_skills_path

        target_dir = target_base / dir_name
        target_dir.mkdir(parents=True, exist_ok=True)

        self._copy_skill_files(source, target_dir)

        metadata = self._parse_skill_metadata(target_dir)
        manifest = self._parse_plugin_manifest(target_dir)

        name = (
            manifest.name if manifest
            else metadata.name if metadata
            else dir_name
        )

        installed = InstalledSkill(
            name=name,
            source=str(source),
            install_path=str(target_dir),
            scope=scope,
            skill_type=skill_type,
            metadata=metadata,
            version=manifest.version if manifest else "",
        )

        self._registry["skills"][name] = {
            "source": str(source),
            "install_path": str(target_dir),
            "scope": scope.value,
            "type": skill_type.value,
            "version": installed.version,
        }
        self._save_registry()

        return installed

    # ── List / Inspect ────────────────────────────────────────

    def list_installed(self) -> list:
        """List all installed skills and plugins."""
        results = []

        # From registry
        for name, info in self._registry.get("skills", {}).items():
            install_path = Path(info["install_path"])
            if install_path.exists():
                metadata = self._parse_skill_metadata(install_path)
                results.append(InstalledSkill(
                    name=name,
                    source=info["source"],
                    install_path=info["install_path"],
                    scope=InstallScope(info["scope"]),
                    skill_type=SkillType(info["type"]),
                    metadata=metadata,
                    version=info.get("version", ""),
                ))

        # Discover unregistered skills in project .claude/skills/
        if self.project_skills_path.exists():
            for child in self.project_skills_path.iterdir():
                if child.is_dir() and child.name not in self._registry.get("skills", {}):
                    skill_md = child / "SKILL.md"
                    if skill_md.exists():
                        metadata = self._parse_skill_metadata(child)
                        results.append(InstalledSkill(
                            name=metadata.name if metadata else child.name,
                            source="local (unregistered)",
                            install_path=str(child),
                            scope=InstallScope.PROJECT,
                            skill_type=self._detect_type(child),
                            metadata=metadata,
                        ))

        return results

    def get_skill_info(self, name: str) -> Optional[InstalledSkill]:
        """Get detailed information about an installed skill."""
        for skill in self.list_installed():
            if skill.name == name:
                return skill
        return None

    # ── Remove ────────────────────────────────────────────────

    def remove(self, name: str) -> bool:
        """
        Remove an installed skill.

        Args:
            name: Name of the skill to remove

        Returns:
            True if removed successfully
        """
        if name in self._registry.get("skills", {}):
            info = self._registry["skills"][name]
            install_path = Path(info["install_path"])
            if install_path.exists():
                shutil.rmtree(install_path)
            del self._registry["skills"][name]
            self._save_registry()
            return True

        # Try to find by directory name
        for skills_dir in [self.project_skills_path, self.user_skills_path]:
            target = skills_dir / name
            if target.exists():
                shutil.rmtree(target)
                return True

        return False

    # ── Parsing ───────────────────────────────────────────────

    @staticmethod
    def _parse_skill_metadata(skill_dir: Path) -> Optional[SkillMetadata]:
        """Parse SKILL.md frontmatter to extract metadata."""
        skill_md = skill_dir / "SKILL.md"

        # Also check nested skills/ directory
        if not skill_md.exists():
            skills_subdir = skill_dir / "skills"
            if skills_subdir.exists():
                for child in skills_subdir.iterdir():
                    nested_md = child / "SKILL.md"
                    if nested_md.exists():
                        skill_md = nested_md
                        break

        if not skill_md.exists():
            return None

        content = skill_md.read_text(encoding="utf-8")

        # Parse YAML frontmatter
        frontmatter = {}
        match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
        if match:
            try:
                frontmatter = yaml.safe_load(match.group(1)) or {}
            except yaml.YAMLError:
                pass

        name = frontmatter.get("name", skill_dir.name)

        allowed_tools_raw = frontmatter.get("allowed-tools", "")
        if isinstance(allowed_tools_raw, str):
            allowed_tools = [t.strip() for t in allowed_tools_raw.split(",") if t.strip()]
        elif isinstance(allowed_tools_raw, list):
            allowed_tools = allowed_tools_raw
        else:
            allowed_tools = []

        return SkillMetadata(
            name=name,
            description=frontmatter.get("description", ""),
            argument_hint=frontmatter.get("argument-hint", ""),
            user_invocable=frontmatter.get("user-invocable", True),
            disable_model_invocation=frontmatter.get("disable-model-invocation", False),
            allowed_tools=allowed_tools,
            model=frontmatter.get("model", ""),
            context=frontmatter.get("context", ""),
            agent=frontmatter.get("agent", ""),
            raw_frontmatter=frontmatter,
        )

    @staticmethod
    def _parse_plugin_manifest(plugin_dir: Path) -> Optional[PluginManifest]:
        """Parse plugin.json from a .claude-plugin/ directory."""
        manifest_path = plugin_dir / ".claude-plugin" / "plugin.json"
        if not manifest_path.exists():
            return None

        with open(manifest_path) as f:
            data = json.load(f)

        author = data.get("author", "")
        if isinstance(author, dict):
            author = author.get("name", "")

        has_skills = (plugin_dir / "skills").is_dir()
        has_hooks = (plugin_dir / "hooks").is_dir()
        has_mcp = (plugin_dir / ".mcp.json").exists()
        has_agents = (plugin_dir / "agents").is_dir()

        skill_count = 0
        if has_skills:
            skill_count = sum(
                1 for p in (plugin_dir / "skills").iterdir()
                if p.is_dir() and (p / "SKILL.md").exists()
            )

        return PluginManifest(
            name=data.get("name", plugin_dir.name),
            version=data.get("version", "0.0.0"),
            description=data.get("description", ""),
            author=author,
            homepage=data.get("homepage", ""),
            repository=data.get("repository", ""),
            license=data.get("license", ""),
            has_skills=has_skills,
            has_hooks=has_hooks,
            has_mcp=has_mcp,
            has_agents=has_agents,
            skill_count=skill_count,
        )

    # ── Detection ─────────────────────────────────────────────

    @staticmethod
    def _detect_type(path: Path) -> SkillType:
        """Detect whether a directory is a skill, plugin, hook, or MCP server."""
        if (path / ".claude-plugin" / "plugin.json").exists():
            return SkillType.PLUGIN
        if (path / "SKILL.md").exists():
            return SkillType.SKILL
        if (path / "skills").is_dir():
            return SkillType.PLUGIN
        if (path / "hooks").is_dir() or (path / "hooks.json").exists():
            return SkillType.HOOK
        if (path / ".mcp.json").exists():
            return SkillType.MCP_SERVER
        return SkillType.SKILL  # Default

    # ── Git Operations ────────────────────────────────────────

    @staticmethod
    def _git_clone(repo_url: str, target_dir: str):
        """Clone a git repository with shallow clone for speed."""
        result = subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, target_dir],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode != 0:
            raise RuntimeError(f"Git clone failed: {result.stderr.strip()}")

    @staticmethod
    def _normalize_github_url(url: str) -> str:
        """Normalize GitHub URLs to https format."""
        url = url.strip().rstrip("/")
        if url.startswith("git@github.com:"):
            url = url.replace("git@github.com:", "https://github.com/")
        if not url.endswith(".git"):
            url = url + ".git"
        return url

    @staticmethod
    def _extract_repo_name(url: str) -> str:
        """Extract repository name from URL."""
        name = url.rstrip("/").split("/")[-1]
        return name.replace(".git", "")

    @staticmethod
    def _copy_skill_files(source: Path, target: Path):
        """Copy skill files, excluding .git directory."""
        for item in source.iterdir():
            if item.name == ".git":
                continue
            dest = target / item.name
            if item.is_dir():
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(item, dest)
            else:
                shutil.copy2(item, dest)
