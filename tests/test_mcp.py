import asyncio

from mcp import Client

from maintenance_agent.mcp_servers import evidence, workorders


def tool_names(server):
    async def main():
        async with Client(server) as client:
            return {tool.name for tool in (await client.list_tools()).tools}

    return asyncio.run(main())


def test_the_evidence_server_only_reads():
    assert tool_names(evidence) == {"search_manuals", "describe_records", "query_records"}


def test_no_server_offers_an_approve_tool():
    assert tool_names(workorders) == {"draft_work_order"}
