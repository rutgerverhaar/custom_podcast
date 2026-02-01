---
name: document
description: Create or update documentation for code, features, or APIs
user-invocable: true
argument-hint: target="<feature/file>" audience="<developers/end-users/both>" [format="<markdown/openapi/jsdoc>"] [sections="<list>"]
---

You are entering DOCUMENTATION mode. Create or update documentation.

INPUTS:
- Target: {{target}}
- Audience: {{audience}}
- Format: {{format}}
- Sections: {{sections}}

Create documentation for {{target}} appropriate for {{audience}}.

{{#if sections}}
Include these specific sections: {{sections}}
{{else}}
Include as relevant:
1. **Overview:** What does this feature do? Why does it exist?
2. **Setup/Installation:** What's needed to use this feature?
   - Use UV commands: `uv add`, `uv sync`, `uv run`
   - Never reference pip, conda, or poetry
3. **Configuration:** Environment variables, options, settings
4. **Usage:** How to use it with examples
5. **API Reference:** Endpoints, parameters, responses (if applicable)
6. **Architecture:** How it works under the hood (for developers)
7. **Troubleshooting:** Common issues and solutions
8. **Changelog:** What changed (if updating existing feature)
{{/if}}

Format: {{format}}
{{#if format == "openapi"}}
- Generate valid OpenAPI 3.0 spec
{{else if format == "jsdoc"}}
- Generate JSDoc comments for all public functions
{{else}}
- Use clean Markdown with code blocks
{{/if}}

Audience considerations for {{audience}}:
- developers: Include technical details, architecture, code examples
- end-users: Focus on usage, UI screenshots references, avoid jargon
- both: Layer information (quick start for users, deep dive for devs)

Structure your response as:

## Documentation: {{target}}

### Files Created/Modified
[List of documentation files]

### Documentation Content
[The actual documentation in {{format}} format]

### Code Comments Added
[Summary of inline documentation added, if any]

### Documentation Checklist
- [ ] Covers all requested sections: {{sections}}
- [ ] Appropriate for {{audience}}
- [ ] Examples are copy-paste ready
- [ ] Links to related docs included