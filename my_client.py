# my_client.py
"""
Custom Search Engine Client with LLM Explanation and Video Search
- Calls web and video search tools concurrently.
- Uses Ollama to provide a synthesized answer and deeper explanation.
- Displays LLM response, video results, and detailed web sources.
"""

import asyncio
import logging
from typing import List, Dict
from fastmcp import Client
import ollama

# --- Configuration ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)
OLLAMA_MODEL = 'llama3.1'

# --- SearchAssistant Class (Updated) ---
class SearchAssistant:
    def __init__(self, server_script: str = None):
        self.server_script = server_script or "my_server.py"
        self.client = None
        self.ollama_client = None

    async def __aenter__(self):
        logger.info("Initializing MCP client...")
        self.client = Client(self.server_script)
        await self.client.__aenter__()
        logger.info(f"Initializing Ollama client for model: {OLLAMA_MODEL}")
        self.ollama_client = ollama.Client()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            logger.info("Shutting down MCP client.")
            await self.client.__aexit__(exc_type, exc_val, exc_tb)

    # [MODIFIED] The blocking function now has a more powerful prompt
    def _get_enhanced_explanation_blocking(self, query: str, web_results: List[Dict]) -> str:
        """Generates a detailed explanation and deeper dive using Ollama."""
        if not web_results:
            return "No web results were found to generate an explanation."

        results_text = "\n\n".join([
            f"Source: {r.get('source', 'N/A')}, Title: {r.get('title', 'Untitled')}\nSnippet: {r.get('snippet', 'No snippet available.')}"
            for r in web_results
        ])

        system_prompt = (
            "You are an expert research assistant. Your task is to synthesize information from the provided web search snippets to answer the user's query comprehensively. "
            "Structure your response in two parts:\n"
            "1. **Direct Answer:** Provide a clear, direct answer to the user's question based on the provided context.\n"
            "2. **Explore Further:** Identify key concepts, people, or terms from the results. For each one, provide a brief, insightful explanation to give the user a deeper understanding. Do not just list them; explain their significance."
        )
        user_prompt = f"Based on the following search results for the query '{query}', please generate your response.\n\n## Search Results:\n{results_text}"

        try:
            logger.info("Sending request to Ollama for enhanced explanation...")
            response = self.ollama_client.chat(
                model=OLLAMA_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                stream=False
            )
            logger.info("Received explanation from Ollama.")
            return response['message']['content'].strip()
        except Exception as e:
            logger.error(f"Failed to get explanation from Ollama: {e}")
            return "Could not generate an explanation due to an error."

    # [MODIFIED] This is the main orchestration function
    async def process_query(self, query: str) -> str:
        """Processes a query by searching web and video, generating an explanation, and formatting the output."""
        try:
            # 1. Concurrently call both web and video search tools for efficiency
            logger.info(f"Calling MCP tools 'search_web' and 'search_videos' for query: '{query}'")
            web_search_task = self.client.call_tool("search_web", {"query": query, "max_results": 5})
            video_search_task = self.client.call_tool("search_videos", {"query": query, "max_results": 3})

            results = await asyncio.gather(web_search_task, video_search_task)
            
            web_tool_result, video_tool_result = results
            web_results = web_tool_result.data.get('results', []) if web_tool_result and web_tool_result.data else []
            video_results = video_tool_result.data.get('videos', []) if video_tool_result and video_tool_result.data else []

            # 2. Generate the enhanced explanation using the web results
            loop = asyncio.get_running_loop()
            llm_explanation = await loop.run_in_executor(
                None, self._get_enhanced_explanation_blocking, query, web_results
            )

            # 3. Format all parts into a single, clean response
            final_response = f"🧠 **AI Explanation**\n{llm_explanation}\n\n"
            if video_results:
                final_response += self.format_video_results(video_results)
            if web_results:
                final_response += self.format_detailed_web_results(web_results)

            return final_response

        except Exception as e:
            logger.error(f"An error occurred in process_query: {e}", exc_info=True)
            return f"Sorry, a critical error occurred: {e}"

    # [NEW] Formatting function for video results
    def format_video_results(self, videos: List[Dict]) -> str:
        """Formats the list of video results."""
        formatted = "📺 **Related Videos**\n"
        for i, v in enumerate(videos, 1):
            formatted += f"{i}. {v.get('title', 'No Title')}\n"
            formatted += f"   - **Link:** {v.get('link', '#')}\n"
        return formatted + "\n"

    # [MODIFIED] Renamed for clarity
    def format_detailed_web_results(self, results: List[Dict]) -> str:
        """Formats the detailed list of web search sources."""
        formatted = "🔎 **Web Sources**\n"
        for i, r in enumerate(results, 1):
            formatted += f"\n{i}. **{r.get('title', 'No Title')}**\n"
            formatted += f"   - **Source:** {r.get('source', 'N/A')}\n"
            formatted += f"   - **Link:** {r.get('link', '#')}\n"
            if r.get('snippet'):
                formatted += f"   - **Snippet:** *{r.get('snippet')}*\n"
        return formatted

# --- Main Execution (Unchanged) ---
async def main():
    """The main entry point for the client application."""
    print("Welcome to the Enhanced MCP Research Assistant! (Type 'exit' or 'quit' to end)")
    async with SearchAssistant() as assistant:
        while True:
            try:
                query = input("\nEnter your question: ").strip()
                if query.lower() in ('exit', 'quit'):
                    print("Goodbye!")
                    break
                if not query:
                    continue
                print("\n🧠 Researching...")
                response = await assistant.process_query(query)
                print(response)
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                logger.error(f"An unexpected error occurred in the main loop: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application terminated by user.")