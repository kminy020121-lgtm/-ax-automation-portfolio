# 04 · How the dashboards get internal data

At work I don't download spreadsheets to build dashboards. I work with **Claude Code**, which
connects through **MCP** to the company's **internal data knowledge graph**:

1. **Find the right data.** Claude Code looks up, in the knowledge graph, which internal API or
   sales view answers the question (for example "weekly sales by style, this season").
2. **Query it.** It writes the query (SQL or API parameters) and calls the API through the
   company's internal command-line client. Large results are saved to a file instead of being
   pasted into the conversation.
3. **Build and check.** A Python build script loads the file, aggregates it, builds the dashboard,
   and a separate verification script checks totals against sub-totals before anything is shared.

`query_pattern.py` shows step 2 in simplified form. The client name, endpoint and table names are
placeholders. The real ones are internal and are not included in this repository.
