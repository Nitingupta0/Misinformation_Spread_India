# Skills Reference — AI Agent Toolkit

> **Purpose**: Quick-lookup reference for any AI agent working on this project. Read this before starting any task to know what tools are available.

---

## How Skills Work

Skills are located in customization roots as `skills/<skill_name>/SKILL.md`. To use a skill:
1. Read the `SKILL.md` file with `view_file` tool
2. Follow the instructions exactly as documented
3. Skills may contain sub-directories: `scripts/`, `examples/`, `resources/`, `references/`

---

## Skills Relevant to This Project (NetSentry Capstone)

### 1. Context7 (MCP — Documentation Lookup)

| Field | Value |
|-------|-------|
| **Type** | MCP Server (lazy-loaded) |
| **Location** | MCP server `context7` |
| **Tools** | `resolve-library-id`, `query-docs` |
| **Use When** | Looking up API syntax, configuration, or version-specific docs for ANY library (PyTorch, PyG, FastAPI, Streamlit, NetworkX, scikit-learn, etc.) |
| **Don't Use** | For general programming concepts, refactoring, or business logic debugging |
| **How To Use** | 1. Call `resolve-library-id` with library name + question. 2. Pick best match ID. 3. Call `query-docs` with that ID and your full question |
| **Project Relevance** | HIGH — Use for PyTorch Geometric API, FastAPI routes, Streamlit widgets, NetworkX Louvain, sentence-transformers |

### 2. Stitch MCP (Design System and UI)

| Field | Value |
|-------|-------|
| **Type** | MCP Server (lazy-loaded) |
| **Location** | MCP server `StitchMCP` |
| **Tools** | `create_project`, `generate_screen_from_text`, `edit_screens`, `generate_variants`, `create_design_system`, etc. |
| **Use When** | Designing dashboard UI, creating mockups, generating design systems |
| **Don't Use** | For backend/ML logic |
| **Project Relevance** | MEDIUM — Useful when building the React+D3 dashboard or Streamlit redesign |

### 3. Refero MCP (UI Reference Search)

| Field | Value |
|-------|-------|
| **Type** | MCP Server (lazy-loaded) |
| **Location** | MCP server `refero` |
| **Tools** | `refero_search_screens`, `refero_get_similar_screens`, `refero_search_flows`, `refero_search_styles` |
| **Use When** | Searching for UI inspiration, finding similar dashboard designs, exploring design patterns |
| **Don't Use** | For code generation or backend work |
| **Project Relevance** | LOW-MEDIUM — Useful for dashboard design inspiration |

### 4. Serena MCP (Code Intelligence and Refactoring)

| Field | Value |
|-------|-------|
| **Type** | MCP Server (lazy-loaded) |
| **Location** | MCP server `serena` |
| **Tools** | `get_symbols_overview`, `find_symbol`, `rename_symbol`, `replace_in_files`, `replace_symbol_body`, `onboarding`, etc. |
| **Use When** | You need to precisely search for, read, or edit code symbols (classes, functions) across the codebase, or need project-specific persistent memories. |
| **Don't Use** | For small edits in single files where `replace_file_content` is simpler, or for searching plain text outside code symbols. |
| **Project Relevance** | HIGH — Essential for navigating and refactoring the codebase efficiently. |

---

## Frontend and Design Skills (Relevant for Dashboard)

| Skill | Location | Use When |
|-------|----------|----------|
| design-taste-frontend | `C:\Users\arpan.ARPAN\.gemini\config\skills\design-taste-frontend\SKILL.md` | Building premium landing pages, dashboards, redesigns |
| impeccable | `C:\Users\arpan.ARPAN\.gemini\config\skills\impeccable\SKILL.md` | UI critique, audit, polish, UX review, accessibility |
| ui-ux-pro-max | `C:\Users\arpan.ARPAN\.gemini\config\skills\ui-ux-pro-max\SKILL.md` | 67 styles, 161 palettes, 57 font pairings, 99 UX guidelines |
| gpt-taste | `C:\Users\arpan.ARPAN\.gemini\config\skills\gpt-taste\SKILL.md` | GSAP animations, editorial typography, advanced motion |
| animejs | `C:\Users\arpan.ARPAN\.gemini\config\skills\animejs\SKILL.md` | Anime.js v4 animations, timeline orchestration, spring physics |

**Project Relevance**: MEDIUM — Use when building the React+D3 dashboard, Streamlit UI polish, or cascade replay visualization.

---

## GSD (Get Stuff Done) Workflow Skills

These are project management workflow skills. Use when planning, tracking, or auditing work:

| Skill | One-liner | When To Use |
|-------|-----------|-------------|
| gsd-new-project | Initialize project with PROJECT.md | Starting fresh project planning |
| gsd-progress | Check progress and route to next action | Status check on project |
| gsd-plan-phase | Create detailed PLAN.md for a phase | Before implementing a phase |
| gsd-execute-phase | Execute plans with wave parallelization | Running planned work |
| gsd-discuss-phase | Gather context before planning | Ambiguous requirements |
| gsd-autonomous | Run all remaining phases autonomously | Long autonomous runs |
| gsd-fast | Execute trivial tasks inline | Quick fixes |
| gsd-debug | Systematic debugging with persistent state | Tracking down bugs |
| gsd-code-review | Review changes for bugs/security/quality | After implementation |
| gsd-scan | Rapid codebase assessment | Quick project understanding |
| gsd-map-codebase | Deep parallel codebase analysis | Comprehensive code understanding |
| gsd-resume-work | Restore context from previous session | Continuing after a break |
| gsd-next | Auto-advance to next logical step | Workflow continuation |

**Full GSD list**: 60+ skills available. Run `/gsd-help` for complete listing.
**Project Relevance**: HIGH — Use for structured iteration on the capstone.

---

## Utility Skills

| Skill | Location | Use When |
|-------|----------|----------|
| uv | `science/skills/uv/SKILL.md` | Need the `uv` Python package manager |
| credentials | `science/skills/credentials/SKILL.md` | Handling API keys safely |
| workflow-skill-creator | `science/skills/workflow_skill_creator/SKILL.md` | Turning a completed workflow into a reusable skill |
| scienceskillscommon | `science/skills/scienceskillscommon/SKILL.md` | HTTP client with rate limiting (DO NOT invoke directly) |
| playwriter | Global npm package | Generating Playwright scripts or automating browser tasks |

---

## Quick Decision Tree

```
Need library/framework docs?      -> Context7 MCP
Need to plan/track work?           -> GSD skills (gsd-plan-phase, gsd-progress, etc.)
Building dashboard UI?             -> design-taste-frontend, impeccable, ui-ux-pro-max
Need UI inspiration?               -> Refero MCP, StitchMCP
Need to read/edit code symbols?    -> Serena MCP
Need to debug systematically?      -> gsd-debug
Need to resume after long break?   -> gsd-resume-work
```
