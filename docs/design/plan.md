# Redesign Plan: Sach Check / NetSentry

## Goal Description
Redesign the Sach Check frontends based on the Stitch MCP NetSentry project screens, resulting in exactly ONE clean, unified frontend.

## Frontend Analysis & Decision
I have analyzed both the React (`frontend/`) and Vanilla (`web/`) frontends:
1. **React (`frontend/`)**: Modern Vite setup, but converting ~70KB of raw Stitch-generated HTML/CSS into React components while preserving pixel-perfect design and wiring state is highly error-prone and adds unnecessary complexity.
2. **Vanilla (`web/`)**: The Stitch MCP outputs pure HTML/CSS. Dropping these into `web/` and extracting the CSS is a direct 1:1 mapping. The existing `web/app.js` is already robust and handles API calls cleanly. 

**Decision**: We will replace/upgrade the **Vanilla (`web/`)** frontend. It is the vastly superior choice for integrating raw HTML exports. We will then permanently delete the React `frontend/` and the Streamlit `dashboard/` to ensure there are zero redundant files.

## Proposed Changes

### 1. Delete Redundant Frontends
- **[DELETE]** `dashboard/` (Streamlit Dashboard)
- **[DELETE]** `frontend/` (React Frontend)

### 2. Upgrade Vanilla Frontend (`web/`)
- **[DELETE]** Old legacy files in `web/` (`index.html`, `styles.css`, `app.js`).
- **[NEW]** `web/index.html` (Mapped to Public Site screen).
- **[NEW]** `web/evaluator.html` (Mapped to Evaluator View screen).
- **[NEW]** `web/monitoring.html` (Mapped to Monitoring Dashboard screen).
- **[NEW]** `web/assets/css/style.css` (Consolidated styles from Stitch HTML).
- **[NEW]** `web/assets/js/main.js` (Unified API Integration logic connecting all 3 screens to FastAPI).

### 3. Backend Routing
- **[MODIFY]** `api/main.py` (or relevant FastAPI router) to serve `index.html`, `evaluator.html`, and `monitoring.html` statically from `web/`.

## Verification Plan
### Manual Verification
- Start the FastAPI server (`python run.py`).
- Verify that all three routes (`/`, `/evaluator`, `/monitoring`) render correctly.
- Verify API connectivity for claim checking and stats fetching across all three views without any console errors.
