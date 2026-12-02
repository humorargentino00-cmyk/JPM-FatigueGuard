"""Official MCP stdio adapter. One shared core via the private loopback API."""
import json
from typing import Any
from mcp.server import MCPServer
from mcp.server.caching import CacheHint
from mcp.types import ToolAnnotations
from mcp.server.mcpserver.exceptions import ToolError
from . import __version__
from .runtime import ensure_daemon


def build_server(client=None):
    client = client or ensure_daemon()
    server = MCPServer('JPM-FatigueGuard', version=__version__,
        cache_hints={'resources/read':CacheHint(ttl_ms=0,scope='private')},
        instructions='Local fatigue indicators, not a diagnosis. Camera and summary sharing require separate explicit local consent. Never claim webcam validation from synthetic tests. No images or numeric facial metrics are exposed. Do not grant consent on behalf of a user.')

    def call(method, path, data=None):
        try: return client.request(method, path, data)
        except (OSError, ValueError, RuntimeError) as error:
            raise ToolError(str(error)) from None

    def shared_status():
        status = call('GET','/v1/status')
        if not status.get('share_status_consent'):
            return {'sharing_allowed':False,'instruction':'The user must locally run fatigueguard consent grant --share-status and explicitly confirm before the AI host can receive a derived fatigue state.'}
        fields = ('state','monitoring','calibration','calibration_progress','sensitivity','alerts','error')
        return {'sharing_allowed':True, **{key:status[key] for key in fields if key in status}}

    def require_sharing():
        if not call('GET','/v1/status').get('share_status_consent'):
            raise ToolError('Explicit local summary-sharing consent is required; no camera activation was requested.')

    read = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
    write = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)

    @server.tool(annotations=read, structured_output=True)
    def fatigueguard_status() -> dict[str, Any]:
        """Read the coarse five-state indicator after explicit local summary-sharing consent. Never returns camera frames or biometric metrics."""
        return shared_status()

    @server.tool(annotations=write, structured_output=True)
    def fatigueguard_start() -> dict[str, Any]:
        """Start local monitoring only if the user already granted camera AND summary-sharing consent locally. This tool cannot grant either permission."""
        require_sharing()
        call('POST','/v1/start',{})
        return shared_status()

    @server.tool(annotations=write, structured_output=True)
    def fatigueguard_stop() -> dict[str, Any]:
        """Pause monitoring and release the camera; always permitted. Does not disclose the fatigue state."""
        call('POST','/v1/stop',{})
        return {'monitoring':False,'camera_release_requested':True}

    @server.tool(annotations=write, structured_output=True)
    def fatigueguard_calibrate() -> dict[str, Any]:
        """Collect ten seconds of neutral, eyes-open baseline locally during monitoring. Needs prior local sharing consent; ask the user to look at the screen with relaxed mouth."""
        require_sharing()
        call('POST','/v1/calibrate',{})
        return shared_status()

    @server.tool(annotations=write, structured_output=True)
    def fatigueguard_configure(sensitivity: str | None = None, sound: bool | None = None, visual: bool | None = None) -> dict[str, Any]:
        """Configure low/normal/high sensitivity and local visual/sound alerts. Never activates camera or grants consent."""
        options={key:value for key,value in {'sensitivity':sensitivity,'sound':sound,'visual':visual}.items() if value is not None}
        call('POST','/v1/configure',options)
        return {'configured':True, **options}

    @server.tool(annotations=write, structured_output=True)
    def fatigueguard_revoke() -> dict[str, Any]:
        """Revoke both local camera and summary-sharing consents and stop monitoring. No images or fatigue status are returned."""
        call('POST','/v1/revoke',{})
        return {'revoked':True}

    @server.resource('fatigueguard://status')
    def status_resource() -> str:
        """Consent-gated coarse status, never images or facial metrics."""
        return json.dumps(shared_status(),ensure_ascii=False)

    return server


def run():
    build_server().run(transport='stdio')
