# Walkthrough - Chat Bubble Overflow, Code Block Scrollbar, and AI Provider Manager Cooldown Fix

We have successfully resolved:
1. The backend AI Provider Manager lockups and API key issues.
2. The frontend layout issue where long text lines or code blocks caused the chat bubble to expand or overflow.

## Backend: AI Provider Manager & API Keys Recovery

### 1. AI Provider Manager Robustness (`manager.py`)
- **File:** [manager.py](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/server/app/services/infrastructure/ai_providers/manager.py)
- **Error Identification:** If Groq or another provider encountered a rate limit (TPM/RPM) or context length limit on a request, the provider manager marked the provider as `available = False` for 1 hour. Because Gemini API keys were flagged as leaked (HTTP 403) and DeepSeek had zero balance (HTTP 402), this transient error locked out the only working provider (Groq) globally, leading to a permanent "No available AI providers" state.
- **Modifications:**
  - Added request-specific and transient error bypasses (such as TPM/RPM rate limits, timeouts, context length exceeded, overloading, and HTTP 429 warnings) in `_mark_provider_error` and `_mark_provider_rate_limited` to ensure they never set `available = False` globally for all future queries.
  - Reduced rate-limit cooldowns from 1 hour to 2 minutes to allow rapid recovery.
  - Set a 5-minute auto-retry cooldown on API errors instead of disabling the provider indefinitely.
  - Corrected `_periodic_health_check` to run health checks on unavailable providers so they can automatically recover and become available again if they pass.

### 2. Environment Configurations (`server/.env`)
- **File:** [server/.env](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/server/.env)
- **Modifications:**
  - Swapped the order of `GROQ_API_KEY`s so that valid keys (`gsk_ZM1D...` and `gsk_UyLx...`) are tried first, preventing unauthorized errors from the first (expired) key.
  - Fixed Gemini model names from the invalid `gemini-3.5-flash` / `gemini-3.5-pro` to the correct `gemini-2.5-flash` / `gemini-2.5-pro`.

---

## Frontend: Chat Bubble Layout & Scrollbar Fix

### 1. Global CSS Overrides
- **File:** [index.css](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/index.css)
- **Modifications:** Added styling rules at the bottom of the file to selectively restore horizontal scrollbars specifically for `<pre>` elements and containers with the `.pre-scrollbar` class, overriding the global `scrollbar-width: none` and `display: none` layout directives.
- **Visuals:** Implemented a thin, premium-styled custom scrollbar using CSS variables that dynamically matches the dark and light mode themes (utilizing `hsl(var(--muted-foreground) / 0.3)` hoverable thumbs).
- **Format constraint:** Enforced `white-space: pre !important;` and disabled line wrap behaviors on pre-formatted text block tags to guarantee horizontal scrolling instead of line wrapping.

### 2. MessageContent Renderer Enhancements
- **File:** [MessageContent.tsx](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/components/chat/MessageContent.tsx)
- **Modifications:** Registered a custom `pre` element renderer in `ReactMarkdown`'s components map. It wraps all code blocks with styling attributes (`overflow-x-auto max-w-full text-xs font-mono border border-border/40 p-3 my-2 bg-slate-950 dark:bg-slate-900 rounded-lg`) and applies the new custom scrollbar class (`pre-scrollbar`).

### 3. Flexbox Layout Boundaries (`min-w-0`)
In CSS flexbox layouts, flex items default to `min-width: auto`. This prevents the container from shrinking below the width of its children (such as long, non-wrapping pre blocks), breaking the `max-w-[85%]` limit.
- **Main Chat Bubble Layout:**
  - **File:** [Chat.tsx](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/routes/Chat.tsx)
  - **Modifications:** Added the `min-w-0` Tailwind class to both the outer message container and the inner bubble container. This allows the layout engine to shrink the bubble container when necessary, letting the `<pre>` horizontal scrollbar handle wide contents.
- **Floating Chat Bubble Layout:**
  - **File:** [FloatingChatBubble.tsx](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/components/chat/FloatingChatBubble.tsx)
  - **Modifications:** Added `min-w-0` to the message item bubble wrapper container.

---

## Verification

### 1. Build Verification
- Executed `npm run build` inside the `frontend/` directory. The build completed successfully without any compilation, syntax, linting, or typescript errors.
- Verified that all bundle outputs (`index.js` and `index.css`) were successfully compiled.

### 2. Layout & Scrollbar Behavior
- Long code blocks (e.g. machine learning code block snippet shown in the screenshot) are now constrained to the chat bubble's bounds.
- Instead of overflowing or expanding the chat bubble, code blocks display a sleek, custom horizontal scrollbar that functions correctly and styles automatically according to the active theme.

### 3. Model Selector Truncation & Consistent Popover Font Size
- **File:** [Chat.tsx](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/routes/Chat.tsx)
- **Modifications:**
  - **Header Button Truncation:** Added `whitespace-nowrap min-w-0` to the header button class list. Wrapped the model name string inside a `span` styled with `truncate max-w-[120px] sm:max-w-[150px] block` and added a native tooltip `title` attribute. This guarantees the model selector header button will never wrap into 2 lines for long model names (like "Gemini 3 Pro Image").
  - **Popover Font Consistency:** Adjusted the font-size of list items inside the image generation mode popover list. Changed the model name element from `font-semibold text-xs` to `font-medium text-sm leading-normal truncate max-w-[170px]` to perfectly match the style of normal text models list. Increased normal mode's truncation boundary from `max-w-[150px]` to `max-w-[170px]` to leverage the available space and keep layouts identical.

### 4. Plus Popover Translations & Code Syntax Highlighting Theme
- **Files:**
  - [Chat.tsx](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/routes/Chat.tsx)
  - [MessageContent.tsx](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/components/chat/MessageContent.tsx)
  - [vi.ts](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/lib/i18n/translations/vi.ts)
  - [en.ts](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/lib/i18n/translations/en.ts)
  - [index.css](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/index.css)
- **Modifications:**
  - **Translations (i18n):** Created dedicated keys for the Plus popover in both `vi.ts` and `en.ts` (`plusTooltip`, `plusFileTitle`, `plusFileDesc`, `plusImageTitle`, `plusImageDesc`, `plusImageGenTitle`, `plusImageGenActive`, `plusImageGenInactive`) and integrated them in [Chat.tsx](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/routes/Chat.tsx) to fully support bilingual rendering.
  - **Syntax Highlighting (Theme):** Installed `react-syntax-highlighter` library. Integrated Prism's VS Code Dark Plus theme (`vscDarkPlus`) inside [MessageContent.tsx](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/components/chat/MessageContent.tsx) for block code elements (`code` with `language-*` class prefix).
  - **Fallback Style:** Configured a fallback in [index.css](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/index.css) (`pre code`) so that non-highlighted code blocks default to readable slate-50 text, transparent backgrounds, and correct fonts without interfering with inline code blocks.

### 5. Model Metadata Display & Edit Message Duplication Fix
- **Files:**
  - [Chat.tsx](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/routes/Chat.tsx)
- **Modifications:**
  - **getVisibleModel Logic:** Updated `getVisibleModel` to map technical/internal backend routing names (like `intent_direct`, `guardrails`, `internal-docs`, `function-calling`, `gradual`) into clean, professional Vietnamese labels (e.g. `Hệ thống kiểm duyệt`, `Phân tích ý định`, `Tài liệu nội bộ`, `Định tuyến tự động`) instead of hiding the model information completely.
  - **Streaming Flash Prevention:** Added the check `msg.status !== 'pending'` to assistant messages' metadata rendering to hide the metadata row during streaming, preventing the model name from showing prematurely.
  - **Deduplication via Complete Sync:** Replaced the query cache update block at the end of streaming with the full list of messages fetched from the server. This completely replaces all local temporary IDs with the database UUIDs, preventing duplicate bubbles in the chat history when editing messages.
  - **Temporary ID Prefixing:** Changed temporary user, assistant placeholder, and error message IDs to start with a `'temp-'` prefix, matching `useMessages.ts` query cache filtering logic.

### 6. CoRAG Pattern Instantiation Fix
- **Files:**
  - [chat_pipeline.py](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/server/app/services/conversation/chat_pipeline.py)
- **Modifications:**
  - Fixed a `TypeError` during the CORAGChunk instantiation around line 3063. The dataclass schema in `corag.py` requires `document_id` but does not support `source` directly. Adjusted the arguments to pass `document_id=_doc_id(doc)` and wrapped the document title inside `metadata={"source": _doc_title(doc)}`.


### 7. Runtime User API Keys and Multi-Key Routing
- **Files:**
  - [apikeys.py](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/server/app/api/v1/apikeys.py)
  - [manager.py](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/server/app/services/infrastructure/ai_providers/manager.py)
  - [api_key_service.py](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/server/app/services/auth/api_key_service.py)
  - [chat.py](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/server/app/api/v1/chat.py)
  - [ApiKeys.tsx](file:///c:/Users/THINKPAD/Documents/GitHub/doc-chat-ai/frontend/src/routes/ApiKeys.tsx)
- **Modifications:**
  - Chat runtime sets request user context before the main SSE pipeline, edit/reprocess stream, buffered send endpoint, and direct chat provider calls.
  - `AIProviderManager.generate_completion()` and `stream_chat_completion()` prefer API keys saved from the API Keys UI before falling back to `.env`.
  - User-configured provider failures no longer mark the global system provider unavailable.
  - API key validation understands comma-separated multi-key values and reports valid when at least one configured key works.
  - Saving a new API key from the UI now prepends the submitted key(s) before existing keys instead of replacing them, so the newest key is tried first by the router. Ollama remains replace-only because it stores a base URL, not a rotating key list.
  - `.env` primary and extra key variables are merged for API key status checks, matching the provider router's comma-separated key format.
  - Image generation providers using `APIKeyManager` also prefer request-scoped keys saved from the UI and rotate those keys round-robin.
  - The API Keys page update/add actions show a plus icon, and the existing multi-field editor saves multiple keys as a comma-separated router list.

Current behavior:
- UI status and actual chat/RAG generation use the same priority: user key from `storage/api_keys.json` first, then system key from `.env`.
- If the user selects a specific model and that model's provider key fails, strict model mode returns the provider error instead of silently switching providers.

