"""
FastAPI Server for Universal AI Conversational Agent

This module provides the REST API for configuration management,
agent deployment, and monitoring.
"""

import os
import json
import logging
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager
import uuid

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from livekit import api

from ..config.loader import ConfigLoader
from ..config.models import AgentConfig
from .hospital_routes import router as hospital_router

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Request/Response Models
# ============================================================================

class ConfigValidationRequest(BaseModel):
    """Request to validate a configuration"""
    config: dict


class RoomTokenResponse(BaseModel):
    """Response with LiveKit room token"""
    token: str
    room_name: str
    livekit_url: str


class ConfigValidationResponse(BaseModel):
    """Response from configuration validation"""
    valid: bool
    error: Optional[str] = None


class ClientConfigResponse(BaseModel):
    """Response with client configuration"""
    client_id: str
    client_name: str
    config: dict


class AgentStatusResponse(BaseModel):
    """Response with agent status"""
    status: str
    active_sessions: int
    uptime_seconds: float


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str


# ============================================================================
# Application State
# ============================================================================

class AppState:
    """Application state container"""
    def __init__(self):
        self.config_loader: Optional[ConfigLoader] = None
        self.configs: dict[str, AgentConfig] = {}
        self.active_sessions: int = 0
        self.start_time: float = 0


state = AppState()


# ============================================================================
# Lifespan
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler"""
    import time
    
    logger.info("Starting API server...")
    state.start_time = time.time()
    
    # Load default configurations
    config_dir = os.getenv("CONFIG_DIR", "./config/clients")
    if Path(config_dir).exists():
        for config_file in Path(config_dir).glob("*.yaml"):
            try:
                loader = ConfigLoader(config_path=str(config_file))
                config = loader.load()
                state.configs[config.client_id] = config
                logger.info(f"Loaded config for client: {config.client_id}")
            except Exception as e:
                logger.warning(f"Failed to load {config_file}: {e}")
    
    yield
    
    logger.info("Shutting down API server...")


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="Universal AI Conversational Agent API",
    description="API for managing configurable AI conversational agents",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include hospital management routes
app.include_router(hospital_router)

# Serve static files (admin panel)
static_dir = Path("./static")
if static_dir.exists():
    app.mount("/static", StaticFiles(directory="static"), name="static")


# Admin panel route
@app.get("/admin", response_class=FileResponse, tags=["Admin"])
async def admin_panel():
    """Serve the hospital admin panel"""
    return FileResponse("static/admin.html")


# Agent Builder route
@app.get("/builder", response_class=FileResponse, tags=["Admin"])
async def agent_builder():
    """Serve the AI Agent Builder panel"""
    return FileResponse("static/agent_builder.html")


# ============================================================================
# Health & Info Endpoints
# ============================================================================

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return HealthResponse(status="healthy", version="1.0.0")


@app.get("/api/status", response_model=AgentStatusResponse, tags=["Status"])
async def get_status():
    """Get agent system status"""
    import time
    
    return AgentStatusResponse(
        status="running",
        active_sessions=state.active_sessions,
        uptime_seconds=time.time() - state.start_time
    )


# ============================================================================
# LiveKit Room & Token Endpoints
# ============================================================================

@app.post("/api/hospitals/{client_id}/call/token", response_model=RoomTokenResponse, tags=["Voice"])
async def create_call_token(client_id: str):
    """
    Create a LiveKit room and return a token for the caller to join.
    This enables browser-based voice calls to the hospital agent.
    """
    from .hospital_routes import load_hospital_config
    
    # Verify hospital exists
    hospital_config = load_hospital_config(client_id)
    if not hospital_config:
        raise HTTPException(status_code=404, detail="Hospital not found")
    
    # Get LiveKit credentials from environment
    livekit_url = os.getenv("LIVEKIT_URL")
    api_key = os.getenv("LIVEKIT_API_KEY")
    api_secret = os.getenv("LIVEKIT_API_SECRET")
    
    if not all([livekit_url, api_key, api_secret]):
        raise HTTPException(status_code=500, detail="LiveKit not configured")
    
    # Create unique room name with hospital context
    room_name = f"hospital_{client_id}_{uuid.uuid4().hex[:8]}"
    
    # Room metadata to help agent identify the hospital
    room_metadata = json.dumps({
        "client_id": client_id,
        "hospital_name": hospital_config.get("client_name"),
        "source": "admin_panel"
    })
    
    # Create room with metadata
    try:
        room_service = api.RoomService(livekit_url, api_key, api_secret)
        await room_service.create_room(
            api.CreateRoomRequest(
                name=room_name,
                metadata=room_metadata,
                empty_timeout=300,  # 5 minutes
                max_participants=2   # Just caller and agent
            )
        )
    except Exception as e:
        logger.warning(f"Room creation warning (may already exist): {e}")
    
    # Generate token for the caller
    token = api.AccessToken(api_key, api_secret)
    token.with_identity(f"caller_{uuid.uuid4().hex[:6]}")
    token.with_name("Admin Panel Caller")
    token.with_grants(api.VideoGrants(
        room_join=True,
        room=room_name,
        can_publish=True,
        can_subscribe=True
    ))
    
    jwt_token = token.to_jwt()
    
    logger.info(f"Created call token for hospital {client_id}, room: {room_name}")
    
    return RoomTokenResponse(
        token=jwt_token,
        room_name=room_name,
        livekit_url=livekit_url.replace("wss://", "").replace("ws://", "")
    )


# ============================================================================
# Configuration Endpoints
# ============================================================================

@app.get("/api/config", tags=["Configuration"])
async def list_configurations():
    """List all loaded configurations"""
    return {
        "clients": [
            {
                "client_id": c.client_id,
                "client_name": c.client_name,
                "sector": c.sector.sector,
                "language": c.language.language
            }
            for c in state.configs.values()
        ]
    }


@app.get("/api/config/{client_id}", response_model=ClientConfigResponse, tags=["Configuration"])
async def get_configuration(client_id: str):
    """Get configuration for a specific client"""
    if client_id not in state.configs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration not found for client: {client_id}"
        )
    
    config = state.configs[client_id]
    return ClientConfigResponse(
        client_id=config.client_id,
        client_name=config.client_name,
        config=config.model_dump()
    )


@app.post("/api/config/validate", response_model=ConfigValidationResponse, tags=["Configuration"])
async def validate_configuration(request: ConfigValidationRequest):
    """Validate a configuration without saving"""
    try:
        AgentConfig(**request.config)
        return ConfigValidationResponse(valid=True)
    except Exception as e:
        return ConfigValidationResponse(valid=False, error=str(e))


@app.post("/api/config", tags=["Configuration"])
async def create_configuration(config: dict):
    """Create or update a configuration"""
    try:
        agent_config = AgentConfig(**config)
        state.configs[agent_config.client_id] = agent_config
        
        # Optionally save to file
        config_dir = os.getenv("CONFIG_DIR", "./config/clients")
        config_path = Path(config_dir) / f"{agent_config.client_id}.yaml"
        
        import yaml
        with open(config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
        
        return {
            "message": "Configuration saved",
            "client_id": agent_config.client_id
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@app.delete("/api/config/{client_id}", tags=["Configuration"])
async def delete_configuration(client_id: str):
    """Delete a configuration"""
    if client_id not in state.configs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration not found for client: {client_id}"
        )
    
    del state.configs[client_id]
    
    # Optionally delete file
    config_dir = os.getenv("CONFIG_DIR", "./config/clients")
    config_path = Path(config_dir) / f"{client_id}.yaml"
    if config_path.exists():
        config_path.unlink()
    
    return {"message": f"Configuration deleted for client: {client_id}"}


@app.post("/api/config/{client_id}/reload", tags=["Configuration"])
async def reload_configuration(client_id: str):
    """Reload a configuration from file"""
    config_dir = os.getenv("CONFIG_DIR", "./config/clients")
    
    # Try both yaml and json
    for ext in [".yaml", ".yml", ".json"]:
        config_path = Path(config_dir) / f"{client_id}{ext}"
        if config_path.exists():
            try:
                loader = ConfigLoader(config_path=str(config_path))
                config = loader.load()
                state.configs[config.client_id] = config
                return {"message": f"Configuration reloaded for client: {client_id}"}
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Failed to reload configuration: {e}"
                )
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Configuration file not found for client: {client_id}"
    )


# ============================================================================
# Reference Data Endpoints
# ============================================================================

@app.get("/api/reference/sectors", tags=["Reference"])
async def get_sectors():
    """Get list of available business sectors"""
    from ..config.models import BusinessSector
    return {"sectors": [s.value for s in BusinessSector]}


@app.get("/api/reference/roles", tags=["Reference"])
async def get_roles():
    """Get list of available agent roles"""
    from ..config.models import AgentRole
    return {"roles": [r.value for r in AgentRole]}


@app.get("/api/reference/languages", tags=["Reference"])
async def get_languages():
    """Get list of available languages"""
    from ..config.models import Language
    return {"languages": [l.value for l in Language]}


@app.get("/api/reference/accents", tags=["Reference"])
async def get_accents():
    """Get list of available accents"""
    from ..config.models import Accent
    return {"accents": [a.value for a in Accent]}


@app.get("/api/reference/tones", tags=["Reference"])
async def get_tones():
    """Get list of available voice tones"""
    from ..config.models import VoiceTone
    return {"tones": [t.value for t in VoiceTone]}


# ============================================================================
# Run Server
# ============================================================================

def run_server(host: str = None, port: int = None):
    """Run the API server"""
    import uvicorn
    
    host = host or os.getenv("API_HOST", "0.0.0.0")
    port = port or int(os.getenv("API_PORT", "8000"))
    
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_server()
