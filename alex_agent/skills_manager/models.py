"""Data models for skills management."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class SkillType(Enum):
    """Type of Claude Code extension."""
    SKILL = "skill"
    PLUGIN = "plugin"
    HOOK = "hook"
    MCP_SERVER = "mcp_server"


class SafetyLevel(Enum):
    """Safety classification for a skill."""
    SAFE = "safe"
    CAUTION = "caution"
    DANGEROUS = "dangerous"
    UNKNOWN = "unknown"


class InstallScope(Enum):
    """Where a skill is installed."""
    PROJECT = "project"     # .claude/skills/ in project
    USER = "user"           # ~/.claude/skills/ for all projects
    PLUGIN = "plugin"       # As part of a plugin


@dataclass
class SkillMetadata:
    """Metadata parsed from a SKILL.md frontmatter."""
    name: str
    description: str = ""
    argument_hint: str = ""
    user_invocable: bool = True
    disable_model_invocation: bool = False
    allowed_tools: list = field(default_factory=list)
    model: str = ""
    context: str = ""
    agent: str = ""
    raw_frontmatter: dict = field(default_factory=dict)


@dataclass
class PluginManifest:
    """Metadata from a plugin's plugin.json."""
    name: str
    version: str = "0.0.0"
    description: str = ""
    author: str = ""
    homepage: str = ""
    repository: str = ""
    license: str = ""
    has_skills: bool = False
    has_hooks: bool = False
    has_mcp: bool = False
    has_agents: bool = False
    skill_count: int = 0


@dataclass
class SafetyFinding:
    """A single safety finding from analysis."""
    severity: SafetyLevel
    category: str
    message: str
    file_path: str = ""
    line_number: int = 0
    code_snippet: str = ""


@dataclass
class SafetyReport:
    """Complete safety analysis report for a skill/plugin."""
    name: str
    source: str
    skill_type: SkillType
    overall_level: SafetyLevel
    findings: list = field(default_factory=list)
    shell_commands_found: list = field(default_factory=list)
    file_access_patterns: list = field(default_factory=list)
    network_patterns: list = field(default_factory=list)
    tool_restrictions: list = field(default_factory=list)
    recommendation: str = ""

    @property
    def finding_counts(self) -> dict:
        counts = {level: 0 for level in SafetyLevel}
        for f in self.findings:
            counts[f.severity] += 1
        return {k.value: v for k, v in counts.items()}


@dataclass
class InstalledSkill:
    """Record of an installed skill."""
    name: str
    source: str  # GitHub URL or local path
    install_path: str
    scope: InstallScope
    skill_type: SkillType
    metadata: Optional[SkillMetadata] = None
    safety_report: Optional[SafetyReport] = None
    version: str = ""
