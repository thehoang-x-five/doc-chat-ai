"""API v1 package"""
from fastapi import APIRouter

from .auth import router as auth_router
from .admin import router as admin_router
from .workspaces import router as workspaces_router
from .documents import router as documents_router
from .chat import router as chat_router
from .health import router as health_router
from .providers import router as providers_router
from .cloudcode import router as cloudcode_router
from .analytics import router as analytics_router
from .models import router as models_router
from .apikeys import router as apikeys_router
from .categories import router as categories_router
from .images import router as images_router
from .memori import router as memori_router
from .search import router as search_router  # NEW: Progressive disclosure
from .tools import router as tools_router  # NEW: Direct tools access
from .dashboard import router as dashboard_router  # NEW: Pattern monitoring dashboards
from .feedback import router as feedback_router  # NEW: User feedback collection
from .voice import router as voice_router  # NEW: Voice input (STT)
from .notifications import router as notifications_router
from .study import router as study_router
from .agent_runs import router as agent_runs_router
from .learning_planner import router as learning_planner_router
from .agents import router as agents_router
from .preferences import router as preferences_router
from .notebook_assistant import router as notebook_assistant_router
from .web_research import router as web_research_router
from .internal_research import router as internal_research_router
from .learning_journey import router as learning_journey_router

api_router = APIRouter()

# Include routers
api_router.include_router(auth_router)
api_router.include_router(admin_router)
api_router.include_router(workspaces_router)
api_router.include_router(documents_router)
api_router.include_router(chat_router)
api_router.include_router(health_router)
api_router.include_router(providers_router)
api_router.include_router(cloudcode_router)
api_router.include_router(analytics_router)
api_router.include_router(models_router)
api_router.include_router(apikeys_router)
api_router.include_router(categories_router)
api_router.include_router(images_router)
api_router.include_router(memori_router)
api_router.include_router(search_router)  # NEW: Progressive disclosure
api_router.include_router(tools_router)  # NEW: Direct tools access
api_router.include_router(dashboard_router)  # NEW: Pattern monitoring dashboards
api_router.include_router(feedback_router)  # NEW: User feedback collection
api_router.include_router(voice_router)  # NEW: Voice input (STT)
api_router.include_router(notifications_router)
api_router.include_router(study_router)
api_router.include_router(agent_runs_router)
api_router.include_router(learning_planner_router)
api_router.include_router(agents_router)
api_router.include_router(preferences_router)
api_router.include_router(notebook_assistant_router)
api_router.include_router(web_research_router)
api_router.include_router(internal_research_router)
api_router.include_router(learning_journey_router)

