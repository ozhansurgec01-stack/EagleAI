# Lesson 52 — Natural public country introductions and EVA replies

User APK regression: the deployed app answered "Belçika nasıl bir ülke bana biraz anlatır mısın" with insufficient information. EVA then displayed "API yaniti gecersiz" when its valid server response was not successful.

- Match natural country-introduction phrases against the existing country aliases. This recognizes the intent instead of memorizing Belgium's facts. Exact country identity only; unrelated queries and actions retain their existing routes.
- Obtain named country metadata from the World Bank fixed public list and the existing Wikidata live route. Independently unavailable sources fall back to the usable one; encyclopedia lead is only an explicitly attributed last resort. Do not claim cross-source verification of all fields, write memory, or send the raw user question to the provider.
- EVA accepts an actionable or explanatory server message on a successful HTTP response even when research reports ok=false; blank or malformed responses and HTTP failures remain errors. EVA requests deferred images because it presents text/voice.
- Tests: natural phrasing, exact country identity, source failures, invalid/ambiguous metadata, provenance, privacy and real Flask contract. Seven standalone Java cases plus Android compilation. Live probe records actual provider availability.
