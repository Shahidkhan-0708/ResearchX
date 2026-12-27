import os

from dotenv import load_dotenv

load_dotenv()

from validation import RateLimiter, require_env, validate_query

# Fail fast with a clear message instead of cryptic provider errors later.
_env = require_env(["GROQ_API_KEY", "SERPER_API_KEY"])

from crewai import Agent, Crew, LLM, Task
import litserve as ls
import litserve.server as ls_server

# Workaround for an optional LitServe MCP integration that is not used here.
ls_server._MCP_AVAILABLE = False

from crewai_tools import SerperDevTool

from stackoverflow_tool import search_stackoverflow

DEBUG = os.getenv("DEBUG", "").lower() in ("1", "true", "yes")

# Groq via its OpenAI-compatible endpoint. Model is env-configurable;
# keep this string identical everywhere (README included).
llm = LLM(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
    base_url="https://api.groq.com/openai/v1",
    api_key=_env["GROQ_API_KEY"],
)


class AuthRateLimitMiddleware:
    """ASGI middleware: optional X-API-Key auth + per-IP rate limit on /predict."""

    def __init__(self, app):
        self.app = app
        self.api_key = os.getenv("API_KEY") or None
        self.limiter = RateLimiter(
            max_requests=int(os.getenv("RATE_LIMIT_PER_MINUTE", "30")),
            window_seconds=60,
        )

    async def __call__(self, scope, receive, send):
        if scope.get("type") == "http" and scope.get("path", "").startswith("/predict"):
            headers = dict(scope.get("headers") or [])
            if self.api_key:
                provided = headers.get(b"x-api-key", b"").decode("latin-1")
                if provided != self.api_key:
                    await self._reject(send, 401, "Invalid or missing X-API-Key")
                    return
            client = (scope.get("client") or ("unknown",))[0]
            if not self.limiter.allow(client):
                await self._reject(send, 429, "Too many requests")
                return
        await self.app(scope, receive, send)

    @staticmethod
    async def _reject(send, status, message):
        body = ('{"error": "%s"}' % message).encode()
        await send({
            "type": "http.response.start",
            "status": status,
            "headers": [(b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body})


class AgenticRAGAPI(ls.LitAPI):
    def setup(self, device):
        web_search = SerperDevTool()

        researcher_agent = Agent(
            role="Research & Analysis Specialist",
            goal="Gather in-depth factual data from web search and Stack Overflow.",
            backstory=(
                "You are an expert researcher. You use search engines to discover sources, "
                "and Stack Overflow to fetch technical threads and working code solutions."
            ),
            verbose=DEBUG,
            tools=[search_stackoverflow, web_search],
            llm=llm,
        )

        writer_agent = Agent(
            role="Writer",
            goal="Use the available insights to write a concise and informative response to the user's query",
            backstory="You are a helpful assistant that can write a report about the user's query",
            verbose=DEBUG,
            llm=llm,
        )

        researcher_task = Task(
            description="""
            Research the user's query thoroughly using your complete array of tools.
            If your web search returns helpful links, read inside them for complete context.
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
            description=(
                "Use the researcher's insights to write a concise, informative response "
                "to the user's query: {query}. Cite the source URL for every factual "
                "claim you make; do not add claims that are not in the research."
            ),
            expected_output=(
                "A concise response where factual claims carry source URLs, "
                "followed by a short Sources list."
            ),
            agent=writer_agent,
        )

        self.crew = Crew(
            agents=[researcher_agent, writer_agent],
            tasks=[researcher_task, writer_task],
            verbose=DEBUG,
        )

    def decode_request(self, request):
        # Raises ValueError with a clear message on bad payloads instead of KeyError.
        return validate_query(request)

    def predict(self, query):
        crew_output = self.crew.kickoff(inputs={"query": query})
        return str(crew_output)

    def encode_response(self, output):
        return {"output": output}


if __name__ == "__main__":
    api = AgenticRAGAPI()
    server = ls.LitServer(api, middlewares=[AuthRateLimitMiddleware])
    server.run(port=int(os.getenv("PORT", "8000")))
