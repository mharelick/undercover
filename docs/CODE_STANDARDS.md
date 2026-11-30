# Code standards

1. Keep it simple, do not overcomplicate.
2. Comments only when necessary.
3. Be concise: a short README and no emojis.
4. IMPORTANT: avoid overly defensive code. Handle each exception once, where its effect can be contained, and report it. Stop only when no work can be done.
5. Use uv: ALWAYS `uv run`, NEVER `python3`.
6.  Python code must always use type annotations. Ensure any dataclasses and new types are based on the meaning of what they represent rather than just space. 
7. TypeScript: strict mode, never `any`.
8. TypeScript: validate every API response with Zod before using it, and derive the type from the schema.
