import os
from dotenv import load_dotenv
from crewai import Crew, Agent, Task, LLM
import litserve as ls
import litserve.server as ls_server

load_dotenv()
ls_server._MCP_AVAILABLE = False

from crewai_tools import SerperDevTool
from stackoverflow_tool import search_stackoverflow

# Groq LLM Configuration via OpenAI-compatible endpoint (using 20B model to stay within high TPM limits)
llm = LLM(
    model="openai/openai/gpt-oss-20b",
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY")
)

class AgenticRAGAPI(ls.LitAPI):
    def setup(self, device):
        web_search = SerperDevTool()

        # Researcher agent with search tools
        researcher_agent = Agent(
            role="Research & Analysis Specialist",
            goal="Gather in-depth factual data from web search and Stack Overflow.",
            backstory=(
                "You are an expert researcher. You use search engines to discover sources, "
                "and Stack Overflow to fetch technical threads and working code solutions."
            ),
            verbose=True,
            tools=[search_stackoverflow, web_search],
            llm=llm
        )

        writer_agent = Agent(
            role="Writer",
            goal="Use the available insights to write a concise and informative response to the user's query",
            backstory="You are a helpful assistant that can write a report about the user's query",
            verbose=True,
            llm=llm
        )
        
        researcher_task = Task(
            description="""
            Research the user's query thoroughly using your complete array of tools.
            If your web search returns helpful links, use your web scraper tool to read inside them for complete context.
            If the query is technical, check Stack Overflow to parse out actual working code blocks.
            
            Extract the important factual claims from the research. For every claim, provide:
            - claim
            - source name
            - source URL
            - publication date if available
            
            User query:
            {query}
            """,
            expected_output="""
            A structured list of factual claims and deep code/context insights.
            For each claim provide:
            1. Claim / Insight
            2. Source
            3. URL
            4. Publication date
            """,
            agent=researcher_agent,
        )

        writer_task = Task(
            description="Use the available insights to write a concise and informative response to the user's query: {query}",
            expected_output="A concise and informative response to the user's query",
            agent=writer_agent,
        )
        
        self.crew = Crew(
            agents=[researcher_agent, writer_agent],
            tasks=[researcher_task, writer_task],
            verbose=True,
        )

    def decode_request(self, request):
        return request["query"]

    def predict(self, query):
        crew_output = self.crew.kickoff(inputs={"query": query})
        return str(crew_output)

    def encode_response(self, output):
        return {"output": output}

if __name__ == "__main__":
    api = AgenticRAGAPI()
    server = ls.LitServer(api)
    server.run(port=8000)
