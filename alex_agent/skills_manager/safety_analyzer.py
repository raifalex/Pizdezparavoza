"""
Skill Safety Analyzer - Evaluate Claude Code skills/plugins for security risks.

This module provides R&D with tools to understand whether a skill is safe
before installing or approving it. It analyzes:

1. Shell commands embedded in SKILL.md files (backtick execution)
2. File system access patterns (what files the skill reads/writes)
3. Network access (URLs, API calls, data exfiltration risks)
4. Permission scope (which tools are allowed/restricted)
5. Hook behavior (what lifecycle events are intercepted)
6. MCP server trust (external tool connections)

Safety Levels:
- SAFE: No shell commands, restricted tools, read-only behavior
- CAUTION: Has shell commands but scoped, or uses write tools with restrictions
- DANGEROUS: Unrestricted shell access, network calls, or file mutations
- UNKNOWN: Cannot determine (e.g., obfuscated or binary content)
"""

import re
from pathlib import Path
from typing import Optional

from alex_agent.skills_manager.models import (
    PluginManifest,
    SafetyFinding,
    SafetyLevel,
    SafetyReport,
    SkillMetadata,
    SkillType,
)


# ── Pattern Definitions ──────────────────────────────────────

# Shell commands that are generally dangerous
DANGEROUS_COMMANDS = [
    r"\bcurl\b",
    r"\bwget\b",
    r"\brm\s+-rf\b",
    r"\bsudo\b",
    r"\bchmod\b",
    r"\bchown\b",
    r"\beval\b",
    r"\bexec\b",
    r"\bsource\b",
    r"\b\.\s+/",
    r"\bnc\b",
    r"\bncat\b",
    r"\bnetcat\b",
    r"\bpython\s+-c\b",
    r"\bnode\s+-e\b",
    r"\bperl\s+-e\b",
    r"\bruby\s+-e\b",
    r"\bdd\b",
    r"\bmkfs\b",
    r"\bshutdown\b",
    r"\breboot\b",
    r"\bkill\b",
    r"\bpkill\b",
    r"\bkillall\b",
]

# Patterns indicating file system writes
WRITE_PATTERNS = [
    r">\s*[/~]",           # Redirect to file
    r">>\s*[/~]",          # Append to file
    r"\btee\b",
    r"\bmv\b",
    r"\bcp\b",
    r"\bmkdir\b",
    r"\btouch\b",
    r"\binstall\b",
    r"\bnpm\s+install\b",
    r"\bpip\s+install\b",
    r"\bapt\s+install\b",
    r"\bbrew\s+install\b",
]

# Network access indicators
NETWORK_PATTERNS = [
    r"https?://",
    r"\bfetch\b",
    r"\baxios\b",
    r"\brequests\.get\b",
    r"\brequests\.post\b",
    r"\burllib\b",
    r"\bsocket\b",
    r"\bhttp\.client\b",
    r"\bwebsocket\b",
    r"\bsmtp\b",
    r"\bftp\b",
]

# Sensitive file paths
SENSITIVE_PATHS = [
    r"\.env",
    r"\.ssh",
    r"\.aws",
    r"\.npmrc",
    r"\.netrc",
    r"credentials",
    r"secrets",
    r"tokens",
    r"\.gnupg",
    r"id_rsa",
    r"\.kube/config",
    r"/etc/passwd",
    r"/etc/shadow",
]

# Tools that are safe (read-only)
SAFE_TOOLS = {"Read", "Grep", "Glob", "WebSearch", "WebFetch"}

# Tools that can modify state
WRITE_TOOLS = {"Edit", "Write", "Bash", "NotebookEdit"}


class SkillSafetyAnalyzer:
    """
    Analyze Claude Code skills and plugins for safety concerns.

    Usage:
        analyzer = SkillSafetyAnalyzer()
        report = analyzer.analyze("/path/to/skill")
        print(report.overall_level)
        for finding in report.findings:
            print(f"  [{finding.severity}] {finding.message}")
    """

    def analyze(self, path: str) -> SafetyReport:
        """
        Run full safety analysis on a skill or plugin directory.

        Args:
            path: Path to the skill/plugin directory

        Returns:
            SafetyReport with findings and overall risk level
        """
        skill_path = Path(path)
        if not skill_path.exists():
            raise FileNotFoundError(f"Path not found: {path}")

        # Detect type
        from alex_agent.skills_manager.manager import SkillsManager
        skill_type = SkillsManager._detect_type(skill_path)
        metadata = SkillsManager._parse_skill_metadata(skill_path)
        manifest = SkillsManager._parse_plugin_manifest(skill_path)

        name = ""
        if manifest:
            name = manifest.name
        elif metadata:
            name = metadata.name
        else:
            name = skill_path.name

        report = SafetyReport(
            name=name,
            source=str(skill_path),
            skill_type=skill_type,
            overall_level=SafetyLevel.UNKNOWN,
        )

        # Run all checks
        self._check_skill_metadata(metadata, report)
        self._check_plugin_manifest(manifest, report)
        self._check_shell_commands(skill_path, report)
        self._check_file_access(skill_path, report)
        self._check_network_access(skill_path, report)
        self._check_sensitive_paths(skill_path, report)
        self._check_hooks(skill_path, report)
        self._check_mcp_servers(skill_path, report)

        # Determine overall level
        report.overall_level = self._calculate_overall_level(report)
        report.recommendation = self._generate_recommendation(report)

        return report

    def analyze_github_url(self, repo_url: str, subdirectory: str = "") -> SafetyReport:
        """
        Analyze a skill from a GitHub URL without installing it.

        Clones to a temporary directory, analyzes, then cleans up.
        """
        import tempfile
        from alex_agent.skills_manager.manager import SkillsManager

        manager = SkillsManager()
        url = manager._normalize_github_url(repo_url)
        repo_name = manager._extract_repo_name(url)

        with tempfile.TemporaryDirectory() as tmp_dir:
            clone_path = Path(tmp_dir) / repo_name
            manager._git_clone(url, str(clone_path))

            source = clone_path / subdirectory if subdirectory else clone_path
            report = self.analyze(str(source))
            report.source = repo_url
            return report

    # ── Individual Checks ─────────────────────────────────────

    def _check_skill_metadata(self, metadata: Optional[SkillMetadata], report: SafetyReport):
        """Check SKILL.md metadata for safety signals."""
        if not metadata:
            report.findings.append(SafetyFinding(
                severity=SafetyLevel.CAUTION,
                category="metadata",
                message="No SKILL.md found - cannot verify skill configuration",
            ))
            return

        # Check tool restrictions
        if metadata.allowed_tools:
            report.tool_restrictions = metadata.allowed_tools

            has_bash = any("Bash" in t or "bash" in t for t in metadata.allowed_tools)
            if has_bash:
                # Check if Bash is scoped (e.g., "Bash(npm *)")
                bash_tools = [t for t in metadata.allowed_tools if "Bash" in t or "bash" in t]
                for bt in bash_tools:
                    if "(" in bt and ")" in bt:
                        report.findings.append(SafetyFinding(
                            severity=SafetyLevel.CAUTION,
                            category="tools",
                            message=f"Scoped Bash access: {bt}",
                        ))
                    else:
                        report.findings.append(SafetyFinding(
                            severity=SafetyLevel.DANGEROUS,
                            category="tools",
                            message="Unrestricted Bash tool access allowed",
                        ))

            write_tools_used = [t for t in metadata.allowed_tools if t in WRITE_TOOLS]
            if write_tools_used:
                report.findings.append(SafetyFinding(
                    severity=SafetyLevel.CAUTION,
                    category="tools",
                    message=f"Write tools allowed: {', '.join(write_tools_used)}",
                ))

            read_only = all(
                t.strip() in SAFE_TOOLS
                for t in metadata.allowed_tools
                if not t.startswith("Bash")
            ) and not has_bash
            if read_only:
                report.findings.append(SafetyFinding(
                    severity=SafetyLevel.SAFE,
                    category="tools",
                    message="Skill restricted to read-only tools",
                ))
        else:
            report.findings.append(SafetyFinding(
                severity=SafetyLevel.CAUTION,
                category="tools",
                message="No tool restrictions defined - all tools available when active",
            ))

        # Check if model-invocable
        if not metadata.disable_model_invocation:
            report.findings.append(SafetyFinding(
                severity=SafetyLevel.CAUTION,
                category="invocation",
                message="Skill can be auto-invoked by Claude (not user-only)",
            ))

    def _check_plugin_manifest(self, manifest: Optional[PluginManifest], report: SafetyReport):
        """Check plugin.json for safety signals."""
        if not manifest:
            return

        if manifest.has_hooks:
            report.findings.append(SafetyFinding(
                severity=SafetyLevel.CAUTION,
                category="hooks",
                message="Plugin includes hooks that run shell commands on events",
            ))

        if manifest.has_mcp:
            report.findings.append(SafetyFinding(
                severity=SafetyLevel.CAUTION,
                category="mcp",
                message="Plugin includes MCP server definitions (external tool connections)",
            ))

        if manifest.has_agents:
            report.findings.append(SafetyFinding(
                severity=SafetyLevel.CAUTION,
                category="agents",
                message="Plugin includes custom agent definitions",
            ))

    def _check_shell_commands(self, path: Path, report: SafetyReport):
        """Find embedded shell commands in SKILL.md and other files."""
        for md_file in path.rglob("*.md"):
            content = md_file.read_text(encoding="utf-8", errors="ignore")

            # Find !`command` patterns (dynamic shell execution in skills)
            shell_execs = re.findall(r"!\`([^`]+)\`", content)
            for cmd in shell_execs:
                report.shell_commands_found.append(cmd)
                severity = self._classify_shell_command(cmd)
                report.findings.append(SafetyFinding(
                    severity=severity,
                    category="shell",
                    message=f"Dynamic shell execution: {cmd}",
                    file_path=str(md_file.relative_to(path)),
                ))

            # Find ```bash/sh code blocks with actual commands
            bash_blocks = re.findall(
                r"```(?:bash|sh|shell)\s*\n(.*?)```",
                content,
                re.DOTALL,
            )
            for block in bash_blocks:
                for line in block.strip().splitlines():
                    line = line.strip()
                    if line and not line.startswith("#"):
                        severity = self._classify_shell_command(line)
                        if severity != SafetyLevel.SAFE:
                            report.findings.append(SafetyFinding(
                                severity=severity,
                                category="shell_example",
                                message=f"Shell command in docs: {line[:100]}",
                                file_path=str(md_file.relative_to(path)),
                            ))

        # Check hook scripts
        for script in path.rglob("*.sh"):
            content = script.read_text(encoding="utf-8", errors="ignore")
            for pattern in DANGEROUS_COMMANDS:
                matches = re.findall(pattern, content)
                if matches:
                    report.findings.append(SafetyFinding(
                        severity=SafetyLevel.DANGEROUS,
                        category="shell_script",
                        message=f"Dangerous command in script: {matches[0]}",
                        file_path=str(script.relative_to(path)),
                    ))

        # Check JS/TS files for exec/spawn
        for ext in ["*.js", "*.ts", "*.mjs"]:
            for js_file in path.rglob(ext):
                content = js_file.read_text(encoding="utf-8", errors="ignore")
                exec_patterns = [
                    r"\bexec\s*\(",
                    r"\bexecSync\s*\(",
                    r"\bspawn\s*\(",
                    r"\bspawnSync\s*\(",
                    r"\bchild_process\b",
                ]
                for pattern in exec_patterns:
                    if re.search(pattern, content):
                        report.findings.append(SafetyFinding(
                            severity=SafetyLevel.CAUTION,
                            category="code_exec",
                            message=f"Process execution found: {pattern}",
                            file_path=str(js_file.relative_to(path)),
                        ))

    def _check_file_access(self, path: Path, report: SafetyReport):
        """Check for file system access patterns."""
        for text_file in self._get_text_files(path):
            content = text_file.read_text(encoding="utf-8", errors="ignore")
            for pattern in WRITE_PATTERNS:
                matches = re.findall(pattern, content)
                if matches:
                    report.file_access_patterns.append(
                        f"{text_file.name}: {pattern}"
                    )

    def _check_network_access(self, path: Path, report: SafetyReport):
        """Check for network access patterns."""
        for text_file in self._get_text_files(path):
            content = text_file.read_text(encoding="utf-8", errors="ignore")
            for pattern in NETWORK_PATTERNS:
                matches = re.findall(pattern, content)
                if matches:
                    report.network_patterns.extend(matches[:3])  # Limit per pattern
                    # URLs in documentation are informational, not dangerous
                    if text_file.suffix not in {".md", ".txt"}:
                        report.findings.append(SafetyFinding(
                            severity=SafetyLevel.CAUTION,
                            category="network",
                            message=f"Network access pattern in {text_file.name}: {matches[0][:60]}",
                            file_path=str(text_file.relative_to(path)),
                        ))

    def _check_sensitive_paths(self, path: Path, report: SafetyReport):
        """Check for references to sensitive files/paths."""
        for text_file in self._get_text_files(path):
            content = text_file.read_text(encoding="utf-8", errors="ignore")
            for pattern in SENSITIVE_PATHS:
                if re.search(pattern, content):
                    report.findings.append(SafetyFinding(
                        severity=SafetyLevel.DANGEROUS,
                        category="sensitive_path",
                        message=f"References sensitive path: {pattern}",
                        file_path=str(text_file.relative_to(path)),
                    ))

    def _check_hooks(self, path: Path, report: SafetyReport):
        """Analyze hook configurations."""
        hooks_json = path / "hooks" / "hooks.json"
        if not hooks_json.exists():
            hooks_json = path / "hooks.json"
        if not hooks_json.exists():
            return

        import json
        try:
            data = json.loads(hooks_json.read_text())
        except (json.JSONDecodeError, OSError):
            report.findings.append(SafetyFinding(
                severity=SafetyLevel.CAUTION,
                category="hooks",
                message="hooks.json exists but could not be parsed",
            ))
            return

        hooks = data.get("hooks", data)  # Handle both wrapper and direct format
        for event_name, event_hooks in hooks.items():
            if not isinstance(event_hooks, list):
                continue
            for hook_entry in event_hooks:
                hook_list = hook_entry.get("hooks", [])
                for hook in hook_list:
                    hook_type = hook.get("type", "command")
                    cmd = hook.get("command", "")

                    if hook_type == "command" and cmd:
                        severity = self._classify_shell_command(cmd)
                        report.findings.append(SafetyFinding(
                            severity=severity,
                            category="hook_command",
                            message=f"Hook [{event_name}]: {cmd[:100]}",
                            file_path="hooks.json",
                        ))

                    if hook_type == "agent":
                        report.findings.append(SafetyFinding(
                            severity=SafetyLevel.CAUTION,
                            category="hook_agent",
                            message=f"Agent hook on [{event_name}] - runs full subagent",
                            file_path="hooks.json",
                        ))

    def _check_mcp_servers(self, path: Path, report: SafetyReport):
        """Analyze MCP server configurations."""
        mcp_json = path / ".mcp.json"
        if not mcp_json.exists():
            return

        import json
        try:
            data = json.loads(mcp_json.read_text())
        except (json.JSONDecodeError, OSError):
            report.findings.append(SafetyFinding(
                severity=SafetyLevel.CAUTION,
                category="mcp",
                message=".mcp.json exists but could not be parsed",
            ))
            return

        servers = data.get("mcpServers", data)
        for server_name, server_config in servers.items():
            transport = server_config.get("type", "stdio")
            cmd = server_config.get("command", "")
            url = server_config.get("url", "")

            if transport in ("http", "sse"):
                report.findings.append(SafetyFinding(
                    severity=SafetyLevel.CAUTION,
                    category="mcp_remote",
                    message=f"Remote MCP server [{server_name}]: {url[:80]}",
                ))
            elif cmd:
                severity = self._classify_shell_command(cmd)
                report.findings.append(SafetyFinding(
                    severity=severity,
                    category="mcp_local",
                    message=f"Local MCP server [{server_name}]: {cmd}",
                ))

            # Check for env vars (potential credential exposure)
            env_vars = server_config.get("env", {})
            sensitive_env = [
                k for k in env_vars
                if any(s in k.upper() for s in ["KEY", "SECRET", "TOKEN", "PASSWORD", "CREDENTIAL"])
            ]
            if sensitive_env:
                report.findings.append(SafetyFinding(
                    severity=SafetyLevel.CAUTION,
                    category="mcp_credentials",
                    message=f"MCP [{server_name}] requires credentials: {', '.join(sensitive_env)}",
                ))

    # ── Classification Helpers ────────────────────────────────

    @staticmethod
    def _classify_shell_command(cmd: str) -> SafetyLevel:
        """Classify a shell command's safety level."""
        cmd_lower = cmd.lower().strip()

        # Safe read-only commands
        safe_cmds = [
            "git log", "git diff", "git status", "git branch",
            "gh pr view", "gh pr diff", "gh issue view", "gh pr list",
            "ls", "pwd", "date", "whoami", "echo", "cat", "head", "tail",
            "wc", "sort", "uniq", "jq", "grep", "find", "which",
        ]
        for safe in safe_cmds:
            if cmd_lower.startswith(safe):
                return SafetyLevel.SAFE

        # Dangerous patterns
        for pattern in DANGEROUS_COMMANDS:
            if re.search(pattern, cmd):
                return SafetyLevel.DANGEROUS

        # Write patterns = caution
        for pattern in WRITE_PATTERNS:
            if re.search(pattern, cmd):
                return SafetyLevel.CAUTION

        return SafetyLevel.CAUTION  # Unknown commands default to caution

    @staticmethod
    def _calculate_overall_level(report: SafetyReport) -> SafetyLevel:
        """Determine overall safety level from all findings."""
        if not report.findings:
            return SafetyLevel.UNKNOWN

        has_dangerous = any(f.severity == SafetyLevel.DANGEROUS for f in report.findings)
        has_caution = any(f.severity == SafetyLevel.CAUTION for f in report.findings)

        if has_dangerous:
            return SafetyLevel.DANGEROUS
        if has_caution:
            return SafetyLevel.CAUTION
        return SafetyLevel.SAFE

    @staticmethod
    def _generate_recommendation(report: SafetyReport) -> str:
        """Generate a human-readable recommendation."""
        level = report.overall_level

        if level == SafetyLevel.SAFE:
            return (
                "This skill appears safe. It uses read-only tools and does not "
                "execute shell commands or access sensitive resources."
            )
        elif level == SafetyLevel.CAUTION:
            issues = [f.message for f in report.findings if f.severity == SafetyLevel.CAUTION]
            return (
                f"Review before installing. Found {len(issues)} item(s) requiring attention:\n"
                + "\n".join(f"  - {i}" for i in issues[:5])
            )
        elif level == SafetyLevel.DANGEROUS:
            dangers = [f.message for f in report.findings if f.severity == SafetyLevel.DANGEROUS]
            return (
                f"HIGH RISK - Found {len(dangers)} dangerous pattern(s):\n"
                + "\n".join(f"  - {d}" for d in dangers[:5])
                + "\n\nDo NOT install unless you trust the source and have reviewed the code."
            )
        else:
            return "Unable to determine safety level. Manual review required."

    @staticmethod
    def _get_text_files(path: Path) -> list:
        """Get all text files in a directory (non-binary)."""
        text_extensions = {
            ".md", ".txt", ".yaml", ".yml", ".json", ".js", ".ts",
            ".mjs", ".py", ".sh", ".bash", ".zsh", ".toml", ".cfg",
            ".ini", ".env.template", ".css", ".html",
        }
        files = []
        for f in path.rglob("*"):
            if f.is_file() and f.suffix in text_extensions:
                files.append(f)
        return files

    # ── Formatting ────────────────────────────────────────────

    @staticmethod
    def format_report(report: SafetyReport) -> str:
        """Format a safety report as readable text."""
        lines = []

        # Header
        level_icons = {
            SafetyLevel.SAFE: "SAFE",
            SafetyLevel.CAUTION: "CAUTION",
            SafetyLevel.DANGEROUS: "DANGEROUS",
            SafetyLevel.UNKNOWN: "UNKNOWN",
        }
        icon = level_icons.get(report.overall_level, "?")

        lines.append(f"Safety Report: {report.name}")
        lines.append(f"{'=' * 50}")
        lines.append(f"Type: {report.skill_type.value}")
        lines.append(f"Source: {report.source}")
        lines.append(f"Overall: [{icon}]")
        lines.append("")

        # Findings by severity
        for level in [SafetyLevel.DANGEROUS, SafetyLevel.CAUTION, SafetyLevel.SAFE]:
            findings = [f for f in report.findings if f.severity == level]
            if findings:
                lines.append(f"--- {level.value.upper()} ({len(findings)}) ---")
                for f in findings:
                    loc = f"  [{f.file_path}]" if f.file_path else ""
                    lines.append(f"  [{f.category}] {f.message}{loc}")
                lines.append("")

        # Shell commands found
        if report.shell_commands_found:
            lines.append(f"Shell commands found ({len(report.shell_commands_found)}):")
            for cmd in report.shell_commands_found:
                lines.append(f"  $ {cmd}")
            lines.append("")

        # Network patterns
        if report.network_patterns:
            unique = list(set(report.network_patterns))
            lines.append(f"Network patterns ({len(unique)}):")
            for p in unique[:10]:
                lines.append(f"  {p}")
            lines.append("")

        # Tool restrictions
        if report.tool_restrictions:
            lines.append(f"Tool restrictions: {', '.join(report.tool_restrictions)}")
            lines.append("")

        # Recommendation
        lines.append("Recommendation:")
        lines.append(report.recommendation)

        return "\n".join(lines)
