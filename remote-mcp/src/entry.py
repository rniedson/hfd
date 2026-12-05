"""The Cloudflare Workers entry of the remote MCP server: it hands each request to remote_tools.handle_http."""
from urllib.parse import urlparse

from workers import Response, WorkerEntrypoint

import remote_tools


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlparse(request.url).path
        body = await request.text() if request.method == "POST" else ""
        token = getattr(self.env, "OPENAI_APPS_CHALLENGE", None)
        status, headers, text = remote_tools.handle_http(request.method, path, body,
                                                         {"OPENAI_APPS_CHALLENGE": token} if token else {})
        return Response(text, status=status, headers=headers)
