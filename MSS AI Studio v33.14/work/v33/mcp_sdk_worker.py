"""Run one MCP session in an isolated process using the packaged Python SDK."""
import asyncio
from contextlib import AsyncExitStack
from datetime import timedelta
import json
import os
import sys
import site

async def execute(params):
    import httpx
    from mcp import ClientSession,StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.client.sse import sse_client
    from mcp.client.streamable_http import streamable_http_client

    async with asyncio.timeout(210), AsyncExitStack() as stack:
        transport=params["transport"]
        if "command" in params:
            command,*args=params["command"]
            # The SDK supplies Windows essentials. Include only explicit server data and cache settings.
            env=dict(params["env"])
            if os.environ.get("UV_CACHE_DIR"):env["UV_CACHE_DIR"]=os.environ["UV_CACHE_DIR"]
            settings=StdioServerParameters(command=command,args=args,env=env)
            streams=await stack.enter_async_context(stdio_client(settings))
        elif transport=="sse":
            streams=await stack.enter_async_context(sse_client(params["url"],headers=params["headers"]))
        else:
            http=await stack.enter_async_context(httpx.AsyncClient(headers=params["headers"],timeout=25,follow_redirects=False))
            streams=await stack.enter_async_context(streamable_http_client(params["url"],http_client=http))
        session=await stack.enter_async_context(ClientSession(*streams[:2],read_timeout_seconds=timedelta(seconds=35)))
        await session.initialize()
        if params["op"]=="call":
            response=await session.call_tool(params["name"],params["arguments"])
            text="\n".join(item.text for item in response.content if item.type=="text")
            text=text or json.dumps(response.structuredContent,ensure_ascii=False)
            if response.isError:raise ValueError("The MCP server reported a tool error.")
            return text[:50000]
        tools={}
        cursor=None
        for _ in range(20):
            result=await session.list_tools(cursor=cursor)
            tools.update({tool.name:tool.model_dump(by_alias=True,exclude_none=True) for tool in result.tools})
            cursor=result.nextCursor
            if not cursor:break
        return tools

def error_kind(error):
    if isinstance(error,BaseExceptionGroup):
        return ", ".join(sorted({error_kind(sub) for sub in error.exceptions}))
    status=getattr(getattr(error,"response",None),"status_code",None)
    return f"HTTP {status}" if status else type(error).__name__

if __name__=="__main__":
    site.addsitedir(sys.argv[1])
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    try:result={"ok":True,"data":asyncio.run(execute(json.load(sys.stdin)))}
    except Exception as error:result={"ok":False,"error":"MCP — "+error_kind(error)}
    print(json.dumps(result,ensure_ascii=False))

