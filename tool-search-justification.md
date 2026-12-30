**Why my MCP server doesn't need tool search**

My MCP server does not need tool search because it only exposes three tools, each designed for a specific purpose. Tool search is primarily useful for larger tool catalogues, where loading every tool definition can cause context bloat and make it harder for the model to select the appropriate tool.

Since my server has fewer than ten tools and their definitions are relatively small, loading all three tools upfront does not create these problems. The model can easily understand their descriptions and select the appropriate tool when needed. Therefore, standard tool calling is sufficient for this server, and implementing tool search would introduce unnecessary complexity without providing meaningful benefits.
