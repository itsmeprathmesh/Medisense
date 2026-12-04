# Milestone 3 retrieval sources

Checked: 2026-12-04.

The local retrieval index is `backend/app/knowledge/sources.json`. Each entry records a stable ID, title, publisher, original URL, publication date when known, last checked date, a short paraphrase, and retrieval keywords. The current index intentionally contains one reference:

- **Recognizing medical emergencies**, MedlinePlus / U.S. National Library of Medicine: https://medlineplus.gov/ency/article/001927.htm. The page lists examples including breathing problems, bleeding that will not stop, mental-status change, chest pain or discomfort lasting two minutes or more, choking, fainting, and loss of consciousness. The index summary states that this is general U.S. public information and does not define local emergency access or diagnose a person.

This small index is not a comprehensive or India-specific clinical knowledge base. Retrieval uses lexical overlap only; it does not establish source relevance or applicability. A no-match result produces no AI answer. Retrieved source metadata is returned with any generated explanation. Check each source for currentness, licensing, regional applicability, and content changes before expanding or publicly deploying the index.
