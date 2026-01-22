# CLAUDE.md - AI Assistant Guide for Pizdezparavoza

**Last Updated**: 2026-01-22
**Repository**: raifalex/Pizdezparavoza

## Table of Contents
1. [Overview](#overview)
2. [Repository Status](#repository-status)
3. [Development Workflow](#development-workflow)
4. [Codebase Structure](#codebase-structure)
5. [Coding Conventions](#coding-conventions)
6. [Git Practices](#git-practices)
7. [Testing Guidelines](#testing-guidelines)
8. [Documentation Standards](#documentation-standards)
9. [AI Assistant Guidelines](#ai-assistant-guidelines)

---

## Overview

This document serves as a comprehensive guide for AI assistants working with the Pizdezparavoza repository. It outlines the project structure, development workflows, coding conventions, and best practices.

### Purpose
This repository is currently in its initial setup phase. As the codebase grows, this document should be updated to reflect:
- Technology stack and dependencies
- Architecture patterns and design decisions
- Module organization and responsibilities
- Key interfaces and APIs
- Development and deployment processes

---

## Repository Status

**Current State**: Alex Agent - Fully Functional AI Content Creation System
- Complete Python-based content automation system
- Integrated with Claude API for high-quality content generation
- Supports LinkedIn, Twitter/X, and Facebook
- Vector-based knowledge management system
- Fully automated posting and scheduling
- Remote: `raifalex/Pizdezparavoza`

### Project: Alex Agent
A personalized AI system that:
- ✅ Learns about you from multiple input sources
- ✅ Conducts daily research on trending topics
- ✅ Generates platform-specific content automatically
- ✅ Posts content on schedule (fully automated)
- ✅ Grows its knowledge base continuously

---

## Development Workflow

### Branch Strategy
- **Main Branch**: `main` (to be confirmed when repository is initialized)
- **Feature Branches**: Use prefix `feature/` or `claude/` for AI-assisted development
- **Current Working Branch**: `claude/claude-md-mkpdfshecqb94srb-b90zG`

### Development Cycle
1. **Planning**: Use TodoWrite to plan and track tasks
2. **Implementation**: Make focused, incremental changes
3. **Testing**: Verify changes work as expected (add tests when applicable)
4. **Documentation**: Update relevant documentation
5. **Commit**: Write clear, descriptive commit messages
6. **Push**: Push to feature branch for review

### Commit Message Format
```
<type>: <brief description>

<detailed description if needed>

<footer: references, breaking changes, etc.>
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `refactor`: Code refactoring
- `test`: Adding/updating tests
- `chore`: Maintenance tasks
- `style`: Code style changes (formatting, etc.)

---

## Codebase Structure

**Status**: Fully implemented Python application

### Directory Structure
```
Pizdezparavoza/
├── alex_agent/                     # Main application package
│   ├── knowledge_base/             # Persona and memory system
│   │   └── persona.py              # Core knowledge management
│   ├── input_processors/           # Handle all input types
│   │   └── processor.py            # Text, file, audio processing
│   ├── research_engine/            # Daily research and trends
│   │   └── researcher.py           # Topic research and ideas
│   ├── content_generators/         # Content creation engine
│   │   └── generator.py            # Platform-specific generation
│   ├── posting_agents/             # Social media posting
│   │   └── poster.py               # API integrations
│   ├── scheduler/                  # Automation and orchestration
│   │   └── daily_scheduler.py     # Daily workflow management
│   └── config/                     # Configuration files
│       ├── config.yaml             # Main settings
│       └── .env                    # API keys (not in git)
├── data/                           # Generated data (not in git)
│   ├── alex_persona.json           # Structured persona data
│   ├── chroma_db/                  # Vector database
│   ├── generated_content/          # All posted content
│   └── plans/                      # Daily content plans
├── logs/                           # Posting logs (not in git)
├── alex_agent.py                   # Main CLI entry point
├── requirements.txt                # Python dependencies
├── setup.sh                        # Setup script
├── README.md                       # User documentation
├── CLAUDE.md                       # This file
└── .gitignore                      # Git ignore rules
```

### Key Components

#### 1. Knowledge Base (`knowledge_base/persona.py`)
- Stores everything learned about Alex
- Vector database (ChromaDB) for semantic search
- Structured persona data (JSON)
- Retrieves relevant memories for content generation

#### 2. Input Processors (`input_processors/processor.py`)
- Text input processing
- File uploads (PDF, DOCX, TXT)
- Audio transcription (Whisper API)
- Batch processing support

#### 3. Research Engine (`research_engine/researcher.py`)
- Daily trend research (Hacker News, Reddit, TechCrunch)
- Content opportunity identification
- Topic relevance scoring
- Hashtag suggestions

#### 4. Content Generators (`content_generators/generator.py`)
- LinkedIn: Professional, thought-provoking posts
- Twitter/X: Sophisticated tweets and threads
- Facebook: Hilarious, entertaining posts
- Uses Claude API for high-quality generation

#### 5. Posting Agents (`posting_agents/poster.py`)
- Twitter API v2 integration (Tweepy)
- LinkedIn API integration
- Facebook Graph API integration
- Posting history and logging

#### 6. Scheduler (`scheduler/daily_scheduler.py`)
- Morning research routine
- Scheduled content generation
- Automated posting
- Error handling and logging

#### 7. Main CLI (`alex_agent.py`)
- User-friendly command-line interface
- Feed information commands
- Content generation and testing
- System status monitoring

---

## Coding Conventions

### General Principles
1. **Simplicity First**: Avoid over-engineering; implement only what's needed
2. **Readability**: Code should be self-documenting when possible
3. **Consistency**: Follow established patterns in the codebase
4. **Security**: Never introduce vulnerabilities (XSS, SQL injection, command injection, etc.)
5. **Error Handling**: Handle errors at system boundaries; trust internal code

### Code Style
*To be defined based on the chosen programming language and team preferences*

**General Guidelines**:
- Use meaningful variable and function names
- Keep functions focused and single-purpose
- Avoid deep nesting (max 3-4 levels)
- Delete unused code rather than commenting it out
- Don't add comments for self-evident code
- Add comments only where logic isn't obvious

### Naming Conventions
*To be defined based on language choice*

### File Organization
- One primary class/module per file (when applicable)
- Group related functionality together
- Keep files focused and reasonably sized
- Use clear, descriptive filenames

---

## Git Practices

### Committing Changes
- **Frequency**: Commit logical units of work
- **Size**: Keep commits focused; one concern per commit
- **Messages**: Write clear, descriptive messages explaining WHY, not just WHAT
- **Review**: Check `git diff` before committing

### Pre-commit Checklist
- [ ] Code follows project conventions
- [ ] No debugging code or console.logs left in
- [ ] No sensitive data (API keys, passwords, etc.)
- [ ] Tests pass (when applicable)
- [ ] Documentation updated if needed

### Pushing Changes
```bash
git push -u origin <branch-name>
```
- Always use the `-u` flag for new branches
- Branch names must start with `claude/` for AI-assisted work
- Retry with exponential backoff (2s, 4s, 8s, 16s) on network failures

### Pull Requests
When creating PRs:
1. Provide a clear summary of changes
2. Explain the motivation and context
3. List any breaking changes
4. Include testing steps
5. Reference related issues

---

## Testing Guidelines

### Test Strategy
*To be defined based on project requirements*

**General Principles**:
- Write tests for new features
- Update tests when modifying existing code
- Aim for meaningful coverage, not just high percentages
- Test behavior, not implementation details
- Keep tests simple and focused

### Test Organization
*To be defined based on testing framework*

### Running Tests
*To be documented when test infrastructure is set up*

---

## Documentation Standards

### Code Documentation
- Add docstrings/comments for public APIs
- Document complex algorithms or non-obvious logic
- Keep documentation close to the code it describes
- Update documentation when code changes

### README.md
*Should include*:
- Project description and purpose
- Installation instructions
- Usage examples
- Contributing guidelines
- License information

### API Documentation
*To be defined if project includes APIs*

### This File (CLAUDE.md)
- Update when project structure changes
- Document new conventions as they're established
- Keep information current and accurate
- Add examples for complex workflows

---

## AI Assistant Guidelines

### Working with This Repository

#### Before Making Changes
1. **Read First**: Always read files before modifying them
2. **Understand Context**: Use Explore agent for codebase understanding
3. **Plan**: Use TodoWrite for multi-step tasks
4. **Ask Questions**: Use AskUserQuestion when unclear

#### During Implementation
1. **Stay Focused**: Only implement what's requested
2. **Track Progress**: Update todos as tasks complete
3. **Test Changes**: Verify that changes work
4. **Be Incremental**: Make small, focused commits

#### Best Practices
- **No Over-engineering**: Don't add features that weren't requested
- **No Premature Abstraction**: Don't create abstractions for one-time use
- **No Unnecessary Changes**: Don't refactor code that isn't being modified
- **No Placeholder Code**: Don't use TODOs or placeholder values in commits
- **Security First**: Always consider security implications

### Tool Usage
- **Glob**: For finding files by pattern
- **Grep**: For searching code content
- **Read**: For reading files (never use `cat` via Bash)
- **Edit**: For modifying existing files
- **Write**: For creating new files (only when necessary)
- **Task + Explore**: For understanding codebase structure
- **TodoWrite**: For planning and tracking work

### Common Patterns

#### Adding a New Feature
1. Explore codebase to understand where feature belongs
2. Plan implementation with TodoWrite
3. Read relevant existing files
4. Implement incrementally
5. Test the feature
6. Commit with clear message
7. Push to feature branch

#### Fixing a Bug
1. Reproduce the issue (if possible)
2. Locate the problematic code
3. Understand the root cause
4. Implement minimal fix
5. Verify fix resolves issue
6. Commit and push

#### Refactoring
1. **Only refactor when explicitly requested**
2. Ensure tests exist and pass before starting
3. Make incremental changes
4. Run tests after each change
5. Commit frequently

### Communication
- Be concise and clear
- Focus on facts and technical accuracy
- Avoid unnecessary praise or validation
- Provide objective guidance
- Disagree when necessary for technical correctness

---

## Project-Specific Notes

### Technology Stack

**Language**: Python 3.8+

**Core Libraries**:
- `anthropic` - Claude API for content generation
- `chromadb` - Vector database for knowledge storage
- `sentence-transformers` - Text embeddings
- `tweepy` - Twitter API integration
- `requests` - HTTP requests for LinkedIn/Facebook
- `schedule` - Task scheduling
- `rich` - Beautiful CLI output

**File Processing**:
- `PyPDF2` - PDF reading
- `python-docx` - Word documents
- `pydub` - Audio processing

**Research**:
- `beautifulsoup4` - Web scraping
- `feedparser` - RSS feeds

### Dependencies

All dependencies are listed in `requirements.txt`. Install with:
```bash
pip install -r requirements.txt
```

See README.md for detailed setup instructions.

### Environment Setup

1. Run setup script:
   ```bash
   ./setup.sh
   ```

2. Configure API keys in `alex_agent/config/.env`

3. Feed your persona:
   ```bash
   python alex_agent.py feed "Your information here"
   ```

4. Test the system:
   ```bash
   python alex_agent.py test
   ```

### Build Process

No build process required (pure Python).

For distribution:
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Deployment

**Local Deployment**:
```bash
python alex_agent.py run
```

**Server Deployment** (using systemd):
1. Create service file `/etc/systemd/system/alex-agent.service`
2. Configure to run `alex_agent.py run`
3. Enable and start service

**Docker** (future):
- Dockerfile can be added for containerization

---

## Maintenance

### Updating This Document
- Update when project structure changes significantly
- Add new sections as patterns emerge
- Remove outdated information
- Keep examples current and relevant
- Date updates in commit messages

### Review Schedule
- Review after major project milestones
- Update when onboarding new team members (human or AI)
- Revise when conventions change

---

## Resources

### External Documentation
*Links to relevant documentation, style guides, etc.*

### Related Documents
- README.md (when created)
- CONTRIBUTING.md (if applicable)
- API documentation (if applicable)

---

**Note**: This is a living document. As the Pizdezparavoza project evolves, this guide should be updated to reflect current practices, patterns, and conventions. AI assistants should proactively suggest updates when they notice discrepancies between this document and actual codebase practices.
