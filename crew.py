from typing import List
from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task

from crewai_tools import SerperDevTool, ScrapeWebsiteTool, FileWriterTool, FileReadTool

from pydantic import BaseModel, Field

from crewai.tools import tool
import os

def make_directory_tool(directory: str):
    @tool(f"List files in {directory}")
    def list_files(dummy: str = "") -> str:
        """Lists all files in the specified directory. Pass any string or leave empty."""
        try:
            files = os.listdir(directory)
            return "\n".join(files) if files else "Directory is empty."
        except Exception as e:
            return f"Error listing directory: {str(e)}"
    return list_files

from dotenv import load_dotenv

_ = load_dotenv()

# Silence noisy telemetry / network errors
os.environ.setdefault("CREWAI_TELEMETRY_OPT_OUT", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "true")

# Force long timeout on the underlying httpx client
os.environ.setdefault("OPENAI_TIMEOUT", "600")
os.environ.setdefault("HTTPX_TIMEOUT", "600")

import httpx as _httpx
_orig_client_init = _httpx.Client.__init__
def _patched_client_init(self, *args, **kwargs):
    if "timeout" not in kwargs or kwargs["timeout"] is None:
        kwargs["timeout"] = _httpx.Timeout(600.0)
    _orig_client_init(self, *args, **kwargs)
_httpx.Client.__init__ = _patched_client_init

# Ensure output directories exist
for _d in [
    "resources/drafts",
    "resources/drafts/posts",
    "resources/drafts/reels",
    "resources/drafts/blogs",
]:
    os.makedirs(_d, exist_ok=True)

llm = LLM(
    model="ollama/mistral:latest",
    base_url="http://localhost:11434",
    temperature=0.7,
    timeout=600,
    max_retries=2,
)


class Content(BaseModel):
    content_type: str = Field(..., description="Type of content")
    topic: str = Field(..., description="Topic of the content")
    target_audience: str = Field(..., description="Target audience")
    tags: List[str] = Field(..., description="Tags for the content")
    content: str = Field(..., description="The content itself")


@CrewBase
class TheMarketingCrew():
    "The marketing crew handles strategy, content creation, and SEO."
    agents_config = 'config/agents.yaml'
    tasks_config = 'config/tasks.yaml'

    @agent
    def head_of_marketing(self) -> Agent:
        return Agent(
            config=self.agents_config['head_of_marketing'],
            tools=[
                SerperDevTool(),
                ScrapeWebsiteTool(),
                make_directory_tool('resources/drafts'),
                FileWriterTool(),
                FileReadTool()
            ],
            reasoning=False,
            inject_date=True,
            llm=llm,
            allow_delegation=True,
            max_rpm=3,
            verbose=True,
            planning=False,
        )

    @agent
    def content_creator_social_media(self) -> Agent:
        return Agent(
            config=self.agents_config['content_creator_social_media'],
            tools=[
                SerperDevTool(),
                ScrapeWebsiteTool(),
                make_directory_tool('resources/drafts'),
                FileWriterTool(),
                FileReadTool()
            ],
            inject_date=True,
            llm=llm,
            allow_delegation=True,
            max_iter=5,
            max_rpm=3
        )

    @agent
    def content_writer_blogs(self) -> Agent:
        return Agent(
            config=self.agents_config['content_writer_blogs'],
            tools=[
                SerperDevTool(),
                ScrapeWebsiteTool(),
                make_directory_tool('resources/drafts/blogs'),
                FileWriterTool(),
                FileReadTool()
            ],
            inject_date=True,
            llm=llm,
            allow_delegation=True,
            max_iter=5,
            max_rpm=3
        )

    @agent
    def seo_specialist(self) -> Agent:
        return Agent(
            config=self.agents_config['seo_specialist'],
            tools=[
                SerperDevTool(),
                ScrapeWebsiteTool(),
                make_directory_tool('resources/drafts'),
                FileWriterTool(),
                FileReadTool()
            ],
            inject_date=True,
            llm=llm,
            allow_delegation=True,
            max_iter=5,
            max_rpm=3
        )

    # ── Tasks — output_file guarantees saving regardless of agent behaviour ──

    @task
    def market_research(self) -> Task:
        return Task(
            config=self.tasks_config['market_research'],
            agent=self.head_of_marketing(),
            output_file='resources/drafts/market_research.md',
        )

    @task
    def prepare_marketing_strategy(self) -> Task:
        return Task(
            config=self.tasks_config['prepare_marketing_strategy'],
            agent=self.head_of_marketing(),
            output_file='resources/drafts/marketing_strategy.md',
        )

    @task
    def create_content_calendar(self) -> Task:
        return Task(
            config=self.tasks_config['create_content_calendar'],
            agent=self.content_creator_social_media(),
            output_file='resources/drafts/content_calendar.md',
        )

    @task
    def prepare_post_drafts(self) -> Task:
        return Task(
            config=self.tasks_config['prepare_post_drafts'],
            agent=self.content_creator_social_media(),
            output_file='resources/drafts/posts/social_media_posts.md',
        )

    @task
    def prepare_scripts_for_reels(self) -> Task:
        return Task(
            config=self.tasks_config['prepare_scripts_for_reels'],
            agent=self.content_creator_social_media(),
            output_file='resources/drafts/reels/reel_scripts.md',
        )

    @task
    def content_research_for_blogs(self) -> Task:
        return Task(
            config=self.tasks_config['content_research_for_blogs'],
            agent=self.content_writer_blogs(),
            output_file='resources/drafts/blogs/blog_research.md',
        )

    @task
    def draft_blogs(self) -> Task:
        return Task(
            config=self.tasks_config['draft_blogs'],
            agent=self.content_writer_blogs(),
            output_file='resources/drafts/blogs/blog_drafts.md',
        )

    @task
    def seo_optimization(self) -> Task:
        return Task(
            config=self.tasks_config['seo_optimization'],
            agent=self.seo_specialist(),
            output_file='resources/drafts/blogs/seo_optimized_blogs.md',
        )

    @crew
    def marketingcrew(self) -> Crew:
        """Creates the Marketing crew"""
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
            planning=False,
            planning_llm=llm,
        )


if __name__ == "__main__":
    from datetime import datetime

    inputs = {
        "product_name": "AI Powered Excel Automation Tool",
        "target_audience": "Small and Medium Enterprises (SMEs)",
        "product_description": "A tool that automates repetitive tasks in Excel using AI, saving time and reducing errors.",
        "budget": "Rs. 50,000",
        "current_date": datetime.now().strftime("%Y-%m-%d"),
    }
    crew = TheMarketingCrew()
    crew.marketingcrew().kickoff(inputs=inputs)
    print("Marketing crew has been successfully created and run.")