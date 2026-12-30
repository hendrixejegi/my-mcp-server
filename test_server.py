# cspell: ignore Okafor
 
import asyncio

from mcp import Client
from mcp.types import TextContent
from school import mcp

async def call(name, arguments):
    async with Client(mcp) as client:
        return await client.call_tool(name, arguments)

async def tool_names():
    async with Client(mcp) as client:
        listing = await client.list_tools()
        return sorted(tool.name for tool in listing.tools)

def test_three_tools_are_listed():
    assert asyncio.run(tool_names()) == ["school_check_payment_status", "school_get_student", "school_search_students"]

def test_retrieves_existing_student():
    result = asyncio.run(call('school_get_student', {'student_id': '1'}))
    assert not result.is_error
    assert isinstance(result.content[0], TextContent)
    assert 'Ada Okafor' in result.content[0].text

def test_unknown_student_gives_an_error_the_model_can_act_on():
    result = asyncio.run(call('school_get_student', {'student_id': '6'}))
    assert result.is_error
    assert isinstance(result.content[0], TextContent)
    assert 'school_search_students' in result.content[0].text

def test_retrieves_payment_status_amount_and_name():
    result = asyncio.run(call('school_check_payment_status', {'payment_id': '2'}))
    assert not result.is_error
    assert isinstance(result.content[0], TextContent)
    assert 'owes' in result.content[0].text
    assert '100' in result.content[0].text
    assert 'Ada Okafor' in result.content[0].text

def test_unknown_payment_gives_an_error_the_model_can_act_on():
    result = asyncio.run(call('school_check_payment_status', {'payment_id': '4'}))
    assert result.is_error
    assert isinstance(result.content[0], TextContent)
    assert 'school_search_students' in result.content[0].text

def test_search_finds_both_students_named_okafor():
    result = asyncio.run(call('school_search_students', {'query': 'okafor'}))
    assert not result.is_error
    assert isinstance(result.content[0], TextContent)
    assert 'Ada Okafor' in result.content[0].text
    assert 'Esther Okafor' in result.content[0].text