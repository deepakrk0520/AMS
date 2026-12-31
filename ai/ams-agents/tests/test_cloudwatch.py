"""The answers of AWS are simulated with the Stubber of botocore, which also checks the form of our requests."""

import asyncio
from datetime import UTC, datetime

import boto3
import pytest
from botocore.stub import Stubber
from mcp.server.mcpserver.exceptions import ToolError

from ams_mcp.adapters.cloudwatch import CloudWatchLogs, contains

START, END = datetime(2026, 12, 31, 10, tzinfo=UTC), datetime(2026, 12, 31, 11, tzinfo=UTC)


@pytest.fixture
def aws():
    client = boto3.client("logs", region_name="ap-south-1", aws_access_key_id="x", aws_secret_access_key="x")
    with Stubber(client) as stub:
        yield stub


@pytest.fixture
def logs(aws):
    return CloudWatchLogs(aws.client, "/shopsphere/")


def answer(aws, query, *rows):
    expected = {
        "logGroupName": "/shopsphere/api",
        "queryString": query,
        "startTime": int(START.timestamp()),
        "endTime": int(END.timestamp()),
    }
    aws.add_response("start_query", {"queryId": "q1"}, expected)
    results = [[{"field": name, "value": value} for name, value in row.items()] for row in rows]
    aws.add_response("get_query_results", {"status": "Complete", "results": results}, {"queryId": "q1"})


def test_only_the_logs_of_the_shop_are_listed(aws, logs):
    names = ["alertmanager", "ams-api", "api", "database-setup", "prometheus", "web"]
    groups = [{"logGroupName": f"/shopsphere/{name}"} for name in names]
    aws.add_response("describe_log_groups", {"logGroups": groups}, {"logGroupNamePrefix": "/shopsphere/"})
    assert asyncio.run(logs.containers()) == ["api", "web"]


def test_lines_come_in_the_order_of_time(aws, logs):
    query = "fields @timestamp, @message | filter @message like /(?i)timeout/ | sort @timestamp desc | limit 30"
    late = {"@timestamp": "2026-12-31 10:05:00.000", "@message": "late", "@ptr": "x"}
    early = {"@timestamp": "2026-12-31 10:01:00.000", "@message": "early", "@ptr": "y"}
    answer(aws, query, late, early)
    assert asyncio.run(logs.search("api", "timeout", START, END)) == ["10:01:00 early", "10:05:00 late"]


def test_lines_are_counted(aws, logs):
    query = "filter @message like /(?i)timeout/ | stats count(*) as lines by bin(180s) as time | sort time asc"
    answer(aws, query, {"time": "2026-12-31 10:03:00.000", "lines": "7"})
    assert asyncio.run(logs.count("api", "timeout", START, END)) == {"10:03:00": "7"}


@pytest.mark.parametrize("name", ["ams-ai", "prometheus"])
def test_other_logs_are_refused(logs, name):
    with pytest.raises(ToolError, match="not available"):
        asyncio.run(logs.search(name, "x", START, END))


def test_a_text_cannot_change_the_query():
    assert contains("a/ | delete\n| x") == r"filter @message like /(?i)a\/\ \|\ delete\ \|\ x/"


def test_errors_of_aws_do_not_stop_the_agent(aws, logs):
    aws.add_client_error("start_query", "AccessDeniedException", "secret details")
    with pytest.raises(ToolError, match="Go on without it") as error:
        asyncio.run(logs.search("api", "x", START, END))
    assert "secret" not in str(error.value)
