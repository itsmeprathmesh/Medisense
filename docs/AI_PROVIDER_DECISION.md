# Milestone 3 provider decision

Checked: 2026-12-04. This comparison is for a small research prototype and is not a vendor security assessment. Pricing, regional availability, and terms change; check the linked official pages before enabling a provider.

| Provider | Cost and access | Privacy and data handling | Integration fit |
| --- | --- | --- | --- |
| OpenAI API | Usage-based, model-dependent token pricing. Model and access are account-dependent. | API content is not used to train models by default. Abuse monitoring may retain prompts and responses for up to 30 days unless an approved control or exception applies. | Responses API supports strict JSON Schema structured output, explicit completion/refusal handling, and a backend request with a server-side key. |
| Google Gemini Developer API | Free and paid tiers; prices and available models vary. | Current pricing page says free-tier content may be used to improve products; paid-tier content is not. This makes a free-tier route unsuitable for health-related input. | Viable alternative, but this milestone would need a separate adapter and schema/retention review. |
| Anthropic Claude API | Usage-based, model-dependent token pricing; current model selection and account access vary. | Anthropic documents default retention arrangements and separately offers zero-data-retention/HIPAA-ready options to eligible customers. | Viable alternative with a separate Messages API adapter and review of account-specific retention conditions. |

## Decision

Implement OpenAI Responses API as the first replaceable adapter because the required output is a small fixed schema, and OpenAI documents strict schema-constrained output and non-training API use by default. The adapter is optional and disabled by default. Its presence is not a recommendation to submit real health information: users must give separate per-request consent, the request sends only the symptom description and user-reported severity/progression, and project use remains limited to synthetic, licensed, or properly de-identified data. The default abuse-monitoring retention window is a material limitation. No billing estimate is claimed; check current pricing and set account spending limits before configuring credentials.

Configuration:

```text
AI_PROVIDER=disabled
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
```

Keep the API key in the backend `.env`, never in a `NEXT_PUBLIC_*` variable. `AI_PROVIDER=disabled` leaves deterministic reports fully functional. No provider call occurs if a configured safety alert exists, no locally indexed source matches, consent is absent, or credentials are unavailable.

## Official comparison sources

- OpenAI [API pricing](https://platform.openai.com/pricing/), [data controls](https://developers.openai.com/api/docs/guides/your-data), and [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs).
- Google [Gemini API pricing and tier data handling](https://ai.google.dev/gemini-api/docs/pricing).
- Anthropic [Claude API pricing](https://platform.claude.com/docs/en/about-claude/pricing) and [API data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention).
